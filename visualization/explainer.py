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


def print_state_table():
    console.print()
    console.print(Panel.fit(
        "[bold cyan]BB84 Qubit State Vector Reference[/bold cyan]\n"
        "[dim]|ψ⟩ = α|0⟩ + β|1⟩   —   P(outcome) = |⟨basis | ψ⟩|²  (Born rule)[/dim]",
        border_style="cyan"
    ))

    table = Table(box=box.ROUNDED, show_header=True,
                  header_style="bold white on dark_blue")
    table.add_column("Bit",             justify="center", style="yellow", width=5)
    table.add_column("Basis",           justify="center",                 width=14)
    table.add_column("State",           justify="center", style="green",  width=6)
    table.add_column("Vector [α, β]",   justify="center",                 width=22)
    table.add_column("Polarization",    justify="left",                   width=22)
    table.add_column("P(0) in + basis", justify="center",                 width=16)
    table.add_column("P(1) in + basis", justify="center",                 width=16)

    for (bit, basis), info in STATES.items():
        vec    = info["vector"]
        p0, p1 = _measurement_probs(vec, 0)
        table.add_row(
            str(bit), info["basis"], info["label"],
            f"[{vec[0].real:.4f}, {vec[1].real:.4f}]",
            info["polarization"], f"{p0:.2f}", f"{p1:.2f}",
        )
    console.print(table)


def print_measurement_example(alice_bits, alice_bases, bob_bases=None, n=5):
    """
    Show worked measurement examples for the first n qubits.
    If bob_bases is None, random bases are generated for illustration.
    """
    console.print()
    console.print(Panel.fit(
        "[bold cyan]Worked Measurement Examples — First 5 Qubits[/bold cyan]\n"
        "[dim]Matching basis → deterministic result. Mismatched basis → random result.[/dim]",
        border_style="cyan"
    ))

    # Generate random bob_bases for illustration if not yet available
    if bob_bases is None:
        bob_bases = np.array([secrets.randbelow(2) for _ in range(len(alice_bits))])

    basis_name = {0: "+  (Rectilinear)", 1: "×  (Diagonal)"}

    table = Table(box=box.SIMPLE_HEAVY, show_header=True,
                  header_style="bold white on dark_blue")
    table.add_column("Qubit",         justify="center", width=6)
    table.add_column("Alice bit",     justify="center", width=10)
    table.add_column("Alice basis",   justify="center", width=16)
    table.add_column("Alice state",   justify="center", width=10)
    table.add_column("Bob basis",     justify="center", width=16)
    table.add_column("Bases match?",  justify="center", width=12)
    table.add_column("P(correct)",    justify="center", width=14)
    table.add_column("Outcome",       justify="center", width=12)

    for i in range(min(n, len(alice_bits))):
        ab    = int(alice_bits[i])
        abas  = int(alice_bases[i])
        bbas  = int(bob_bases[i])
        match = (abas == bbas)

        state_info  = STATES[(ab, abas)]
        p_correct   = "1.00 (certain)" if match else "0.50 (random)"
        outcome_str = "[green]KEPT[/green]" if match else "[red]DISCARDED[/red]"
        match_str   = "[green]YES[/green]"  if match else "[red]NO[/red]"

        table.add_row(
            str(i), str(ab), basis_name[abas], state_info["label"],
            basis_name[bbas], match_str, p_correct, outcome_str,
        )

    console.print(table)
    console.print(
        "[dim]  Born Rule: P(outcome) = |⟨basis_vector | ψ⟩|²\n"
        "  Same basis  → inner product = 1   → P = 1.00 (deterministic)\n"
        "  Diff basis  → inner product = 1/√2 → P = 0.50 (random)[/dim]\n"
    )


def run_explainer(alice_bits=None, alice_bases=None, bob_bases=None):
    """Run the full mathematical explainer."""
    print_state_table()
    if alice_bits is not None and alice_bases is not None:
        # bob_bases may be None — print_measurement_example handles that
        print_measurement_example(alice_bits, alice_bases, bob_bases)
