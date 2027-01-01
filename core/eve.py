# =============================================================================
# core/eve.py — Eve: intercept-resend eavesdropper
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from config import EVE_INTERCEPT_PROB, RECTILINEAR, DIAGONAL, SIMULATION_SHOTS
