# =============================================================================
# core/alice.py — Alice: qubit generation and encoding
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import NUM_QUBITS, RECTILINEAR, DIAGONAL


class Alice:
    def __init__(self, num_qubits: int = NUM_QUBITS):
        self.num_qubits = num_qubits
        self.bits       = self._secure_bits(num_qubits)
        self.bases      = self._secure_bits(num_qubits)
        self.circuits   = self._encode_all()

    def _secure_bits(self, n: int) -> np.ndarray:
        return np.array([secrets.randbelow(2) for _ in range(n)], dtype=int)
