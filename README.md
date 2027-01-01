# Enhanced QKD BB84 Framework
**Quantum-Secure Communication with Active Eavesdropper Detection**
RV College of Engineering — Dept. of ISE — 2024-25

---

## What This Is

A complete implementation of the BB84 Quantum Key Distribution protocol with:
- Real eavesdropper simulation and detection via QBER
- AES-256-CBC message encryption using the QKD-derived key
- Live visualization dashboard
- Two demo scenarios: secure channel and compromised channel

---

## Installation

```bash
pip install -r requirements.txt
```

Requires Python 3.10+

---

## How to Run

**Both scenarios (default):**
```bash
python main.py
```

**Scenario A only (no Eve):**
```bash
python main.py --scenario a
```

**Scenario B only (Eve present):**
```bash
python main.py --scenario b
```

**Custom message:**
```bash
python main.py --message "YOUR SECRET MESSAGE HERE"
```

**Without the FastAPI server:**
```bash
python main.py --no-server
```

---

