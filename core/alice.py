# =============================================================================
# core/alice.py — Alice: qubit generation and encoding
# =============================================================================

import secrets
import numpy as np
from qiskit import QuantumCircuit
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import NUM_QUBITS, RECTILINEAR, DIAGONAL
