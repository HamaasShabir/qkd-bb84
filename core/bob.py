# =============================================================================
# core/bob.py — Bob: qubit measurement and sifted key extraction
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from config import NUM_QUBITS, DIAGONAL, SIMULATION_SHOTS


class Bob:
    def __init__(self, num_qubits: int = NUM_QUBITS):
        self.num_qubits   = num_qubits
        self.bases        = self._secure_random_bases()
        self.measurements = None
        self.simulator    = AerSimulator()

    def _secure_random_bases(self) -> np.ndarray:
        return np.array([secrets.randbelow(2) for _ in range(self.num_qubits)], dtype=int)
