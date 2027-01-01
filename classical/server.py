# =============================================================================
# classical/server.py — FastAPI classical channel server
# =============================================================================

import hashlib
import threading
import uvicorn
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response

app   = FastAPI(title="QKD Classical Channel", docs_url=None, redoc_url=None)
_store = {
    "message":    None,
    "msg_hash":   None,
    "alice_fp":   None,
    "bob_fp":     None,
    "session_id": None,
}
