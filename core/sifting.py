# =============================================================================
# core/sifting.py — Basis comparison and key sifting
# =============================================================================

import numpy as np


class Sifting:

    @staticmethod
    def sift(alice_bases: np.ndarray, bob_bases: np.ndarray,
             alice_bits: np.ndarray, bob_measurements: np.ndarray) -> dict:
        """
        Keep only positions where Alice and Bob chose the same basis.
        Returns match_indices, both sifted keys, and statistics.
        """
        match_mask    = alice_bases == bob_bases
        match_indices = np.where(match_mask)[0]

        alice_sifted  = alice_bits[match_indices]
        bob_sifted    = bob_measurements[match_indices]

        total = len(alice_bases)
        n     = len(match_indices)

        return {
            "match_indices": match_indices,
            "alice_sifted":  alice_sifted,
            "bob_sifted":    bob_sifted,
            "stats": {
                "total_qubits":   total,
                "matching_bases": n,
                "discarded":      total - n,
                "efficiency_pct": round(n / total * 100, 1) if total else 0.0,
                "sifted_length":  n,
            },
        }
