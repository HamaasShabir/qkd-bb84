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

    def _resend(self, bit: int, basis: int) -> QuantumCircuit:
        qc = QuantumCircuit(1, 1)
        if basis == RECTILINEAR:
            if bit == 1:
                qc.x(0)
        else:
            qc.h(0)
            if bit == 1:
                qc.z(0)
        return qc

    def intercept(self, circuit: QuantumCircuit, index: int,
                  alice_basis: int = None) -> QuantumCircuit:
        """Intercept one qubit. Returns original or Eve's replacement."""
        if secrets.randbelow(10000) / 10000.0 > self.intercept_prob:
            return circuit   # Pass through unchanged

        self.num_intercepted += 1
        self.intercepted_indices.append(index)

        eve_basis    = self._random_basis()
        measured_bit = self._measure(circuit, eve_basis)

        self.eve_bases.append(eve_basis)
        self.eve_bits.append(measured_bit)

        if alice_basis is not None and eve_basis != alice_basis:
            self.num_wrong_basis += 1

        return self._resend(measured_bit, eve_basis)

    def process_channel(self, circuits: list,
                        alice_bases: np.ndarray) -> list:
        return [self.intercept(qc, i, int(alice_bases[i]))
                for i, qc in enumerate(circuits)]

    def statistics(self) -> dict:
        n     = max(self.num_intercepted, 1)
        wrong = self.num_wrong_basis
        return {
            "intercepted":          self.num_intercepted,
            "wrong_basis_guesses":  wrong,
            "wrong_basis_pct":      round(wrong / n * 100, 1),
            "estimated_info_gain":  round((n - wrong) / n * 100, 1),
        }

    def reset(self):
        self.num_intercepted     = 0
        self.num_wrong_basis     = 0
        self.intercepted_indices = []
        self.eve_bits            = []
        self.eve_bases           = []
