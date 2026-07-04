"""
SSHPool — 异步 SSH 连接池。

支持直连和跳板机（jump host）隧道模式。
  - asyncssh 原生 tunnel 参数实现
  - 300s 心跳保活
  - 900s 空闲断连
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Optional

import asyncssh

from .host_manager import SSHHostConfig, SSHHostManager
from app.db import get_db

logger = logging.getLogger(__name__)

SSH_CONNECT_TIMEOUT = float(os.environ.get('MATGEN_SSH_CONNECT_TIMEOUT', '12'))
SSH_TCP_PROBE_TIMEOUT = float(os.environ.get('MATGEN_SSH_TCP_PROBE_TIMEOUT', '5'))


class SSHPool:
    _instance: Optional['SSHPool'] = None

    def __init__(self):
        self._connections: dict[str, asyncssh.SSHClientConnection] = {}
        self._last_used: dict[str, float] = {}
        self._lock = asyncio.Lock()
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False

    @classmethod
    def get_instance(cls) -> 'SSHPool':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def start(self):
        if self._running:
            return
        self._running = True
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info('SSHPool started')

    async def stop(self):
        self._running = False
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._cleanup_task:
            self._cleanup_task.cancel()
        await self.close_all()

    def _find_host(self, host_id: str) -> SSHHostConfig | None:
        """Look up SSH host config from DB."""
        try:
            with get_db() as db:
                mgr = SSHHostManager(db)
                return mgr.get_host(host_id)
        except Exception:
            return None

    async def get_connection(self, host: SSHHostConfig) -> asyncssh.SSHClientConnection:
        """获取或创建连接。支持跳板机隧道。"""
        async with self._lock:
            conn = self._connections.get(host.host_id)
            if conn is not None and not conn.is_closed():
                self._last_used[host.host_id] = time.time()
                return conn

        # Resolve jump host outside the pool lock to avoid recursive lock deadlocks.
        tunnel_conn = None
        if host.jump_host_id:
            jump_host = self._find_host(host.jump_host_id)
            if jump_host:
                logger.info('Using jump host %s -> target %s', jump_host.name, host.hostname)
                tunnel_conn = await self.get_connection(jump_host)
            else:
                logger.warning('Jump host %s not found, connecting directly', host.jump_host_id)

        async with self._lock:
            conn = self._connections.get(host.host_id)
            if conn is not None and not conn.is_closed():
                self._last_used[host.host_id] = time.time()
                return conn

            if not tunnel_conn:
                await self._probe_tcp(host)

            logger.info('Opening SSH connection to %s@%s:%d', host.username, host.hostname, host.port)
            kwargs: dict = {
                'host': host.hostname,
                'port': host.port,
                'username': host.username,
                'known_hosts': None,
                'keepalive_interval': 15,
                'keepalive_count_max': 4,
            }

            if host.auth_method == 'key' and host.private_key:
                key_path = self._write_temp_key(host.host_id, host.private_key)
                kwargs['client_keys'] = [key_path]
                kwargs['agent_forwarding'] = False
            elif host.password:
                kwargs['password'] = host.password

            # asyncssh tunnel parameter: pass existing connection as proxy
            if tunnel_conn:
                kwargs['tunnel'] = tunnel_conn

            try:
                conn = await asyncio.wait_for(
                    asyncssh.connect(**kwargs),
                    timeout=SSH_CONNECT_TIMEOUT,
                )
                self._connections[host.host_id] = conn
                self._last_used[host.host_id] = time.time()
                return conn
            except Exception as exc:
                message = str(exc) or exc.__class__.__name__
                logger.error('SSH connect failed: %s@%s:%d — %s',
                             host.username, host.hostname, host.port, message)
                raise

    async def _probe_tcp(self, host: SSHHostConfig):
        """Fail fast when a direct SSH target is not reachable at TCP level."""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host.hostname, host.port),
                timeout=SSH_TCP_PROBE_TIMEOUT,
            )
            writer.close()
            await writer.wait_closed()
        except Exception as exc:
            message = str(exc) or exc.__class__.__name__
            raise TimeoutError(
                f'SSH TCP probe failed for {host.username}@{host.hostname}:{host.port} '
                f'after {SSH_TCP_PROBE_TIMEOUT:g}s: {message}'
            ) from exc

    def _write_temp_key(self, host_id: str, key_content: str) -> str:
        key_dir = Path.home() / '.matgen' / 'ssh_keys'
        key_dir.mkdir(parents=True, exist_ok=True)
        key_path = key_dir / f'{host_id}.pem'
        key_path.write_text(key_content)
        key_path.chmod(0o600)
        return str(key_path)

    async def release(self, host_id: str):
        if host_id in self._last_used:
            self._last_used[host_id] = time.time()

    async def close(self, host_id: str):
        async with self._lock:
            conn = self._connections.pop(host_id, None)
            self._last_used.pop(host_id, None)
            if conn and not conn.is_closed():
                conn.close()
                await conn.wait_closed()

    async def close_all(self):
        async with self._lock:
            for host_id, conn in list(self._connections.items()):
                if not conn.is_closed():
                    conn.close()
                    await conn.wait_closed()
            self._connections.clear()
            self._last_used.clear()

    async def _heartbeat_loop(self):
        while self._running:
            try:
                await asyncio.sleep(30)
                async with self._lock:
                    for host_id, conn in list(self._connections.items()):
                        if conn.is_closed():
                            self._connections.pop(host_id, None)
                            self._last_used.pop(host_id, None)
                            continue
                        try:
                            await conn.run('echo keepalive', timeout=10)
                        except Exception:
                            self._connections.pop(host_id, None)
                            self._last_used.pop(host_id, None)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning('SSHPool heartbeat error: %s', exc)

    async def _cleanup_loop(self):
        while self._running:
            try:
                await asyncio.sleep(60)
                now = time.time()
                async with self._lock:
                    for host_id in list(self._connections.keys()):
                        last = self._last_used.get(host_id, 0)
                        if now - last > 7200:
                            conn = self._connections.pop(host_id, None)
                            self._last_used.pop(host_id, None)
                            if conn and not conn.is_closed():
                                conn.close()
                                await conn.wait_closed()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning('SSHPool cleanup error: %s', exc)
