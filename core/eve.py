# =============================================================================
# core/eve.py — Eve: intercept-resend eavesdropper
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from config import EVE_INTERCEPT_PROB, RECTILINEAR, DIAGONAL, SIMULATION_SHOTS


class Eve:
    def __init__(self, intercept_prob: float = EVE_INTERCEPT_PROB):
        self.intercept_prob      = intercept_prob
        self.simulator           = AerSimulator()
        self.num_intercepted     = 0
        self.num_wrong_basis     = 0
        self.intercepted_indices = []
        self.eve_bits            = []   # Eve's measured bits
        self.eve_bases           = []   # Eve's chosen bases

    def _random_basis(self) -> int:
        return secrets.randbelow(2)
