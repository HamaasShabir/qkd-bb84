# =============================================================================
# security/qber.py — QBER calculation and threshold check
# =============================================================================

import secrets
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import QBER_THRESHOLD, QBER_SAMPLE_FRACTION, MIN_SIFTED_KEY_BITS
