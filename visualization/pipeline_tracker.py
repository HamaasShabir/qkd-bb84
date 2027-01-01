# =============================================================================
# visualization/pipeline_tracker.py — Key reduction pipeline bar chart
# =============================================================================

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


STAGES = [
    "Qubits\nTransmitted",
    "After\nSifting",
    "After QBER\nSampling",
    "AES Key\n(bits)",
    "Message\n(bytes)",
]

COLORS = ["#4488ff", "#44aaff", "#44ccff", "#ffd700", "#44ff88"]


class PipelineTracker:
    def __init__(self, ax: plt.Axes):
        self.ax     = ax
        self.values = [0, 0, 0, 0, 0]
        self._setup()

    def _setup(self):
        ax = self.ax
        ax.set_facecolor("#0d1117")
        ax.set_title("Key Pipeline", color="white", fontsize=12,
                     fontweight="bold", pad=10)
        ax.tick_params(colors="#aaaaaa", labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#333333")
        ax.set_xlabel("Bits / Bytes", color="#aaaaaa", fontsize=9)
        ax.barh(STAGES, [0]*5, color=COLORS, edgecolor="#222222",
                height=0.5)
        ax.set_xlim(0, 1100)
