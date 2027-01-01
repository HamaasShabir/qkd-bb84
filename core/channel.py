# =============================================================================
# core/channel.py — Quantum channel with optional noise and Eve
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import CHANNEL_NOISE_FLOOR


class QuantumChannel:
    def __init__(self, eve=None, noise_enabled: bool = True):
        self.eve           = eve
        self.noise_enabled = noise_enabled
        self.noise_events  = 0

    def _apply_noise(self, qc: QuantumCircuit) -> QuantumCircuit:
        """Randomly apply a bit-flip error to simulate channel decoherence."""
        if not self.noise_enabled:
            return qc
        if secrets.randbelow(10000) / 10000.0 < CHANNEL_NOISE_FLOOR:
            qc_n = qc.copy()
            qc_n.x(0)
            self.noise_events += 1
            return qc_n
        return qc

    def transmit(self, circuits: list, alice_bases: np.ndarray) -> list:
        """
        Transmit qubit stream from Alice to Bob.
        Order: Eve intercept → channel noise → Bob receives.
        """
        self.noise_events = 0
        transmitted = []
        for i, qc in enumerate(circuits):
            current = qc
            if self.eve is not None:
                current = self.eve.intercept(current, i, int(alice_bases[i]))
            current = self._apply_noise(current)
            transmitted.append(current)
        return transmitted

    def reset(self):
        self.noise_events = 0
        if self.eve:
            self.eve.reset()
