# =============================================================================
# visualization/qber_graph.py — Real-time QBER graph
# =============================================================================

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from config import QBER_THRESHOLD, CHANNEL_NOISE_FLOOR


class QBERGraph:
    def __init__(self, ax: plt.Axes, eve_active: bool = False):
        self.ax          = ax
        self.eve_active  = eve_active
        self.qber_values = []
        self.qubit_nums  = []
        self.eve_events  = []   # Indices where Eve introduced errors
        self._setup()
