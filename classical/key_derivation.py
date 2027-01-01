# =============================================================================
# classical/key_derivation.py — Sifted key bits → AES-256 key via SHA-256
# =============================================================================

import hashlib
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import MIN_SIFTED_KEY_BITS


class KeyTooShortException(Exception):
    def __init__(self, length, minimum):
        super().__init__(f"Key too short: {length} bits (need {minimum}).")


class KeyDerivation:

    @staticmethod
    def derive(sifted_bits: np.ndarray) -> tuple:
        """
        Convert sifted key bits → 256-bit AES key.
        Returns (aes_key_bytes, fingerprint_str).
        """
        n = len(sifted_bits)
        if n < MIN_SIFTED_KEY_BITS:
            raise KeyTooShortException(n, MIN_SIFTED_KEY_BITS)

        # Pad to multiple of 8
        padded = list(sifted_bits)
        while len(padded) % 8 != 0:
            padded.append(0)

        raw_bytes = bytes(
            int("".join(str(int(b)) for b in padded[i:i+8]), 2)
            for i in range(0, len(padded), 8)
        )

        aes_key     = hashlib.sha256(raw_bytes).digest()   # Always 32 bytes
        fingerprint = aes_key.hex()[:16].upper()            # First 8 bytes as hex string

        return aes_key, fingerprint

    @staticmethod
    def fingerprints_match(fp1: str, fp2: str) -> bool:
        return fp1.upper() == fp2.upper()
