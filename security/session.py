# =============================================================================
# security/session.py — Session lifecycle state machine
# =============================================================================

import secrets
import time
from enum import Enum


class SessionState(Enum):
    INITIATED     = "INITIATED"
    TRANSMITTING  = "TRANSMITTING"
    SIFTING       = "SIFTING"
    QBER_CHECK    = "QBER_CHECK"
    KEY_CONFIRMED = "KEY_CONFIRMED"
    ABORTED       = "ABORTED"
    FAILED        = "FAILED"
