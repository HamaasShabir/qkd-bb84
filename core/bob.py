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

    def _measure_single(self, qc: QuantumCircuit, basis: int) -> int:
        qc_m = qc.copy()
        if basis == DIAGONAL:
            qc_m.h(0)
        qc_m.measure(0, 0)
        t      = transpile(qc_m, self.simulator)
        result = self.simulator.run(t, shots=SIMULATION_SHOTS).result()
        counts = result.get_counts()
        return int(max(counts, key=counts.get))
