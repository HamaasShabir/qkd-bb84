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


# =============================================================================
# Embedded Matplotlib dashboard (lives inside the Tk window)
# =============================================================================
class EmbeddedDashboard:
    def __init__(self, parent_frame):
        self.fig = Figure(figsize=(14, 7), facecolor=BG, dpi=96)
        gs = gridspec.GridSpec(3, 3, figure=self.fig,
                               hspace=0.55, wspace=0.38,
                               left=0.06, right=0.97,
                               top=0.93, bottom=0.07)
        self.ax_qber     = self.fig.add_subplot(gs[0, :2])
        self.ax_status   = self.fig.add_subplot(gs[0, 2])
        self.ax_pipeline = self.fig.add_subplot(gs[1, :2])
        self.ax_eve      = self.fig.add_subplot(gs[1, 2])
        self.ax_chat     = self.fig.add_subplot(gs[2, :])

        self.canvas = FigureCanvasTkAgg(self.fig, master=parent_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self._init_all()

    # ── Styling helpers ───────────────────────────────────────────────────────
    def _style(self, ax, title=""):
        ax.set_facecolor(PANEL)
        for sp in ax.spines.values():
            sp.set_color(BORDER)
        ax.tick_params(colors=GREY, labelsize=8)
        if title:
            ax.set_title(title, color=WHITE, fontsize=9,
                         fontweight="bold", pad=6)

    # ── Initialise all panels ─────────────────────────────────────────────────
    def _init_all(self):
        self._init_qber()
        self._init_status()
        self._init_pipeline()
        self._init_eve()
        self._init_chat()
        self.fig.suptitle(
            "Enhanced QKD BB84 — Live Security Monitor",
            color=WHITE, fontsize=11, fontweight="bold", y=0.99)
