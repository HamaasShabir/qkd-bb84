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
