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
