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

    def _init_qber(self):
        ax = self.ax_qber
        self._style(ax, "Live QBER Monitor")
        ax.set_xlabel("Sifted Key Position", color=GREY, fontsize=8)
        ax.set_ylabel("Error Rate",           color=GREY, fontsize=8)
        ax.set_ylim(0, 0.45);  ax.set_xlim(0, 10)
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
        ax.axhline(QBER_THRESHOLD,        color=RED,   ls="--", lw=1.5,
                   label=f"Abort ({QBER_THRESHOLD:.0%})", zorder=3)
        ax.axhline(CHANNEL_NOISE_FLOOR,   color=GREEN, ls=":",  lw=1.0,
                   label=f"Noise floor ({CHANNEL_NOISE_FLOOR:.0%})", zorder=3)
        ax.axhspan(0, CHANNEL_NOISE_FLOOR+0.02, alpha=0.07, color=GREEN)
        ax.axhspan(QBER_THRESHOLD, 0.45,          alpha=0.07, color=RED)
        self.qber_line, = ax.plot([], [], color=BLUE, lw=2,
                                  label="QBER", zorder=4)
        self.eve_dots   = ax.scatter([], [], color=ORANGE, s=15,
                                     zorder=5, alpha=0.8, label="Eve error")
        ax.legend(loc="upper right", fontsize=7,
                  facecolor=PANEL, edgecolor=BORDER, labelcolor=WHITE)

    def _init_status(self):
        ax = self.ax_status
        self._style(ax, "Session Status")
        ax.set_xticks([]); ax.set_yticks([])
        self._st = {}
        fields = ["Session ID","State","Duration","Qubits",
                  "Sifted","QBER","Eve","Outcome"]
        for i, f in enumerate(fields):
            ax.text(0.04, 0.96-i*0.12, f+":", color=GREY, fontsize=7.5,
                    transform=ax.transAxes, va="top")
            self._st[f] = ax.text(0.48, 0.96-i*0.12, "—", color=WHITE,
                                   fontsize=7.5, fontweight="bold",
                                   transform=ax.transAxes, va="top")

    def _init_pipeline(self):
        self._style(self.ax_pipeline, "Key Pipeline")
        self._draw_pipeline(0, 0, 0, 256, 0)

    def _draw_pipeline(self, qubits, sifted, after_qber, aes_bits, msg_bytes):
        ax = self.ax_pipeline
        ax.cla(); self._style(ax, "Key Pipeline")
        ax.set_xlabel("Bits / Bytes", color=GREY, fontsize=8)
        labels = ["Qubits Sent","After Sifting","After QBER Sample",
                  "AES Key (bits)","Message (bytes)"]
        vals   = [qubits, sifted, after_qber, aes_bits, msg_bytes]
        colors = [BLUE, "#44aaff", "#44ccff", GOLD, GREEN]
        bars   = ax.barh(labels, vals, color=colors,
                         edgecolor=BORDER, height=0.5)
        ax.set_xlim(0, max(1100, max(vals)*1.15) if any(vals) else 1100)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax.text(bar.get_width()+8,
                        bar.get_y()+bar.get_height()/2,
                        str(val), va="center", ha="left",
                        color=WHITE, fontsize=8)

    def _init_eve(self):
        ax = self.ax_eve
        self._style(ax, "Eve Statistics")
        ax.set_xticks([]); ax.set_yticks([])
        self._ev = {}
        fields = ["Status","Intercepted","Wrong Basis",
                  "Wrong Basis %","Est. Info Gain"]
        for i, f in enumerate(fields):
            ax.text(0.04, 0.92-i*0.18, f+":", color=GREY, fontsize=7.5,
                    transform=ax.transAxes, va="top")
            self._ev[f] = ax.text(0.55, 0.92-i*0.18, "—", color=WHITE,
                                   fontsize=7.5, fontweight="bold",
                                   transform=ax.transAxes, va="top")

    def _init_chat(self):
        self._style(self.ax_chat, "End-to-End Encrypted Chat")
        self.ax_chat.set_xticks([]); self.ax_chat.set_yticks([])

    # ── Public update methods ─────────────────────────────────────────────────
    def update_qber(self, running_qber, eve_err=None):
        if not len(running_qber):
            return
        x = np.arange(len(running_qber))
        self.qber_line.set_data(x, running_qber)
        self.ax_qber.set_xlim(0, max(10, len(running_qber)))
        cur = running_qber[-1]
        if cur > QBER_THRESHOLD:
            self.qber_line.set_color(RED)
            self.ax_qber.set_title("EAVESDROPPER DETECTED ⚠",
                color=RED, fontsize=9, fontweight="bold", pad=6)
        elif cur > CHANNEL_NOISE_FLOOR+0.02:
            self.qber_line.set_color(ORANGE)
            self.ax_qber.set_title("Live QBER — SUSPICIOUS",
                color=ORANGE, fontsize=9, fontweight="bold", pad=6)
        else:
            self.qber_line.set_color(GREEN)
            self.ax_qber.set_title("Live QBER — SECURE ✓",
                color=GREEN, fontsize=9, fontweight="bold", pad=6)
        if eve_err:
            valid = [p for p in eve_err if p < len(running_qber)]
            if valid:
                ey = [running_qber[p] for p in valid]
                self.eve_dots.set_offsets(np.column_stack([valid, ey]))
        self.canvas.draw_idle()

    def update_status(self, **kw):
        m = {"session_id":"Session ID","state":"State","duration":"Duration",
             "qubits":"Qubits","sifted":"Sifted","qber":"QBER",
             "eve_active":"Eve","outcome":"Outcome"}
        col = {"KEY_CONFIRMED":GREEN,"ABORTED":RED,"TRANSMITTING":BLUE,
               "SIFTING":BLUE,"QBER CHECK":ORANGE,"ACTIVE":RED,"INACTIVE":GREEN}
        for k, v in kw.items():
            f = m.get(k)
            if f and f in self._st:
                self._st[f].set_text(str(v))
                self._st[f].set_color(col.get(str(v), WHITE))
        self.canvas.draw_idle()

    def update_pipeline(self, qubits=0, sifted=0,
                        after_qber=0, aes_bits=256, msg_bytes=0):
        self._draw_pipeline(qubits, sifted, after_qber, aes_bits, msg_bytes)
        self.canvas.draw_idle()

    def update_eve(self, active, stats=None):
        self._ev["Status"].set_text("ACTIVE" if active else "INACTIVE")
        self._ev["Status"].set_color(RED if active else GREEN)
        if stats:
            self._ev["Intercepted"].set_text(str(stats.get("intercepted",0)))
            self._ev["Wrong Basis"].set_text(str(stats.get("wrong_basis_guesses",0)))
            self._ev["Wrong Basis %"].set_text(f"{stats.get('wrong_basis_pct',0):.1f}%")
            self._ev["Est. Info Gain"].set_text(f"{stats.get('estimated_info_gain',0):.1f}%")
        self.canvas.draw_idle()

    def show_chat(self, plaintext, cipher_hex, decrypted, aborted=False):
        ax = self.ax_chat
        ax.cla(); self._style(ax, "End-to-End Encrypted Chat")
        ax.set_xticks([]); ax.set_yticks([])
        if aborted:
            ax.text(0.5, 0.55, "SESSION ABORTED",
                    color=RED, fontsize=14, fontweight="bold",
                    ha="center", va="center", transform=ax.transAxes)
            ax.text(0.5, 0.35, "Eavesdropper detected · No key generated · No message sent",
                    color=ORANGE, fontsize=9,
                    ha="center", va="center", transform=ax.transAxes)
            self.canvas.draw_idle(); return
        ct = (cipher_hex[:88]+"…") if len(cipher_hex) > 88 else cipher_hex
        ax.text(0.01, 0.88, 'Alice sends:', color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.16, 0.88, f'"{plaintext}"', color=GREEN, fontsize=9,
                fontweight="bold", transform=ax.transAxes)
        ax.text(0.01, 0.66, 'AES-256-CBC Ciphertext:', color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.01, 0.54, ct, color=ORANGE, fontsize=7,
                fontfamily="monospace", transform=ax.transAxes)
        ax.annotate("", xy=(0.5, 0.30), xytext=(0.5, 0.40),
                    xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color=BLUE, lw=2))
        ax.text(0.52, 0.34, "Transmitted over classical channel",
                color=GREY, fontsize=7, transform=ax.transAxes)
        ax.text(0.01, 0.18, 'Bob decrypts:', color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.16, 0.18, f'"{decrypted}"', color=GREEN, fontsize=9,
                fontweight="bold", transform=ax.transAxes)
        ax.text(0.01, 0.05,
                "HMAC-SHA256 verified  ·  AES-256-CBC  ·  QKD-derived key  ·  Quantum-secure ✓",
                color=GREEN, fontsize=8, transform=ax.transAxes)
        self.canvas.draw_idle()

    def finalise(self, succeeded):
        color = GREEN if succeeded else RED
        label = ("SESSION SECURE — Key Confirmed ✓"
                 if succeeded else "SESSION ABORTED — Eavesdropper Detected ⚠")
        self.ax_qber.set_title(label, color=color, fontsize=9,
                               fontweight="bold", pad=6)
        self.canvas.draw_idle()

    def reset(self):
        for ax in [self.ax_qber, self.ax_status, self.ax_pipeline,
                   self.ax_eve, self.ax_chat]:
            ax.cla()
        self._init_all()
        self.canvas.draw_idle()


# =============================================================================
# QKD Pipeline runner (executes in a background thread)
# =============================================================================
class PipelineRunner:
    """
    Runs the QKD pipeline in a background thread.
    Pushes (event_type, data) tuples into `out_q` for the GUI to consume.
    """
    def __init__(self, out_q: queue.Queue,
                 num_qubits: int, eve_active: bool,
                 message: str, noise_floor: float,
                 eve_prob: float):
        self.q          = out_q
        self.num_qubits = num_qubits
        self.eve_active = eve_active
        self.message    = message
        self.noise_floor = noise_floor
        self.eve_prob   = eve_prob

    def emit(self, event, data=None):
        self.q.put((event, data))

    def run(self):
        try:
            self._pipeline()
        except Exception as e:
            self.emit("error", traceback.format_exc())
