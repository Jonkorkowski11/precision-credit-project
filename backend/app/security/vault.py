"""
=============================================================================
PERCISION CREDIT REPAIR — Security Vault (AES-256 Fernet Encryption)
=============================================================================
Military-grade encryption for PII (SSN, DOB).
All sensitive data is encrypted at rest using Fernet symmetric encryption.
=============================================================================
"""

import logging
from cryptography.fernet import Fernet
from app.config import settings

logger = logging.getLogger("PercisionCore.Vault")


class SecurityVault:
    """
    AES-256 Fernet encryption vault for PII data.

    - encrypt(plaintext) -> ciphertext string
    - decrypt(ciphertext) -> plaintext string

    The FERNET_KEY must be set in environment. If missing, a new key is
    generated (development only — will lose data on restart).
    """

    _key: str = settings.FERNET_KEY
    _cipher_suite: Fernet | None = None

    @classmethod
    def _get_cipher(cls) -> Fernet:
        if cls._cipher_suite is None:
            if not cls._key:
                cls._key = Fernet.generate_key().decode()
                logger.warning(
                    "⚠️  No FERNET_KEY in env — generated ephemeral key. "
                    "Data will be LOST on restart. Set FERNET_KEY in .env for production."
                )
            cls._cipher_suite = Fernet(cls._key.encode())
        return cls._cipher_suite

    @classmethod
    def encrypt(cls, data: str) -> str:
        """Encrypt a plaintext string. Returns base64-encoded ciphertext."""
        return cls._get_cipher().encrypt(data.encode()).decode()

    @classmethod
    def decrypt(cls, encrypted_data: str) -> str:
        """Decrypt a Fernet-encrypted string back to plaintext."""
        return cls._get_cipher().decrypt(encrypted_data.encode()).decode()

    @classmethod
    def generate_key(cls) -> str:
        """Generate a new Fernet key (for initial setup)."""
        return Fernet.generate_key().decode()
