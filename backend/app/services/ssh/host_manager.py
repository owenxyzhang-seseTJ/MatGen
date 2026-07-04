"""
SSH Host 持久化管理器.
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Optional

from . import SSHKeyManager
from app.db import UraniaDB

logger = logging.getLogger(__name__)


class SSHHostConfig:
    """单个 SSH Host 配置（内存表示）。"""
    def __init__(
        self,
        host_id: str = '',
        name: str = '',
        hostname: str = '',
        port: int = 22,
        username: str = '',
        auth_method: str = 'key',       # 'key' | 'password'
        private_key: str = '',           # 原始 PEM 字符串（内存中）
        password: str = '',              # 原始密码（内存中）
        slurm_queue: str = '',
        jump_host_id: str = '',
        slurm_partition: str = '',
        slurm_default_nodes: int = 1,
        slurm_default_ntasks: int = 1,
        slurm_default_walltime: str = '01:00:00',
        work_dir: str = '',
        status: str = 'unknown',
        created_at: int = 0,
    ):
        self.host_id = host_id
        self.name = name
        self.hostname = hostname
        self.port = port
        self.username = username
        self.auth_method = auth_method
        self.private_key = private_key
        self.password = password
        self.slurm_queue = slurm_queue
        self.jump_host_id = jump_host_id
        self.slurm_partition = slurm_partition
        self.slurm_default_nodes = slurm_default_nodes
        self.slurm_default_ntasks = slurm_default_ntasks
        self.slurm_default_walltime = slurm_default_walltime
        self.work_dir = work_dir
        self.status = status
        self.created_at = created_at

    def to_dict(self, include_secrets: bool = False) -> dict:
        d = {
            'hostId': self.host_id,
            'name': self.name,
            'hostname': self.hostname,
            'port': self.port,
            'username': self.username,
            'authMethod': self.auth_method,
            'slurmQueue': self.slurm_queue,
            'jumpHostId': self.jump_host_id,
            'slurmPartition': self.slurm_partition,
            'slurmDefaultNodes': self.slurm_default_nodes,
            'slurmDefaultNtasks': self.slurm_default_ntasks,
            'slurmDefaultWalltime': self.slurm_default_walltime,
            'workDir': self.work_dir,
            'status': self.status,
            'createdAt': self.created_at,
        }
        if include_secrets:
            d['privateKey'] = self.private_key
            d['password'] = '***' if self.password else ''
        return d

    @classmethod
    def from_dict(cls, d: dict) -> 'SSHHostConfig':
        return cls(
            host_id=d.get('hostId') or d.get('host_id', ''),
            name=d.get('name', ''),
            hostname=d.get('hostname', ''),
            port=int(d.get('port', 22)),
            username=d.get('username', ''),
            auth_method=d.get('authMethod') or d.get('auth_method', 'key'),
            private_key=d.get('privateKey') or d.get('private_key', ''),
            password=d.get('password', ''),
            slurm_queue=d.get('slurmQueue') or d.get('slurm_queue', ''),
            jump_host_id=d.get('jumpHostId') or d.get('jump_host_id', ''),
            slurm_partition=d.get('slurmPartition') or d.get('slurm_partition', ''),
            slurm_default_nodes=int(d.get('slurmDefaultNodes') or d.get('slurm_default_nodes', 1)),
            slurm_default_ntasks=int(d.get('slurmDefaultNtasks') or d.get('slurm_default_ntasks', 1)),
            slurm_default_walltime=d.get('slurmDefaultWalltime') or d.get('slurm_default_walltime', '01:00:00'),
            work_dir=d.get('workDir') or d.get('work_dir', ''),
            status=d.get('status', 'unknown'),
            created_at=int(d.get('createdAt') or d.get('created_at', 0)),
        )


class SSHHostManager:
    """SSH Host CRUD with encrypted key storage."""

    def __init__(self, db: UraniaDB):
        self.db = db

    def list_hosts(self) -> list[SSHHostConfig]:
        rows = self.db.conn.execute('SELECT * FROM ssh_hosts ORDER BY created_at DESC').fetchall()
        return [self._row_to_host(dict(r)) for r in rows if r]

    def get_host(self, host_id: str) -> Optional[SSHHostConfig]:
        row = self.db.conn.execute(
            'SELECT * FROM ssh_hosts WHERE host_id = ?', (host_id,)
        ).fetchone()
        return self._row_to_host(dict(row)) if row else None

    def create_host(self, host: SSHHostConfig) -> SSHHostConfig:
        if not host.host_id:
            host.host_id = f'ssh-{uuid.uuid4().hex[:12]}'
        host.created_at = int(time.time())

        encrypted_key = SSHKeyManager.encrypt(host.private_key) if host.private_key else ''
        encrypted_password = SSHKeyManager.encrypt(host.password) if host.password else ''

        self.db.conn.execute(
            '''INSERT INTO ssh_hosts
               (host_id, name, hostname, port, username, auth_method,
                private_key_enc, password_enc,
                jump_host_id, slurm_queue, slurm_partition,
                slurm_default_nodes, slurm_default_ntasks, slurm_default_walltime,
                work_dir, status, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (host.host_id, host.name, host.hostname, host.port, host.username,
             host.auth_method, encrypted_key, encrypted_password,
             host.jump_host_id,
             host.slurm_queue, host.slurm_partition,
             host.slurm_default_nodes, host.slurm_default_ntasks, host.slurm_default_walltime,
             host.work_dir, host.status, host.created_at),
        )
        self.db.conn.commit()
        return host

    def update_host(self, host: SSHHostConfig) -> bool:
        encrypted_key = SSHKeyManager.encrypt(host.private_key) if host.private_key else ''
        encrypted_password = SSHKeyManager.encrypt(host.password) if host.password else ''

        self.db.conn.execute(
            '''UPDATE ssh_hosts SET
               name=?, hostname=?, port=?, username=?, auth_method=?,
               private_key_enc=?, password_enc=?,
               jump_host_id=?, slurm_queue=?, slurm_partition=?,
               slurm_default_nodes=?, slurm_default_ntasks=?, slurm_default_walltime=?,
               work_dir=?, status=?, created_at=?
               WHERE host_id=?''',
            (host.name, host.hostname, host.port, host.username, host.auth_method,
             encrypted_key, encrypted_password,
             host.jump_host_id,
             host.slurm_queue, host.slurm_partition,
             host.slurm_default_nodes, host.slurm_default_ntasks, host.slurm_default_walltime,
             host.work_dir, host.status, host.created_at, host.host_id),
        )
        self.db.conn.commit()
        return True

    def delete_host(self, host_id: str) -> bool:
        self.db.conn.execute('DELETE FROM ssh_hosts WHERE host_id = ?', (host_id,))
        self.db.conn.commit()
        return True

    def update_status(self, host_id: str, status: str):
        self.db.conn.execute('UPDATE ssh_hosts SET status=? WHERE host_id=?', (status, host_id))
        self.db.conn.commit()

    def _row_to_host(self, row: dict) -> Optional[SSHHostConfig]:
        if not row:
            return None
        try:
            priv = SSHKeyManager.decrypt(row['private_key_enc']) if row.get('private_key_enc') else ''
        except Exception:
            priv = ''
        try:
            pwd = SSHKeyManager.decrypt(row['password_enc']) if row.get('password_enc') else ''
        except Exception:
            pwd = ''
        return SSHHostConfig(
            host_id=row['host_id'],
            name=row['name'],
            hostname=row['hostname'],
            port=row['port'],
            username=row['username'],
            auth_method=row['auth_method'],
            private_key=priv,
            password=pwd,
            slurm_queue=row.get('slurm_queue', ''),
            jump_host_id=row.get('jump_host_id', ''),
            slurm_partition=row.get('slurm_partition', ''),
            slurm_default_nodes=row.get('slurm_default_nodes', 1),
            slurm_default_ntasks=row.get('slurm_default_ntasks', 1),
            slurm_default_walltime=row.get('slurm_default_walltime', '01:00:00'),
            work_dir=row.get('work_dir', ''),
            status=row.get('status', 'unknown'),
            created_at=row.get('created_at', 0),
        )
