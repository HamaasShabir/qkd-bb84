# =============================================================================
# security/qber.py — QBER calculation and threshold check
# =============================================================================

import secrets
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import QBER_THRESHOLD, QBER_SAMPLE_FRACTION, MIN_SIFTED_KEY_BITS


class SessionAbortException(Exception):
    def __init__(self, qber: float, threshold: float):
        self.qber      = qber
        self.threshold = threshold
        super().__init__(
            f"SESSION ABORTED — QBER {qber:.2%} exceeds threshold {threshold:.2%}. "
            "Eavesdropper detected."
        )


class KeyTooShortException(Exception):
    def __init__(self, length: int, minimum: int):
        super().__init__(
            f"Sifted key too short: {length} bits (minimum {minimum} required)."
        )


class QBER:
    def __init__(self,
                 threshold: float       = QBER_THRESHOLD,
                 sample_fraction: float = QBER_SAMPLE_FRACTION):
        self.threshold       = threshold
        self.sample_fraction = sample_fraction
