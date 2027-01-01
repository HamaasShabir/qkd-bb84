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
