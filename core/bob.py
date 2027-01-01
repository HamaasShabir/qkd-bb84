# =============================================================================
# core/bob.py — Bob: qubit measurement and sifted key extraction
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from config import NUM_QUBITS, DIAGONAL, SIMULATION_SHOTS
