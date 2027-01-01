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

    def calculate(self, alice_sifted: np.ndarray,
                  bob_sifted: np.ndarray):
        """
        Sample a fraction of the sifted key, compute error rate, check threshold.
        Returns (report_dict, remaining_indices) or raises SessionAbortException.
        """
        n = len(alice_sifted)
        if n < MIN_SIFTED_KEY_BITS:
            raise KeyTooShortException(n, MIN_SIFTED_KEY_BITS)

        num_sample  = max(1, int(n * self.sample_fraction))
        all_idx     = list(range(n))

        # Secure Fisher-Yates shuffle
        for i in range(len(all_idx) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            all_idx[i], all_idx[j] = all_idx[j], all_idx[i]

        sample_idx    = np.array(all_idx[:num_sample])
        remaining_idx = np.array(all_idx[num_sample:])

        errors = int(np.sum(alice_sifted[sample_idx] != bob_sifted[sample_idx]))
        qber   = errors / num_sample
        passed = qber <= self.threshold

        report = {
            "qber":             round(qber, 4),
            "qber_pct":         round(qber * 100, 2),
            "errors_found":     errors,
            "sample_size":      num_sample,
            "sifted_length":    n,
            "remaining_length": len(remaining_idx),
            "threshold":        self.threshold,
            "threshold_pct":    round(self.threshold * 100, 1),
            "passed":           passed,
            "verdict":          "SECURE" if passed else "EAVESDROPPER DETECTED",
        }

        if not passed:
            raise SessionAbortException(qber, self.threshold)

        return report, remaining_idx

    @staticmethod
    def running_qber(alice_bits: np.ndarray,
                     bob_bits: np.ndarray) -> np.ndarray:
        """Running QBER array for live graph plotting."""
        if len(alice_bits) == 0:
            return np.array([])
        errors     = (alice_bits != bob_bits).astype(float)
        cumulative = np.cumsum(errors)
        positions  = np.arange(1, len(errors) + 1)
        return cumulative / positions
