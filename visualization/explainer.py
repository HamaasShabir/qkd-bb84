# =============================================================================
# visualization/explainer.py — Qubit state vector mathematical explainer
# =============================================================================

import secrets
import numpy as np
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console()

SQRT2 = 1 / np.sqrt(2)

STATES = {
    (0, 0): {"label": "|0⟩", "vector": np.array([1+0j, 0+0j]),
              "polarization": "Horizontal →",    "basis": "Rectilinear (+)"},
    (1, 0): {"label": "|1⟩", "vector": np.array([0+0j, 1+0j]),
              "polarization": "Vertical ↑",      "basis": "Rectilinear (+)"},
    (0, 1): {"label": "|+⟩", "vector": np.array([SQRT2+0j, SQRT2+0j]),
              "polarization": "Diagonal 45° ↗",  "basis": "Diagonal (×)"},
    (1, 1): {"label": "|−⟩", "vector": np.array([SQRT2+0j, -SQRT2+0j]),
              "polarization": "Anti-diag 135° ↖","basis": "Diagonal (×)"},
}

RECTILINEAR_BASIS = [np.array([1, 0]), np.array([0, 1])]
DIAGONAL_BASIS    = [np.array([SQRT2, SQRT2]), np.array([SQRT2, -SQRT2])]


def _measurement_probs(state_vec: np.ndarray, basis: int) -> tuple:
    """P(outcome) = |⟨basis_vector | state⟩|²  — Born rule"""
    basis_vecs = RECTILINEAR_BASIS if basis == 0 else DIAGONAL_BASIS
    probs = [abs(np.dot(bv.conj(), state_vec))**2 for bv in basis_vecs]
    return tuple(round(p, 4) for p in probs)
