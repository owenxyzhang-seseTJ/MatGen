"""SSH host management and Slurm job routes."""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException

from ..db import get_db
from ..services.ssh.host_manager import SSHHostConfig, SSHHostManager
from ..services.ssh.hpc_tools import (
    test_ssh_connection,
    submit_slurm_job,
    check_slurm_job,
    fetch_slurm_output,
    cancel_slurm_job,
    preconnect_ssh_hosts,
)

logger = logging.getLogger('urania.backend')
router = APIRouter()


@router.get('/api/ssh/hosts')
async def list_ssh_hosts():
    """List all configured SSH hosts (without secrets)."""
    with get_db() as db:
        manager = SSHHostManager(db)
        hosts = manager.list_hosts()
        return {'hosts': [h.to_dict(include_secrets=False) for h in hosts]}


@router.get('/api/ssh/hosts/{host_id}')
async def get_ssh_host(host_id: str):
    """Get a single SSH host config (without secrets)."""
    with get_db() as db:
        manager = SSHHostManager(db)
        host = manager.get_host(host_id)
        if not host:
            raise HTTPException(404, f'SSH host {host_id} not found')
        return host.to_dict(include_secrets=False)


@router.post('/api/ssh/hosts')
async def create_ssh_host(request: dict):
    """Create a new SSH host config (secrets encrypted at rest)."""
    config = SSHHostConfig.from_dict(request)
    if not config.hostname:
        raise HTTPException(400, 'hostname is required')
    with get_db() as db:
        manager = SSHHostManager(db)
        result = manager.create_host(config)
        logger.info('Created SSH host: %s (%s@%s)', result.name, result.username, result.hostname)
        return result.to_dict(include_secrets=False)


@router.put('/api/ssh/hosts/{host_id}')
async def update_ssh_host(host_id: str, request: dict):
    """Update an existing SSH host config."""
    with get_db() as db:
        manager = SSHHostManager(db)
        existing = manager.get_host(host_id)
        if not existing:
            raise HTTPException(404, f'SSH host {host_id} not found')
        merged = SSHHostConfig.from_dict({**existing.to_dict(include_secrets=True), **request})
        merged.host_id = host_id
        if not request.get('privateKey') and not request.get('private_key'):
            merged.private_key = existing.private_key
        if not request.get('password'):
            merged.password = existing.password
        manager.update_host(merged)
        return merged.to_dict(include_secrets=False)


@router.delete('/api/ssh/hosts/{host_id}')
async def delete_ssh_host(host_id: str):
    """Delete an SSH host config."""
    with get_db() as db:
        manager = SSHHostManager(db)
        manager.delete_host(host_id)
        from ..services.ssh.pool import SSHPool
        pool = SSHPool.get_instance()
        await pool.close(host_id)
        return {'ok': True, 'hostId': host_id}


@router.post('/api/ssh/hosts/{host_id}/test')
async def test_ssh_host(host_id: str):
    """Test SSH connection to a configured host."""
    with get_db() as db:
        manager = SSHHostManager(db)
        host = manager.get_host(host_id)
        if not host:
            raise HTTPException(404, f'SSH host {host_id} not found')
        try:
            result = await test_ssh_connection(host)
            status = 'online' if result['success'] else 'offline'
            manager.update_status(host_id, status)
            return {**result, 'hostId': host_id}
        except Exception as exc:
            manager.update_status(host_id, 'offline')
            return {'success': False, 'hostId': host_id, 'message': str(exc)}


@router.post('/api/ssh/hosts/preconnect')
async def preconnect_ssh_hosts_api(request: Optional[dict] = None):
    """Warm SSH pool connections after login. Defaults to Tongji HPC."""
    scope = (request or {}).get('scope') or 'tongji'
    return await preconnect_ssh_hosts(scope=scope)


@router.post('/api/ssh/hosts/{host_id}/submit')
async def submit_slurm(request: dict):
    """Submit a Slurm job to a configured SSH host."""
    host_id = request.get('hostId') or request.get('host_id')
    if not host_id:
        raise HTTPException(400, 'hostId is required')
    with get_db() as db:
        manager = SSHHostManager(db)
        host = manager.get_host(host_id)
        if not host:
            raise HTTPException(404, f'SSH host {host_id} not found')
        try:
            result = await submit_slurm_job(
                host=host,
                command=request.get('command', ''),
                job_name=request.get('jobName') or request.get('job_name', 'urania-job'),
                partition=request.get('partition'),
                nodes=request.get('nodes'),
                ntasks=request.get('ntasks'),
                walltime=request.get('walltime'),
                input_files=request.get('inputFiles') or request.get('input_files'),
                extra_directives=request.get('extraDirectives') or request.get('extra_directives', ''),
                env_vars=request.get('envVars') or request.get('env_vars'),
                template=request.get('template'),
            )
            return result
        except Exception as exc:
            logger.error(f'Slurm submit failed: {exc}', exc_info=True)
            raise HTTPException(500, f'Slurm submission failed: {exc}')


@router.get('/api/ssh/jobs/{host_id}/{job_id}')
async def check_job(host_id: str, job_id: str):
    """Check status of a Slurm job."""
    with get_db() as db:
        manager = SSHHostManager(db)
        host = manager.get_host(host_id)
        if not host:
            raise HTTPException(404, f'SSH host {host_id} not found')
        try:
            result = await check_slurm_job(host, job_id)
            return result
        except Exception as exc:
            raise HTTPException(500, f'Job check failed: {exc}')


@router.post('/api/ssh/jobs/{host_id}/{job_id}/cancel')
async def cancel_job(host_id: str, job_id: str):
    """Cancel a Slurm job."""
    with get_db() as db:
        manager = SSHHostManager(db)
        host = manager.get_host(host_id)
        if not host:
            raise HTTPException(404, f'SSH host {host_id} not found')
        try:
            result = await cancel_slurm_job(host, job_id)
            return result
        except Exception as exc:
            raise HTTPException(500, f'Cancel failed: {exc}')


@router.post('/api/ssh/jobs/{host_id}/{job_id}/fetch')
async def fetch_output(host_id: str, job_id: str, request: dict):
    """Fetch output file from a completed Slurm job."""
    path = request.get('path') or request.get('remotePath') or request.get('remote_path', '')
    if not path:
        raise HTTPException(400, 'remotePath is required')
    with get_db() as db:
        manager = SSHHostManager(db)
        host = manager.get_host(host_id)
        if not host:
            raise HTTPException(404, f'SSH host {host_id} not found')
        try:
            result = await fetch_slurm_output(host, job_id, path)
            return result
        except Exception as exc:
            raise HTTPException(500, f'Fetch failed: {exc}')
