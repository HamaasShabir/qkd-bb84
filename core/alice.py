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

    def _encode_single(self, bit: int, basis: int) -> QuantumCircuit:
        """
        Encoding table:
          bit=0, basis=RECTILINEAR → |0⟩  (no gates)
          bit=1, basis=RECTILINEAR → |1⟩  (X gate)
          bit=0, basis=DIAGONAL    → |+⟩  (H gate)
          bit=1, basis=DIAGONAL    → |−⟩  (H then Z gate)
        """
        qc = QuantumCircuit(1, 1)
        if basis == RECTILINEAR:
            if bit == 1:
                qc.x(0)
        else:
            qc.h(0)
            if bit == 1:
                qc.z(0)
        return qc

    def _encode_all(self) -> list:
        return [self._encode_single(int(b), int(ba))
                for b, ba in zip(self.bits, self.bases)]

    def get_circuits(self) -> list:
        return self.circuits

    def announce_bases(self) -> np.ndarray:
        """Public — bases only, never bits."""
        return self.bases.copy()

    def get_sifted_key(self, match_indices: np.ndarray) -> np.ndarray:
        return self.bits[match_indices]
