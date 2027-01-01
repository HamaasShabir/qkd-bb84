# =============================================================================
# main.py — Enhanced QKD BB84 Framework — Main Orchestrator
# =============================================================================

import sys
import time
import argparse
import numpy as np
import requests

from rich.console import Console
from rich.panel   import Panel
from rich.rule    import Rule
from rich         import box
from rich.table   import Table

# ── Project imports ───────────────────────────────────────────────────────────
from config import (
    NUM_QUBITS, SERVER_HOST, SERVER_PORT,
    EVE_ACTIVE, EVE_INTERCEPT_PROB, QBER_UPDATE_INTERVAL
)
from core.alice       import Alice
from core.bob         import Bob
from core.eve         import Eve
from core.channel     import QuantumChannel
from core.sifting     import Sifting
from security.qber    import QBER, SessionAbortException, KeyTooShortException
from security.distinguisher import Distinguisher
from security.session import Session
from classical.key_derivation import KeyDerivation
from classical.encryption     import Encryption
from classical.server         import start_server, stop_server
from visualization.dashboard  import Dashboard
from visualization.explainer  import run_explainer

console = Console()

BASE_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"


# =============================================================================
# Pipeline helpers
# =============================================================================

def _header(title: str):
    console.print()
    console.print(Rule(f"[bold cyan]{title}[/bold cyan]", style="cyan"))
    console.print()
