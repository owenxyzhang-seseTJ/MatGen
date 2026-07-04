"""
SSH / HPC Tool Wrappers — Plug into ToolRegistry for Urania/LLMPlanner.
"""
from __future__ import annotations

import json
import logging
import uuid
from typing import Any, Optional

from . import BaseTool, ToolResult, RiskInfo
from ..services.ssh.host_manager import SSHHostConfig, SSHHostManager
from ..services.ssh.hpc_tools import (
    test_ssh_connection as _test_ssh,
    submit_slurm_job as _submit_slurm,
    check_slurm_job as _check_slurm,
    fetch_slurm_output as _fetch_output,
    cancel_slurm_job as _cancel_slurm,
)
from ..db import get_db

logger = logging.getLogger(__name__)


def _find_host(host_id: str) -> SSHHostConfig | None:
    try:
        with get_db() as db:
            mgr = SSHHostManager(db)
            return mgr.get_host(host_id)
    except Exception as exc:
        logger.error('Error looking up SSH host %s: %s', host_id, exc)
        return None


class TestSSHConnectionTool(BaseTool):
    name = 'test_ssh_connection'
    description = 'Test SSH connection to a configured HPC host. Returns system info on success.'
    schema_ = {
        'type': 'object',
        'properties': {
            'hostId': {'type': 'string', 'description': 'The HPC host ID from configured SSH hosts'},
        },
        'required': ['hostId'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(risk_level='low', description='Test SSH connection', requires_confirmation=False)

    async def execute(self, params: dict) -> ToolResult:
        host_id = params.get('hostId', params.get('host_id', ''))
        host = _find_host(host_id)
        if not host:
            return ToolResult(data={'error': f'Host {host_id} not found'})
        result = await _test_ssh(host)
        return ToolResult(data={
            'success': result.get('success', False),
            'hostname': result.get('hostname', ''),
            'message': result.get('message', ''),
        })


class SubmitSlurmJobTool(BaseTool):
    name = 'submit_slurm_job'
    description = 'Submit a Slurm job to a configured HPC host via SSH. Input files are uploaded before sbatch.'
    schema_ = {
        'type': 'object',
        'properties': {
            'hostId': {'type': 'string', 'description': 'HPC host ID'},
            'command': {'type': 'string', 'description': 'Command to run on the compute node'},
            'jobName': {'type': 'string', 'description': 'Job name'},
            'partition': {'type': 'string', 'description': 'Slurm partition'},
            'nodes': {'type': 'integer', 'description': 'Number of nodes'},
            'ntasks': {'type': 'integer', 'description': 'Number of tasks'},
            'walltime': {'type': 'string', 'description': 'Walltime in HH:MM:SS format'},
            'inputFiles': {'type': 'array', 'items': {'type': 'object'}, 'description': 'Input files to upload'},
        },
        'required': ['hostId', 'command'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(
            risk_level='high',
            description=f'Submit Slurm job to HPC host: {params.get("hostId", "unknown")}',
            requires_confirmation=True,
        )

    async def execute(self, params: dict) -> ToolResult:
        host_id = params.get('hostId', params.get('host_id', ''))
        host = _find_host(host_id)
        if not host:
            return ToolResult(data={'error': f'Host {host_id} not found'})
        try:
            result = await _submit_slurm(
                host=host,
                command=params.get('command', ''),
                job_name=params.get('jobName') or params.get('job_name', 'urania-job'),
                partition=params.get('partition'),
                nodes=params.get('nodes'),
                ntasks=params.get('ntasks'),
                walltime=params.get('walltime'),
                input_files=params.get('inputFiles') or params.get('input_files'),
            )
            return ToolResult(data=result)
        except Exception as exc:
            return ToolResult(data={'error': str(exc)})


class CheckSlurmJobTool(BaseTool):
    name = 'check_slurm_job'
    description = 'Check status of a submitted Slurm job (sacct/squeue).'
    schema_ = {
        'type': 'object',
        'properties': {
            'hostId': {'type': 'string', 'description': 'HPC host ID'},
            'jobId': {'type': 'string', 'description': 'Slurm job ID'},
        },
        'required': ['hostId', 'jobId'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(risk_level='low', description='Check Slurm job status', requires_confirmation=False)

    async def execute(self, params: dict) -> ToolResult:
        host_id = params.get('hostId', params.get('host_id', ''))
        job_id = params.get('jobId', params.get('job_id', ''))
        host = _find_host(host_id)
        if not host:
            return ToolResult(data={'error': f'Host {host_id} not found'})
        try:
            result = await _check_slurm(host, job_id)
            return ToolResult(data=result)
        except Exception as exc:
            return ToolResult(data={'error': str(exc)})


class FetchSlurmOutputTool(BaseTool):
    name = 'fetch_slurm_output'
    description = 'Fetch output file content from a completed Slurm job (scp-based).'
    schema_ = {
        'type': 'object',
        'properties': {
            'hostId': {'type': 'string', 'description': 'HPC host ID'},
            'jobId': {'type': 'string', 'description': 'Slurm job ID'},
            'remotePath': {'type': 'string', 'description': 'Remote file path to fetch'},
        },
        'required': ['hostId', 'jobId', 'remotePath'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(risk_level='medium', description='Fetch Slurm job output', requires_confirmation=False)

    async def execute(self, params: dict) -> ToolResult:
        host_id = params.get('hostId', params.get('host_id', ''))
        job_id = params.get('jobId', params.get('job_id', ''))
        path = params.get('remotePath') or params.get('remote_path', '')
        host = _find_host(host_id)
        if not host:
            return ToolResult(data={'error': f'Host {host_id} not found'})
        try:
            result = await _fetch_output(host, job_id, path)
            return ToolResult(data={'jobId': job_id, 'path': path, 'content': result.get('content', ''), 'size': result.get('size', 0)})
        except Exception as exc:
            return ToolResult(data={'error': str(exc)})


class CancelSlurmJobTool(BaseTool):
    name = 'cancel_slurm_job'
    description = 'Cancel a running Slurm job.'
    schema_ = {
        'type': 'object',
        'properties': {
            'hostId': {'type': 'string', 'description': 'HPC host ID'},
            'jobId': {'type': 'string', 'description': 'Slurm job ID'},
        },
        'required': ['hostId', 'jobId'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(
            risk_level='high',
            description=f'Cancel Slurm job {params.get("jobId", "unknown")}',
            requires_confirmation=True,
        )

    async def execute(self, params: dict) -> ToolResult:
        host_id = params.get('hostId', params.get('host_id', ''))
        job_id = params.get('jobId', params.get('job_id', ''))
        host = _find_host(host_id)
        if not host:
            return ToolResult(data={'error': f'Host {host_id} not found'})
        try:
            result = await _cancel_slurm(host, job_id)
            return ToolResult(data=result)
        except Exception as exc:
            return ToolResult(data={'error': str(exc)})
