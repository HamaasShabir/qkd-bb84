# =============================================================================
# security/distinguisher.py — Noise vs. eavesdropper statistical analysis
# =============================================================================

import math
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import CHANNEL_NOISE_FLOOR, QBER_THRESHOLD, SUSPICIOUS_MARGIN


class Distinguisher:
    CLEAN       = "CLEAN"
    SUSPICIOUS  = "SUSPICIOUS"
    COMPROMISED = "COMPROMISED"

    def __init__(self,
                 noise_floor: float = CHANNEL_NOISE_FLOOR,
                 threshold: float   = QBER_THRESHOLD,
                 margin: float      = SUSPICIOUS_MARGIN):
        self.noise_floor = noise_floor
        self.threshold   = threshold
        self.margin      = margin

    def analyse(self, qber: float, sample_size: int) -> dict:
        """
        Classify channel security and estimate Eve's intercept fraction.

        Eve adds ~0.25 per intercepted qubit to QBER:
          Eve wrong basis 50% × wrong result 50% = 25% error per intercepted qubit.
        """
        anomalous    = max(0.0, qber - self.noise_floor)
        eve_fraction = min(1.0, anomalous / 0.25) if anomalous > 0 else 0.0
        confidence   = self._confidence(qber, sample_size)

        safe_limit = self.noise_floor + self.margin

        if qber <= safe_limit:
            classification = self.CLEAN
            description    = (
                f"QBER {qber:.2%} is within noise floor ({self.noise_floor:.0%} "
                f"+ {self.margin:.0%} margin). No eavesdropper detected."
            )
        elif qber < self.threshold:
            classification = self.SUSPICIOUS
            description    = (
                f"QBER {qber:.2%} is above noise floor but below abort threshold "
                f"({self.threshold:.0%}). Possible partial interception of "
                f"~{eve_fraction:.0%} of qubits. Proceeding with caution."
            )
        else:
            classification = self.COMPROMISED
            description    = (
                f"QBER {qber:.2%} exceeds abort threshold ({self.threshold:.0%}). "
                f"Estimated ~{eve_fraction:.0%} of qubits intercepted. "
                "Session will be aborted."
            )

        return {
            "classification":   classification,
            "eve_fraction_pct": round(eve_fraction * 100, 1),
            "confidence_pct":   round(confidence * 100, 1),
            "qber":             round(qber, 4),
            "anomalous_error":  round(anomalous, 4),
            "noise_floor":      self.noise_floor,
            "threshold":        self.threshold,
            "sample_size":      sample_size,
            "description":      description,
        }

    def _confidence(self, qber: float, n: int) -> float:
        if n <= 0 or not (0 < qber < 1):
            return 1.0 if n > 0 else 0.0
        se   = math.sqrt(qber * (1 - qber) / n)
        if se == 0:
            return 1.0
        safe_limit = self.noise_floor + self.margin
        if qber <= safe_limit:
            z = (safe_limit - qber) / se
        elif qber >= self.threshold:
            z = (qber - self.threshold) / se
        else:
            z = min(qber - safe_limit, self.threshold - qber) / se
        return min(0.999, max(0.0, math.erf(z / math.sqrt(2))))
