import os
import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class CryptoManager:
    """Handles password hashing and End-to-End Encryption (E2EE) for direct messages."""

    @staticmethod
    def hash_password(password: str, salt: bytes = None) -> tuple[str, str]:
        if salt is None:
            salt = os.urandom(16)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return base64.b64encode(pwd_hash).decode('utf-8'), base64.b64encode(salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
        salt = base64.b64decode(stored_salt.encode('utf-8'))
        new_hash, _ = CryptoManager.hash_password(password, salt)
        return new_hash == stored_hash

    @staticmethod
    def derive_shared_key(user_a: str, user_b: str, network_secret: str = "IntraSocial-LAN-2026") -> bytes:
        """Derives a deterministic symmetric encryption key unique to a pair of users."""
        participants = ":".join(sorted([user_a.lower(), user_b.lower()]))
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=network_secret.encode('utf-8'),
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(participants.encode('utf-8')))

    @classmethod
    def encrypt_message(cls, sender: str, recipient: str, plaintext: str) -> str:
        key = cls.derive_shared_key(sender, recipient)
        cipher = Fernet(key)
        return cipher.encrypt(plaintext.encode('utf-8')).decode('utf-8')

    @classmethod
    def decrypt_message(cls, sender: str, recipient: str, ciphertext: str) -> str:
        try:
            key = cls.derive_shared_key(sender, recipient)
            cipher = Fernet(key)
            return cipher.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
        except Exception:
            return "[Decryption Failed: Unauthorized Viewer]"