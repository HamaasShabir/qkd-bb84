# =============================================================================
# config.py — Single source of truth for all system parameters
# Enhanced QKD BB84 Framework
# =============================================================================

# ── Quantum Layer ─────────────────────────────────────────────────────────────
NUM_QUBITS            = 400    # Qubits Alice transmits per session
SIMULATION_SHOTS      = 1       # AerSimulator shots per qubit

# ── Security Layer ────────────────────────────────────────────────────────────
QBER_THRESHOLD        = 0.11    # 11% — max acceptable error rate before abort
QBER_SAMPLE_FRACTION  = 0.50    # 50% of sifted key used for QBER check
CHANNEL_NOISE_FLOOR   = 0.02    # 2% — natural error rate on a clean channel
SUSPICIOUS_MARGIN     = 0.02    # Margin above noise floor before flagging

# ── Eve Configuration ─────────────────────────────────────────────────────────
EVE_ACTIVE            = False   # Toggle Eve on/off
EVE_INTERCEPT_PROB    = 1.0     # Fraction of qubits Eve intercepts (0.0–1.0)

# ── Classical Layer ───────────────────────────────────────────────────────────
AES_KEY_SIZE_BITS     = 256
MIN_SIFTED_KEY_BITS   = 64
SERVER_HOST           = "127.0.0.1"
SERVER_PORT           = 8000
SESSION_TIMEOUT       = 60      # Seconds before session expires

# ── Visualization ─────────────────────────────────────────────────────────────
QBER_UPDATE_INTERVAL  = 50      # Update QBER graph every N qubits
DASHBOARD_FIGSIZE     = (18, 10)

# ── Basis Constants ───────────────────────────────────────────────────────────
RECTILINEAR = 0   # + basis
DIAGONAL    = 1   # × basis
