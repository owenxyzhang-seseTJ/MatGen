"""
Slurm HPC Tools — 远程作业提交、状态查询、结果获取、取消。
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import re
import shlex
import tempfile
import uuid
from pathlib import Path
from typing import Optional

import asyncssh

from . import SSHKeyManager
from .pool import SSHPool
from .host_manager import SSHHostConfig, SSHHostManager
from app.db import get_db

logger = logging.getLogger(__name__)

# Slurm 默认提交脚本模板
DEFAULT_SLURM_TEMPLATE = """#!/bin/bash
#SBATCH -J {job_name}
#SBATCH -o {job_name}.o%j
#SBATCH -e {job_name}.e%j
#SBATCH --partition={partition}
#SBATCH -N {nodes}
#SBATCH -n {ntasks}
#SBATCH -t {walltime}
{extra_directives}

cd {work_dir} || exit 1

{command}
"""


def _replace_template(template: str, vars: dict) -> str:
    """替换模板变量。%j 等 Slurm 内置变量保留原样。"""
    result = template
    for k, v in vars.items():
        result = result.replace('{' + k + '}', str(v))
    return result


def _find_host(host_id: str) -> SSHHostConfig | None:
    if not host_id:
        return None
    with get_db() as db:
        return SSHHostManager(db).get_host(host_id)


def _control_path(host: SSHHostConfig) -> str:
    key = re.sub(r'[^A-Za-z0-9_.-]+', '_', f'{host.username}@{host.hostname}:{host.port}')[:80]
    return f'~/.matgen/ssh_mux/{key}.sock'


def _ssh_target(host: SSHHostConfig) -> str:
    target = host.hostname
    if host.username:
        target = f'{host.username}@{target}'
    parts = [
        'ssh',
        '-o', 'BatchMode=yes',
        '-o', 'ConnectTimeout=20',
        '-o', 'ServerAliveInterval=30',
        '-o', 'ServerAliveCountMax=4',
        '-o', 'ControlMaster=auto',
        '-o', 'ControlPersist=2h',
        '-o', f'ControlPath={_control_path(host)}',
    ]
    # For aliases such as "tongjihpc", do not pass -p 22; let ~/.ssh/config on
    # the jump host provide HostName, Port, IdentityFile, and other settings.
    if host.port and host.port != 22:
        parts.extend(['-p', str(host.port)])
    parts.append(target)
    return ' '.join(shlex.quote(part) for part in parts)


async def _jump_connection(host: SSHHostConfig):
    jump_host = _find_host(host.jump_host_id)
    if not jump_host:
        raise RuntimeError(f'Jump host not found: {host.jump_host_id}')
    return await SSHPool.get_instance().get_connection(jump_host)


async def _run_remote(host: SSHHostConfig, command: str, timeout: int = 30):
    """Run a shell command on a host, including alias-based double-hop hosts.

    When jump_host_id is set, the command is executed from the jump host via
    its local ssh config. This supports chained SSH where
    target host credentials are managed by the jump host.
    """
    if host.jump_host_id:
        conn = await _jump_connection(host)
        await conn.run('mkdir -p ~/.matgen/ssh_mux && chmod 700 ~/.matgen ~/.matgen/ssh_mux', timeout=10)
        return await conn.run(f'{_ssh_target(host)} {shlex.quote(command)}', timeout=timeout)
    conn = await SSHPool.get_instance().get_connection(host)
    return await conn.run(command, timeout=timeout)


async def preconnect_ssh_hosts(scope: str = 'tongji') -> dict:
    """Warm SSH pool connections, preferring Tongji HPC and its jump host."""
    scope = (scope or 'tongji').lower()
    with get_db() as db:
        manager = SSHHostManager(db)
        hosts = manager.list_hosts()

    if scope == 'all':
      targets = hosts
    else:
      targets = [
          host for host in hosts
          if 'tongji' in f'{host.host_id} {host.name} {host.hostname}'.lower()
      ] or hosts[:1]

    results = []
    for host in targets:
        started = __import__('time').time()
        try:
            pool = SSHPool.get_instance()
            if host.jump_host_id:
                jump_host = _find_host(host.jump_host_id)
                if jump_host:
                    await pool.get_connection(jump_host)
                    with get_db() as db:
                        SSHHostManager(db).update_status(jump_host.host_id, 'online')
            result = await _run_remote(host, 'hostname', timeout=25)
            success = result.exit_status == 0
            with get_db() as db:
                SSHHostManager(db).update_status(host.host_id, 'online' if success else 'offline')
            results.append({
                'hostId': host.host_id,
                'name': host.name,
                'success': success,
                'message': result.stdout.strip() if success else (result.stderr.strip() or result.stdout.strip()),
                'elapsedMs': int((__import__('time').time() - started) * 1000),
                'jumpHostId': host.jump_host_id,
                'reusedPool': True,
            })
        except Exception as exc:
            with get_db() as db:
                SSHHostManager(db).update_status(host.host_id, 'offline')
            message = str(exc) or exc.__class__.__name__
            results.append({
                'hostId': host.host_id,
                'name': host.name,
                'success': False,
                'message': message,
                'elapsedMs': int((__import__('time').time() - started) * 1000),
                'jumpHostId': host.jump_host_id,
                'reusedPool': False,
            })

    return {
        'ok': any(item['success'] for item in results) if results else False,
        'scope': scope,
        'results': results,
    }


async def _upload_text_remote(host: SSHHostConfig, remote_path: str, content: str, timeout: int = 30):
    encoded = base64.b64encode(content.encode()).decode()
    remote = Path(remote_path)
    cmd = (
        f'mkdir -p {shlex.quote(str(remote.parent))} && '
        f"base64 -d > {shlex.quote(str(remote))} <<'__MATGEN_B64__'\n"
        f'{encoded}\n'
        '__MATGEN_B64__'
    )
    result = await _run_remote(host, cmd, timeout=timeout)
    if result.exit_status != 0:
        raise RuntimeError(result.stderr.strip() or f'Failed to upload {remote_path}')
    return result


async def run_remote_command(host: SSHHostConfig, command: str, timeout: int = 30):
    """Public wrapper used by workflow tools."""
    return await _run_remote(host, command, timeout=timeout)


async def upload_text_remote(host: SSHHostConfig, remote_path: str, content: str, timeout: int = 30):
    """Public wrapper used by workflow tools."""
    return await _upload_text_remote(host, remote_path, content, timeout=timeout)


async def upload_tree_remote(host: SSHHostConfig, local_dir: Path, remote_dir: str, timeout: int = 120) -> dict:
    """Upload a text-heavy workflow directory to a remote host.

    RASPA/VASP staging inputs are text files, so this intentionally avoids a
    dependency on direct scp through macOS for double-hop WSL hosts.
    """
    local_dir = Path(local_dir).resolve()
    if not local_dir.exists() or not local_dir.is_dir():
        raise RuntimeError(f'Local directory not found: {local_dir}')
    result = await _run_remote(host, f'mkdir -p {shlex.quote(remote_dir)}', timeout=timeout)
    if result.exit_status != 0:
        raise RuntimeError(result.stderr.strip() or f'Failed to create {remote_dir}')

    uploaded = 0
    skipped = []
    for path in sorted(local_dir.rglob('*')):
        if path.is_dir():
            rel = path.relative_to(local_dir).as_posix()
            await _run_remote(host, f'mkdir -p {shlex.quote(remote_dir + "/" + rel)}', timeout=timeout)
            continue
        rel = path.relative_to(local_dir).as_posix()
        if path.stat().st_size > 5_000_000:
            skipped.append(rel)
            continue
        try:
            content = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            content = path.read_text(encoding='utf-8', errors='replace')
        await _upload_text_remote(host, f'{remote_dir.rstrip("/")}/{rel}', content, timeout=timeout)
        uploaded += 1
    return {'remoteDir': remote_dir, 'uploaded': uploaded, 'skipped': skipped}


async def submit_slurm_job(
    host: SSHHostConfig,
    command: str,
    job_name: str = 'urania-job',
    partition: Optional[str] = None,
    nodes: Optional[int] = None,
    ntasks: Optional[int] = None,
    walltime: Optional[str] = None,
    input_files: Optional[list[dict]] = None,  # [{name, content}]
    extra_directives: str = '',
    env_vars: Optional[dict[str, str]] = None,
    template: Optional[str] = None,
) -> dict:
    """
    通过 SSH 提交 Slurm 作业。

    返回：
      { jobId, jobName, status='submitted', submittedAt }
    """
    work_dir = host.work_dir or f'/home/{host.username}/urania-jobs'
    partition = partition or host.slurm_partition or 'compute'
    nodes = nodes or host.slurm_default_nodes or 1
    ntasks = ntasks or host.slurm_default_ntasks or 1
    walltime = walltime or host.slurm_default_walltime or '01:00:00'

    # 确保工作目录存在
    await _run_remote(host, f'mkdir -p {shlex.quote(work_dir)}', timeout=10)

    # 传输输入文件
    job_dir = f'{work_dir}/{job_name}-{uuid.uuid4().hex[:8]}'
    await _run_remote(host, f'mkdir -p {shlex.quote(job_dir)}', timeout=10)
    if input_files:
        for f in input_files:
            remote_path = f'{job_dir}/{f["name"]}'
            await _upload_text_remote(host, remote_path, f.get('content', ''), timeout=30)

    # 生成提交脚本
    tmpl = template or DEFAULT_SLURM_TEMPLATE
    script_content = _replace_template(tmpl, {
        'job_name': job_name,
        'partition': partition,
        'nodes': str(nodes),
        'ntasks': str(ntasks),
        'walltime': walltime,
        'work_dir': job_dir,
        'command': command,
        'extra_directives': extra_directives,
    })

    # 写入提交脚本
    script_remote = f'{job_dir}/submit.sh'
    await _upload_text_remote(host, script_remote, script_content, timeout=30)

    # sbatch
    result = await _run_remote(host, f'cd {shlex.quote(job_dir)} && sbatch submit.sh', timeout=30)
    stdout = result.stdout.strip()
    stderr = result.stderr.strip()

    # 解析 job ID
    job_id = ''
    m = re.search(r'Submitted batch job (\d+)', stdout)
    if m:
        job_id = m.group(1)
    elif not stderr:
        job_id = stdout

    if not job_id:
        raise RuntimeError(f'sbatch failed: stdout={stdout} stderr={stderr}')

    return {
        'jobId': job_id,
        'jobName': job_name,
        'status': 'submitted',
        'submittedAt': int(__import__('time').time() * 1000),
        'workDir': job_dir,
    }


async def check_slurm_job(
    host: SSHHostConfig,
    job_id: str,
) -> dict:
    """查询 Slurm 作业状态（sacct + squeue fallback）。"""
    # 先试 sacct（完成后也能查）
    result = await _run_remote(
        host,
        f'sacct -j {shlex.quote(job_id)} --format=JobID,JobName,State,ExitCode,Elapsed --noheader -P 2>/dev/null | head -2',
        timeout=15,
    )
    stdout = result.stdout.strip()

    if stdout:
        lines = [l.strip() for l in stdout.split('\n') if l.strip()]
        # 取第一行不是 .batch 后缀的
        for line in lines:
            parts = line.split('|')
            if len(parts) >= 3 and not parts[0].endswith('.batch'):
                return {
                    'jobId': job_id,
                    'name': parts[1] if len(parts) > 1 else '',
                    'state': parts[2] if len(parts) > 2 else 'UNKNOWN',
                    'exitCode': parts[3] if len(parts) > 3 else '',
                    'elapsed': parts[4] if len(parts) > 4 else '',
                }

    # fallback: squeue
    result = await _run_remote(
        host,
        f'squeue -j {shlex.quote(job_id)} -o "%i %j %T %M" --noheader 2>/dev/null',
        timeout=15,
    )
    stdout = result.stdout.strip()
    if stdout:
        parts = stdout.split()
        return {
            'jobId': parts[0] if len(parts) > 0 else job_id,
            'name': parts[1] if len(parts) > 1 else '',
            'state': parts[2] if len(parts) > 2 else 'UNKNOWN',
            'elapsed': parts[3] if len(parts) > 3 else '',
        }

    return {'jobId': job_id, 'state': 'NOT_FOUND'}


async def fetch_slurm_output(
    host: SSHHostConfig,
    job_id: str,
    remote_path: str,
) -> dict:
    """从远程主机 scp 回文件。"""
    # 读远程文件内容
    result = await _run_remote(host, f'cat {shlex.quote(remote_path)}', timeout=30)
    content = result.stdout

    return {
        'jobId': job_id,
        'path': remote_path,
        'content': content,
        'size': len(content),
    }


async def cancel_slurm_job(
    host: SSHHostConfig,
    job_id: str,
) -> dict:
    """取消 Slurm 作业。"""
    result = await _run_remote(host, f'scancel {shlex.quote(job_id)}', timeout=15)
    return {
        'jobId': job_id,
        'status': 'cancelled',
        'message': result.stderr.strip() or 'Cancelled',
    }


async def test_ssh_connection(
    host: SSHHostConfig,
) -> dict:
    """测试 SSH 连接，返回连接信息和运行时间。"""
    pool = SSHPool.get_instance()
    try:
        result = await _run_remote(host, 'uname -a', timeout=15)
        hostname_res = await _run_remote(host, 'hostname', timeout=10)
        return {
            'success': True,
            'hostname': hostname_res.stdout.strip(),
            'uname': result.stdout.strip(),
            'message': f'Connected to {host.hostname}:{host.port}',
        }
    except Exception as exc:
        return {
            'success': False,
            'message': str(exc),
        }
