# =============================================================================
# gui.py — Enhanced QKD BB84 Framework — Tkinter GUI
# Run with: python gui.py
# =============================================================================

import sys, os, threading, queue, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import numpy as np

# ── Matplotlib embedded in Tk ─────────────────────────────────────────────────
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.gridspec as gridspec

# ── Project imports ───────────────────────────────────────────────────────────
from config import (
    NUM_QUBITS, QBER_THRESHOLD, CHANNEL_NOISE_FLOOR,
    EVE_INTERCEPT_PROB, SERVER_HOST, SERVER_PORT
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

import requests

# ── Colour palette ────────────────────────────────────────────────────────────
BG      = "#0d1117"
PANEL   = "#161b22"
BORDER  = "#30363d"
WHITE   = "#e6edf3"
GREEN   = "#39d353"
RED     = "#f85149"
BLUE    = "#58a6ff"
GOLD    = "#ffd700"
ORANGE  = "#ff8c42"
GREY    = "#8b949e"
DARK2   = "#21262d"

BASE_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"
