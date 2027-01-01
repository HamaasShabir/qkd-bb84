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

    def _measure(self, qc: QuantumCircuit, basis: int) -> int:
        qc_copy = qc.copy()
        if basis == DIAGONAL:
            qc_copy.h(0)
        qc_copy.measure(0, 0)
        t      = transpile(qc_copy, self.simulator)
        result = self.simulator.run(t, shots=SIMULATION_SHOTS).result()
        counts = result.get_counts()
        return int(max(counts, key=counts.get))
