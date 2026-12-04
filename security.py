import base64
import re
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def derive_vault_key(master_password: str, salt: bytes) -> bytes:
    # Fernet requires a URL-safe base64-encoded 32-byte key.
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=600_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(master_password.encode("utf-8")))

def encrypt_password(plain_text: str, key: bytes) -> bytes:
    return Fernet(key).encrypt(plain_text.encode("utf-8"))

def decrypt_password(cipher_text: bytes, key: bytes) -> str:
    return Fernet(key).decrypt(cipher_text).decode("utf-8")

def valid_website(value: str) -> bool:
    value = (value or "").strip()
    if len(value) > 255:
        return False
    # Accept a domain or a full http(s) URL. Do not allow javascript: etc.
    if re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}", value):
        return True
    return bool(re.fullmatch(r"https?://[^\s/$.?#].[^\s]*", value, re.IGNORECASE))

def valid_text(value: str, max_len: int = 255) -> bool:
    return isinstance(value, str) and 0 < len(value.strip()) <= max_len
