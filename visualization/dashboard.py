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
