"""
SSH / HPC 模块.

架构：
  - SSHKeyManager: Fernet 加密密钥存储
  - SSHPool: 异步连接池（缓存 + 心跳 + 自动重连）
  - SSHToolRegistry: 注册所有 SSH 相关 tool
  - DB SSH hosts 表: 持久化 HPC 连接配置
"""
from __future__ import annotations

import os
import json
import base64
import logging
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


# ─── 加密密钥管理 ────────────────────────────────────────────────

class SSHKeyManager:
    """Fernet 加密/解密 SSH 私钥和密码。

    密钥来源（优先级）：
    1. 环境变量 MATGEN_SSH_ENCRYPTION_KEY（32 bytes base64）
    2. 自动生成并保存到 ~/.matgen/ssh_encryption.key
    """

    _fernet: Optional[Fernet] = None

    @classmethod
    def _get_or_create_key(cls) -> bytes:
        key_b64 = os.environ.get('MATGEN_SSH_ENCRYPTION_KEY')
        if key_b64:
            try:
                return base64.urlsafe_b64decode(key_b64)
            except Exception as exc:
                logger.warning('Invalid MATGEN_SSH_ENCRYPTION_KEY: %s — generating new', exc)

        key_file = Path.home() / '.matgen' / 'ssh_encryption.key'
        if key_file.exists():
            return key_file.read_bytes()

        # Generate new key
        key = Fernet.generate_key()
        key_file.parent.mkdir(parents=True, exist_ok=True)
        key_file.write_bytes(key)
        key_file.chmod(0o600)
        logger.info('Generated new SSH encryption key at %s', key_file)
        return key

    @classmethod
    def get_fernet(cls) -> Fernet:
        if cls._fernet is None:
            cls._fernet = Fernet(cls._get_or_create_key())
        return cls._fernet

    @classmethod
    def encrypt(cls, plaintext: str) -> str:
        """返回 base64 编码的密文。"""
        f = cls.get_fernet()
        return f.encrypt(plaintext.encode('utf-8')).decode('utf-8')

    @classmethod
    def decrypt(cls, ciphertext: str) -> str:
        f = cls.get_fernet()
        return f.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
