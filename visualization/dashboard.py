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
