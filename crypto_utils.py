# crypto_utils.py
import os
import base64
import hmac
import hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def derive_key(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    return kdf.derive(passphrase.encode('utf-8'))

def encrypt_file(data: bytes, passphrase: str) -> str:
    salt = os.urandom(16)
    iv = os.urandom(16)
    key = derive_key(passphrase, salt)

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    pad_len = 16 - (len(data) % 16)
    padded_data = data + bytes([pad_len]) * pad_len
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()

    # --- NEW: Create HMAC for integrity ---
    # HMAC uses the same key, over (salt + iv + ciphertext)
    h = hmac.new(key, salt + iv + ciphertext, hashlib.sha256)
    hmac_digest = h.digest()

    # Combine: salt + iv + ciphertext + hmac (32 bytes)
    combined = salt + iv + ciphertext + hmac_digest
    return base64.b64encode(combined).decode('utf-8')

def decrypt_file(encrypted_b64: str, passphrase: str) -> bytes:
    combined = base64.b64decode(encrypted_b64)
    
    # Extract parts (last 32 bytes are HMAC)
    salt = combined[:16]
    iv = combined[16:32]
    hmac_digest = combined[-32:]
    ciphertext = combined[32:-32]

    key = derive_key(passphrase, salt)

    # --- NEW: Verify HMAC before decrypting ---
    h = hmac.new(key, salt + iv + ciphertext, hashlib.sha256)
    if not hmac.compare_digest(h.digest(), hmac_digest):
        raise ValueError("Integrity check failed! File has been tampered with or wrong passphrase.")

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(ciphertext) + decryptor.finalize()
    pad_len = padded_data[-1]
    return padded_data[:-pad_len]