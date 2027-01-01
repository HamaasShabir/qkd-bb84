# =============================================================================
# core/channel.py — Quantum channel with optional noise and Eve
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import CHANNEL_NOISE_FLOOR
