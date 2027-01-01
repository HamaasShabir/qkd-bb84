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

    def _setup(self):
        ax = self.ax
        ax.set_facecolor("#0d1117")
        ax.set_title("Live QBER Monitor", color="white", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Sifted Key Position", color="#aaaaaa", fontsize=9)
        ax.set_ylabel("Quantum Bit Error Rate", color="#aaaaaa", fontsize=9)
        ax.tick_params(colors="#aaaaaa")
        for spine in ax.spines.values():
            spine.set_color("#333333")
        ax.set_ylim(0, 0.40)
        ax.set_xlim(0, 1)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))

        # Threshold line
        self.threshold_line = ax.axhline(
            y=QBER_THRESHOLD, color="#ff4444", linewidth=1.5,
            linestyle="--", label=f"Abort Threshold ({QBER_THRESHOLD:.0%})", zorder=3
        )
        # Noise floor line
        self.noise_line = ax.axhline(
            y=CHANNEL_NOISE_FLOOR, color="#44ff88", linewidth=1.0,
            linestyle=":", label=f"Noise Floor ({CHANNEL_NOISE_FLOOR:.0%})", zorder=3
        )
        # QBER line (starts empty)
        self.qber_line, = ax.plot([], [], color="#44aaff", linewidth=2.0,
                                  label="Observed QBER", zorder=4)
        # Eve events (scatter)
        self.eve_scatter = ax.scatter([], [], color="#ff8800", s=20,
                                      zorder=5, label="Eve Error", alpha=0.7)
        # Shaded safe zone
        ax.axhspan(0, CHANNEL_NOISE_FLOOR + 0.02, alpha=0.08, color="#44ff88")
        ax.axhspan(QBER_THRESHOLD, 0.40, alpha=0.08, color="#ff4444")

        ax.legend(loc="upper left", fontsize=8,
                  facecolor="#1a1a2e", edgecolor="#333333", labelcolor="white")

    def update(self, running_qber: np.ndarray, eve_error_indices: list = None):
        """Update the graph with new running QBER values."""
        if len(running_qber) == 0:
            return

        x = np.arange(len(running_qber))
        self.qber_line.set_data(x, running_qber)
        self.ax.set_xlim(0, max(1, len(running_qber)))

        # Colour the QBER line based on current value
        current_qber = running_qber[-1]
        if current_qber > QBER_THRESHOLD:
            self.qber_line.set_color("#ff4444")
            self.ax.set_title("EAVESDROPPER DETECTED", color="#ff4444",
                              fontsize=12, fontweight="bold", pad=10)
        elif current_qber > CHANNEL_NOISE_FLOOR + 0.02:
            self.qber_line.set_color("#ffaa00")
            self.ax.set_title("Live QBER Monitor — SUSPICIOUS", color="#ffaa00",
                              fontsize=12, fontweight="bold", pad=10)
        else:
            self.qber_line.set_color("#44aaff")
            self.ax.set_title("Live QBER Monitor — SECURE", color="#44ff88",
                              fontsize=12, fontweight="bold", pad=10)

        # Plot Eve error events
        if eve_error_indices:
            ex = [i for i in eve_error_indices if i < len(running_qber)]
            ey = [running_qber[i] for i in ex]
            self.eve_scatter.set_offsets(
                np.column_stack([ex, ey]) if ex else np.empty((0, 2))
            )

    def finalise(self, aborted: bool):
        color  = "#ff4444" if aborted else "#44ff88"
        label  = "SESSION ABORTED — Eve Detected" if aborted else "SESSION SECURE — Key Confirmed"
        self.ax.set_title(label, color=color, fontsize=11, fontweight="bold", pad=10)
