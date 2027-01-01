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


class Session:
    def __init__(self):
        self.session_id  = secrets.token_hex(8).upper()
        self.state       = SessionState.INITIATED
        self.start_time  = time.time()
        self.end_time    = None
        self.history     = []
        self.data        = {}
        self._log(SessionState.INITIATED)

    def _log(self, state: SessionState, note: str = ""):
        self.state = state
        self.history.append({
            "state":     state.value,
            "timestamp": round(time.time() - self.start_time, 3),
            "note":      note,
        })

    def set_transmitting(self, num_qubits: int):
        self.data["num_qubits"] = num_qubits
        self._log(SessionState.TRANSMITTING, f"{num_qubits} qubits")

    def set_sifting(self, stats: dict):
        self.data["sifting"] = stats
        self._log(SessionState.SIFTING, f"sifted={stats['sifted_length']}")

    def set_qber_check(self, report: dict):
        self.data["qber"] = report
        self._log(SessionState.QBER_CHECK, f"QBER={report['qber_pct']}%")

    def set_key_confirmed(self, key_length: int, fingerprint: str):
        self.data["key_length"]  = key_length
        self.data["fingerprint"] = fingerprint
        self.end_time = time.time()
        self._log(SessionState.KEY_CONFIRMED,
                  f"key={key_length}b fp={fingerprint}")

    def abort(self, reason: str, qber: float = None):
        self.data["abort_reason"] = reason
        if qber is not None:
            self.data["abort_qber_pct"] = round(qber * 100, 2)
        self.end_time = time.time()
        self._log(SessionState.ABORTED, reason)

    def fail(self, error: str):
        self.data["error"] = error
        self.end_time = time.time()
        self._log(SessionState.FAILED, error)

    def duration(self) -> float:
        return round((self.end_time or time.time()) - self.start_time, 2)

    def succeeded(self) -> bool:
        return self.state == SessionState.KEY_CONFIRMED

    def final_report(self) -> dict:
        r = {
            "session_id": self.session_id,
            "outcome":    self.state.value,
            "duration_s": self.duration(),
            "history":    self.history,
        }
        r.update(self.data)
        return r
