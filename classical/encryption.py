# =============================================================================
# classical/encryption.py — AES-256-CBC with HMAC-SHA256 authentication
# =============================================================================

import os
import hmac
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

BLOCK = 16
IV_SZ = 16
MAC_SZ = 32


class Encryption:
    def __init__(self, aes_key: bytes):
        if len(aes_key) != 32:
            raise ValueError("AES key must be exactly 32 bytes (256 bits).")
        self.key = aes_key

    def encrypt(self, plaintext: str) -> bytes:
        """
        Returns: [16-byte IV] + [ciphertext] + [32-byte HMAC]
        """
        iv         = os.urandom(IV_SZ)
        cipher     = AES.new(self.key, AES.MODE_CBC, iv)
        ciphertext = cipher.encrypt(pad(plaintext.encode("utf-8"), BLOCK))
        mac        = hmac.new(self.key, iv + ciphertext, hashlib.sha256).digest()
        return iv + ciphertext + mac

    def decrypt(self, payload: bytes) -> str:
        """
        Verifies HMAC then decrypts. Raises ValueError on any tamper.
        """
        if len(payload) < IV_SZ + MAC_SZ + BLOCK:
            raise ValueError("Payload too short — possibly corrupted.")
        iv         = payload[:IV_SZ]
        mac        = payload[-MAC_SZ:]
        ciphertext = payload[IV_SZ:-MAC_SZ]

        expected = hmac.new(self.key, iv + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(mac, expected):
            raise ValueError("HMAC mismatch — message tampered or wrong key.")

        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        return unpad(cipher.decrypt(ciphertext), BLOCK).decode("utf-8")

    def ciphertext_hex(self, payload: bytes) -> str:
        return payload[IV_SZ:-MAC_SZ].hex().upper()

    def payload_info(self, payload: bytes) -> dict:
        return {
            "total_bytes":      len(payload),
            "iv_hex":           payload[:IV_SZ].hex().upper(),
            "ciphertext_bytes": len(payload) - IV_SZ - MAC_SZ,
            "ciphertext_hex":   self.ciphertext_hex(payload),
            "hmac_hex":         payload[-MAC_SZ:].hex().upper(),
        }
