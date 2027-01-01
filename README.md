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

## Configuration

All parameters are in `config.py`:

| Parameter | Default | Description |
|---|---|---|
| NUM_QUBITS | 1000 | Qubits per session |
| QBER_THRESHOLD | 0.11 | 11% abort threshold |
| QBER_SAMPLE_FRACTION | 0.50 | Fraction of sifted key used for QBER |
| CHANNEL_NOISE_FLOOR | 0.02 | Natural channel noise |
| EVE_INTERCEPT_PROB | 1.0 | Eve intercept fraction (0.0–1.0) |

---

## Project Structure

```
enhanced_qkd/
├── core/           # Quantum layer: Alice, Bob, Eve, Channel, Sifting
├── security/       # QBER, Distinguisher, Session management
├── classical/      # AES-256 encryption, key derivation, FastAPI server
├── visualization/  # Dashboard, QBER graph, pipeline tracker, math explainer
├── main.py         # Orchestrator
└── config.py       # All parameters
```

---

## What the Dashboard Shows

- **QBER Graph** — Live error rate with 11% threshold line. Turns red when Eve is detected.
- **Key Pipeline** — Bit count at each stage: raw → sifted → after QBER → AES key
- **Session Status** — State machine, elapsed time, fingerprint, verdict
- **Qubit Sample** — First 20 qubits: Alice's encoding vs Bob's measurement
- **Eve Panel** — Intercept count, wrong basis guesses, estimated information gain
- **Chat Window** — Plaintext → AES ciphertext → decrypted output

---

## Expected Output

**Scenario A (No Eve):**
- QBER ~2% → below 11% → SECURE
- AES-256 key derived
- Message encrypted and decrypted successfully

**Scenario B (Eve Present):**
- QBER ~25% → above 11% → SESSION ABORTED
- No key generated
- No message sent
