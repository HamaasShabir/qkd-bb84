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
