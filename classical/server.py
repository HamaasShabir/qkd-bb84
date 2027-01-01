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


@app.post("/upload/")
async def upload(file: UploadFile = File(...)):
    data              = await file.read()
    _store["message"] = data
    _store["msg_hash"]= hashlib.sha256(data).hexdigest().upper()
    return {"status": "ok", "bytes": len(data), "sha256": _store["msg_hash"]}


@app.get("/download/")
async def download():
    if _store["message"] is None:
        raise HTTPException(404, "No message stored.")
    return Response(content=_store["message"],
                    media_type="application/octet-stream")


@app.post("/session/start")
async def session_start(session_id: str, fingerprint: str):
    _store["session_id"] = session_id
    _store["alice_fp"]   = fingerprint
    _store["bob_fp"]     = None
    return {"status": "started", "session_id": session_id}


@app.post("/session/confirm")
async def session_confirm(fingerprint: str):
    _store["bob_fp"] = fingerprint
    match = _store["alice_fp"] == _store["bob_fp"]
    return {
        "keys_match": match,
        "alice_fp":   _store["alice_fp"],
        "bob_fp":     _store["bob_fp"],
    }


@app.delete("/session/clear")
async def session_clear():
    for k in _store:
        _store[k] = None
    return {"status": "cleared"}


# ── Server lifecycle ──────────────────────────────────────────────────────────

_srv = None


def start_server(host: str = "127.0.0.1", port: int = 8000):
    global _srv
    cfg  = uvicorn.Config(app, host=host, port=port,
                          log_level="error", access_log=False)
    _srv = uvicorn.Server(cfg)
    t    = threading.Thread(target=_srv.run, daemon=True)
    t.start()
    import time; time.sleep(0.8)   # Give server time to bind


def stop_server():
    global _srv
    if _srv:
        _srv.should_exit = True
