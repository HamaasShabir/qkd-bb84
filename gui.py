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
