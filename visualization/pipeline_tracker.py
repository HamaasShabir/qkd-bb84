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

    def update(self, qubits: int = 0, sifted: int = 0,
               after_qber: int = 0, aes_bits: int = 256,
               msg_bytes: int = 0):
        self.values = [qubits, sifted, after_qber, aes_bits, msg_bytes]
        ax = self.ax
        ax.cla()
        self._setup()

        bars = ax.barh(STAGES, self.values, color=COLORS,
                       edgecolor="#222222", height=0.5)
        ax.set_xlim(0, max(1100, max(self.values) * 1.1))

        for bar, val in zip(bars, self.values):
            if val > 0:
                ax.text(
                    bar.get_width() + 10,
                    bar.get_y() + bar.get_height() / 2,
                    str(val),
                    va="center", ha="left",
                    color="white", fontsize=8
                )

        # Draw reduction arrows / percentages between bars
        for i in range(len(self.values) - 1):
            a, b = self.values[i], self.values[i+1]
            if a > 0 and b > 0:
                pct = round(b / a * 100, 1)
                ax.annotate(
                    f"→ {pct}%",
                    xy=(0, i + 0.75),
                    xycoords=("axes fraction", "data"),
                    color="#888888", fontsize=7,
                    ha="left"
                )
