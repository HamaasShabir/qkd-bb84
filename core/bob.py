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

    def measure_all(self, circuits: list, progress_callback=None) -> np.ndarray:
        """
        Measure every received qubit.
        progress_callback(i, partial_results, total) called every 50 qubits.
        partial_results is a numpy array of measurements so far.
        """
        results = []
        total   = len(circuits)
        for i, (qc, basis) in enumerate(zip(circuits, self.bases)):
            results.append(self._measure_single(qc, int(basis)))
            if progress_callback and i % 50 == 0 and i > 0:
                progress_callback(i, np.array(results, dtype=int), total)
        self.measurements = np.array(results, dtype=int)
        return self.measurements

    def announce_bases(self) -> np.ndarray:
        return self.bases.copy()

    def get_sifted_key(self, match_indices: np.ndarray) -> np.ndarray:
        if self.measurements is None:
            raise RuntimeError("Bob has not measured yet.")
        return self.measurements[match_indices]

    def summary(self) -> dict:
        return {
            "num_qubits": self.num_qubits,
            "measured":   len(self.measurements) if self.measurements is not None else 0,
        }
