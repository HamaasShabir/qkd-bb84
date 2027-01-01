# =============================================================================
# visualization/dashboard.py — Main dashboard window
# =============================================================================

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Set interactive backend before importing pyplot
import matplotlib
try:
    matplotlib.use("TkAgg")
except Exception:
    try:
        matplotlib.use("Qt5Agg")
    except Exception:
        try:
            matplotlib.use("wxAgg")
        except Exception:
            pass  # Fall back to whatever is available

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from config import QBER_THRESHOLD, CHANNEL_NOISE_FLOOR

BG    = "#0d1117"
PANEL = "#161b22"
BORDER= "#30363d"
WHITE = "#e6edf3"
GREEN = "#39d353"
RED   = "#f85149"
BLUE  = "#58a6ff"
GOLD  = "#ffd700"
ORANGE= "#ff8c42"
GREY  = "#8b949e"


def _style(ax, title=""):
    ax.set_facecolor(PANEL)
    for sp in ax.spines.values():
        sp.set_color(BORDER)
    ax.tick_params(colors=GREY, labelsize=8)
    if title:
        ax.set_title(title, color=WHITE, fontsize=10, fontweight="bold", pad=8)


class Dashboard:
    def __init__(self):
        plt.style.use("dark_background")
        self.fig = plt.figure(figsize=(18, 10), facecolor=BG)
        try:
            self.fig.canvas.manager.set_window_title("Enhanced QKD BB84 Framework")
        except Exception:
            pass

        gs = gridspec.GridSpec(3, 3, figure=self.fig,
                               hspace=0.45, wspace=0.35,
                               left=0.06, right=0.97,
                               top=0.93, bottom=0.08)

        self.ax_qber     = self.fig.add_subplot(gs[0, :2])
        self.ax_status   = self.fig.add_subplot(gs[0, 2])
        self.ax_pipeline = self.fig.add_subplot(gs[1, :2])
        self.ax_eve      = self.fig.add_subplot(gs[1, 2])
        self.ax_chat     = self.fig.add_subplot(gs[2, :])

        self._init_qber()
        self._init_status()
        self._init_pipeline()
        self._init_eve()
        self._init_chat()

        self.fig.suptitle(
            "Enhanced QKD BB84 Framework — Quantum-Secure Communication",
            color=WHITE, fontsize=13, fontweight="bold", y=0.98)
