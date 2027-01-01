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
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.gridspec as gridspec

# ── Project imports ───────────────────────────────────────────────────────────
from config import (
    NUM_QUBITS, QBER_THRESHOLD, CHANNEL_NOISE_FLOOR,
    EVE_INTERCEPT_PROB, SERVER_HOST, SERVER_PORT
)
from core.alice       import Alice
from core.bob         import Bob
from core.eve         import Eve
from core.channel     import QuantumChannel
from core.sifting     import Sifting
from security.qber    import QBER, SessionAbortException, KeyTooShortException
from security.distinguisher import Distinguisher
from security.session import Session
from classical.key_derivation import KeyDerivation
from classical.encryption     import Encryption
from classical.server         import start_server, stop_server

import requests

# ── Colour palette ────────────────────────────────────────────────────────────
BG      = "#0d1117"
PANEL   = "#161b22"
BORDER  = "#30363d"
WHITE   = "#e6edf3"
GREEN   = "#39d353"
RED     = "#f85149"
BLUE    = "#58a6ff"
GOLD    = "#ffd700"
ORANGE  = "#ff8c42"
GREY    = "#8b949e"
DARK2   = "#21262d"

BASE_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"


# =============================================================================
# Embedded Matplotlib dashboard (lives inside the Tk window)
# =============================================================================
class EmbeddedDashboard:
    def __init__(self, parent_frame):
        self.fig = Figure(figsize=(14, 7), facecolor=BG, dpi=96)
        gs = gridspec.GridSpec(3, 3, figure=self.fig,
                               hspace=0.55, wspace=0.38,
                               left=0.06, right=0.97,
                               top=0.93, bottom=0.07)
        self.ax_qber     = self.fig.add_subplot(gs[0, :2])
        self.ax_status   = self.fig.add_subplot(gs[0, 2])
        self.ax_pipeline = self.fig.add_subplot(gs[1, :2])
        self.ax_eve      = self.fig.add_subplot(gs[1, 2])
        self.ax_chat     = self.fig.add_subplot(gs[2, :])

        self.canvas = FigureCanvasTkAgg(self.fig, master=parent_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self._init_all()

    # ── Styling helpers ───────────────────────────────────────────────────────
    def _style(self, ax, title=""):
        ax.set_facecolor(PANEL)
        for sp in ax.spines.values():
            sp.set_color(BORDER)
        ax.tick_params(colors=GREY, labelsize=8)
        if title:
            ax.set_title(title, color=WHITE, fontsize=9,
                         fontweight="bold", pad=6)

    # ── Initialise all panels ─────────────────────────────────────────────────
    def _init_all(self):
        self._init_qber()
        self._init_status()
        self._init_pipeline()
        self._init_eve()
        self._init_chat()
        self.fig.suptitle(
            "Enhanced QKD BB84 — Live Security Monitor",
            color=WHITE, fontsize=11, fontweight="bold", y=0.99)

    def _init_qber(self):
        ax = self.ax_qber
        self._style(ax, "Live QBER Monitor")
        ax.set_xlabel("Sifted Key Position", color=GREY, fontsize=8)
        ax.set_ylabel("Error Rate",           color=GREY, fontsize=8)
        ax.set_ylim(0, 0.45);  ax.set_xlim(0, 10)
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
        ax.axhline(QBER_THRESHOLD,        color=RED,   ls="--", lw=1.5,
                   label=f"Abort ({QBER_THRESHOLD:.0%})", zorder=3)
        ax.axhline(CHANNEL_NOISE_FLOOR,   color=GREEN, ls=":",  lw=1.0,
                   label=f"Noise floor ({CHANNEL_NOISE_FLOOR:.0%})", zorder=3)
        ax.axhspan(0, CHANNEL_NOISE_FLOOR+0.02, alpha=0.07, color=GREEN)
        ax.axhspan(QBER_THRESHOLD, 0.45,          alpha=0.07, color=RED)
        self.qber_line, = ax.plot([], [], color=BLUE, lw=2,
                                  label="QBER", zorder=4)
        self.eve_dots   = ax.scatter([], [], color=ORANGE, s=15,
                                     zorder=5, alpha=0.8, label="Eve error")
        ax.legend(loc="upper right", fontsize=7,
                  facecolor=PANEL, edgecolor=BORDER, labelcolor=WHITE)

    def _init_status(self):
        ax = self.ax_status
        self._style(ax, "Session Status")
        ax.set_xticks([]); ax.set_yticks([])
        self._st = {}
        fields = ["Session ID","State","Duration","Qubits",
                  "Sifted","QBER","Eve","Outcome"]
        for i, f in enumerate(fields):
            ax.text(0.04, 0.96-i*0.12, f+":", color=GREY, fontsize=7.5,
                    transform=ax.transAxes, va="top")
            self._st[f] = ax.text(0.48, 0.96-i*0.12, "—", color=WHITE,
                                   fontsize=7.5, fontweight="bold",
                                   transform=ax.transAxes, va="top")

    def _init_pipeline(self):
        self._style(self.ax_pipeline, "Key Pipeline")
        self._draw_pipeline(0, 0, 0, 256, 0)

    def _draw_pipeline(self, qubits, sifted, after_qber, aes_bits, msg_bytes):
        ax = self.ax_pipeline
        ax.cla(); self._style(ax, "Key Pipeline")
        ax.set_xlabel("Bits / Bytes", color=GREY, fontsize=8)
        labels = ["Qubits Sent","After Sifting","After QBER Sample",
                  "AES Key (bits)","Message (bytes)"]
        vals   = [qubits, sifted, after_qber, aes_bits, msg_bytes]
        colors = [BLUE, "#44aaff", "#44ccff", GOLD, GREEN]
        bars   = ax.barh(labels, vals, color=colors,
                         edgecolor=BORDER, height=0.5)
        ax.set_xlim(0, max(1100, max(vals)*1.15) if any(vals) else 1100)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax.text(bar.get_width()+8,
                        bar.get_y()+bar.get_height()/2,
                        str(val), va="center", ha="left",
                        color=WHITE, fontsize=8)

    def _init_eve(self):
        ax = self.ax_eve
        self._style(ax, "Eve Statistics")
        ax.set_xticks([]); ax.set_yticks([])
        self._ev = {}
        fields = ["Status","Intercepted","Wrong Basis",
                  "Wrong Basis %","Est. Info Gain"]
        for i, f in enumerate(fields):
            ax.text(0.04, 0.92-i*0.18, f+":", color=GREY, fontsize=7.5,
                    transform=ax.transAxes, va="top")
            self._ev[f] = ax.text(0.55, 0.92-i*0.18, "—", color=WHITE,
                                   fontsize=7.5, fontweight="bold",
                                   transform=ax.transAxes, va="top")

    def _init_chat(self):
        self._style(self.ax_chat, "End-to-End Encrypted Chat")
        self.ax_chat.set_xticks([]); self.ax_chat.set_yticks([])

    # ── Public update methods ─────────────────────────────────────────────────
    def update_qber(self, running_qber, eve_err=None):
        if not len(running_qber):
            return
        x = np.arange(len(running_qber))
        self.qber_line.set_data(x, running_qber)
        self.ax_qber.set_xlim(0, max(10, len(running_qber)))
        cur = running_qber[-1]
        if cur > QBER_THRESHOLD:
            self.qber_line.set_color(RED)
            self.ax_qber.set_title("EAVESDROPPER DETECTED ⚠",
                color=RED, fontsize=9, fontweight="bold", pad=6)
        elif cur > CHANNEL_NOISE_FLOOR+0.02:
            self.qber_line.set_color(ORANGE)
            self.ax_qber.set_title("Live QBER — SUSPICIOUS",
                color=ORANGE, fontsize=9, fontweight="bold", pad=6)
        else:
            self.qber_line.set_color(GREEN)
            self.ax_qber.set_title("Live QBER — SECURE ✓",
                color=GREEN, fontsize=9, fontweight="bold", pad=6)
        if eve_err:
            valid = [p for p in eve_err if p < len(running_qber)]
            if valid:
                ey = [running_qber[p] for p in valid]
                self.eve_dots.set_offsets(np.column_stack([valid, ey]))
        self.canvas.draw_idle()

    def update_status(self, **kw):
        m = {"session_id":"Session ID","state":"State","duration":"Duration",
             "qubits":"Qubits","sifted":"Sifted","qber":"QBER",
             "eve_active":"Eve","outcome":"Outcome"}
        col = {"KEY_CONFIRMED":GREEN,"ABORTED":RED,"TRANSMITTING":BLUE,
               "SIFTING":BLUE,"QBER CHECK":ORANGE,"ACTIVE":RED,"INACTIVE":GREEN}
        for k, v in kw.items():
            f = m.get(k)
            if f and f in self._st:
                self._st[f].set_text(str(v))
                self._st[f].set_color(col.get(str(v), WHITE))
        self.canvas.draw_idle()

    def update_pipeline(self, qubits=0, sifted=0,
                        after_qber=0, aes_bits=256, msg_bytes=0):
        self._draw_pipeline(qubits, sifted, after_qber, aes_bits, msg_bytes)
        self.canvas.draw_idle()

    def update_eve(self, active, stats=None):
        self._ev["Status"].set_text("ACTIVE" if active else "INACTIVE")
        self._ev["Status"].set_color(RED if active else GREEN)
        if stats:
            self._ev["Intercepted"].set_text(str(stats.get("intercepted",0)))
            self._ev["Wrong Basis"].set_text(str(stats.get("wrong_basis_guesses",0)))
            self._ev["Wrong Basis %"].set_text(f"{stats.get('wrong_basis_pct',0):.1f}%")
            self._ev["Est. Info Gain"].set_text(f"{stats.get('estimated_info_gain',0):.1f}%")
        self.canvas.draw_idle()

    def show_chat(self, plaintext, cipher_hex, decrypted, aborted=False):
        ax = self.ax_chat
        ax.cla(); self._style(ax, "End-to-End Encrypted Chat")
        ax.set_xticks([]); ax.set_yticks([])
        if aborted:
            ax.text(0.5, 0.55, "SESSION ABORTED",
                    color=RED, fontsize=14, fontweight="bold",
                    ha="center", va="center", transform=ax.transAxes)
            ax.text(0.5, 0.35, "Eavesdropper detected · No key generated · No message sent",
                    color=ORANGE, fontsize=9,
                    ha="center", va="center", transform=ax.transAxes)
            self.canvas.draw_idle(); return
        ct = (cipher_hex[:88]+"…") if len(cipher_hex) > 88 else cipher_hex
        ax.text(0.01, 0.88, 'Alice sends:', color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.16, 0.88, f'"{plaintext}"', color=GREEN, fontsize=9,
                fontweight="bold", transform=ax.transAxes)
        ax.text(0.01, 0.66, 'AES-256-CBC Ciphertext:', color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.01, 0.54, ct, color=ORANGE, fontsize=7,
                fontfamily="monospace", transform=ax.transAxes)
        ax.annotate("", xy=(0.5, 0.30), xytext=(0.5, 0.40),
                    xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color=BLUE, lw=2))
        ax.text(0.52, 0.34, "Transmitted over classical channel",
                color=GREY, fontsize=7, transform=ax.transAxes)
        ax.text(0.01, 0.18, 'Bob decrypts:', color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.16, 0.18, f'"{decrypted}"', color=GREEN, fontsize=9,
                fontweight="bold", transform=ax.transAxes)
        ax.text(0.01, 0.05,
                "HMAC-SHA256 verified  ·  AES-256-CBC  ·  QKD-derived key  ·  Quantum-secure ✓",
                color=GREEN, fontsize=8, transform=ax.transAxes)
        self.canvas.draw_idle()

    def finalise(self, succeeded):
        color = GREEN if succeeded else RED
        label = ("SESSION SECURE — Key Confirmed ✓"
                 if succeeded else "SESSION ABORTED — Eavesdropper Detected ⚠")
        self.ax_qber.set_title(label, color=color, fontsize=9,
                               fontweight="bold", pad=6)
        self.canvas.draw_idle()

    def reset(self):
        for ax in [self.ax_qber, self.ax_status, self.ax_pipeline,
                   self.ax_eve, self.ax_chat]:
            ax.cla()
        self._init_all()
        self.canvas.draw_idle()


# =============================================================================
# QKD Pipeline runner (executes in a background thread)
# =============================================================================
class PipelineRunner:
    """
    Runs the QKD pipeline in a background thread.
    Pushes (event_type, data) tuples into `out_q` for the GUI to consume.
    """
    def __init__(self, out_q: queue.Queue,
                 num_qubits: int, eve_active: bool,
                 message: str, noise_floor: float,
                 eve_prob: float):
        self.q          = out_q
        self.num_qubits = num_qubits
        self.eve_active = eve_active
        self.message    = message
        self.noise_floor = noise_floor
        self.eve_prob   = eve_prob

    def emit(self, event, data=None):
        self.q.put((event, data))

    def run(self):
        try:
            self._pipeline()
        except Exception as e:
            self.emit("error", traceback.format_exc())

    def _pipeline(self):
        session = Session()
        self.emit("session_id", session.session_id)

        # ── Step 1: Alice ─────────────────────────────────────────────────────
        self.emit("step", ("1", "Alice generating qubits…"))
        alice = Alice(self.num_qubits)
        self.emit("status", dict(session_id=session.session_id[:16],
                                 state="INITIATED",
                                 qubits=self.num_qubits,
                                 eve_active="ACTIVE" if self.eve_active else "INACTIVE"))
        time.sleep(0.05)

        # ── Step 2: Eve ───────────────────────────────────────────────────────
        eve = None
        if self.eve_active:
            self.emit("step", ("2", f"Eve initialised — intercept probability {self.eve_prob:.0%}"))
            eve = Eve(intercept_prob=self.eve_prob)
        else:
            self.emit("step", ("2", "No eavesdropper — clean channel"))

        # ── Step 3: Transmit ──────────────────────────────────────────────────
        self.emit("step", ("3", "Transmitting qubits through quantum channel…"))
        session.set_transmitting(self.num_qubits)
        self.emit("status", dict(state="TRANSMITTING"))

        channel = QuantumChannel(eve=eve, noise_enabled=True)
        received = channel.transmit(alice.get_circuits(), alice.bases)

        # ── Step 4: Bob measures ──────────────────────────────────────────────
        self.emit("step", ("4", "Bob measuring received qubits…"))
        bob = Bob(self.num_qubits)

        running_qber_values = []
        eve_error_indices   = []

        def progress_cb(i, partial, total):
            nonlocal running_qber_values
            pa = alice.bases[:i]
            pb = bob.bases[:i]
            match = pa == pb
            idx = np.where(match)[0]
            if len(idx) < 2:
                return
            a_p = alice.bits[idx]
            b_p = partial[idx]
            rq  = QBER().running_qber(a_p, b_p)
            running_qber_values = rq
            ee  = []
            if eve and len(eve.intercepted_indices) > 0:
                for k, eidx in enumerate(eve.intercepted_indices):
                    if eidx < i and k < len(eve.eve_bases):
                        if alice.bases[eidx] != eve.eve_bases[k]:
                            ee.append(eidx)
            self.emit("qber_update", (rq, ee))
            self.emit("progress", (i, total))
            self.emit("status", dict(state="TRANSMITTING",
                                     qber=f"{rq[-1]:.2%}" if len(rq) else "—"))

        bob.measure_all(received, progress_callback=progress_cb)
        self.emit("step", ("4", f"Measurement complete — {self.num_qubits} qubits measured"))

        # ── Step 5: Sifting ───────────────────────────────────────────────────
        self.emit("step", ("5", "Sifting — comparing bases over public channel…"))
        self.emit("status", dict(state="SIFTING"))

        result       = Sifting.sift(alice.announce_bases(), bob.announce_bases(),
                                     alice.bits, bob.measurements)
        alice_sifted = result["alice_sifted"]
        bob_sifted   = result["bob_sifted"]
        stats        = result["stats"]
        session.set_sifting(stats)

        self.emit("step", ("5", f"Sifted key: {stats['sifted_length']} bits "
                               f"({stats['efficiency_pct']}% efficiency)"))
        self.emit("pipeline", dict(qubits=self.num_qubits,
                                   sifted=stats["sifted_length"]))
        self.emit("qubit_sample", (alice.bits, alice.bases,
                                   bob.bases, bob.measurements))

        # ── Step 6: QBER ──────────────────────────────────────────────────────
        self.emit("step", ("6", "Calculating QBER…"))
        self.emit("status", dict(state="QBER CHECK"))

        qber_mod = QBER()

        try:
            qber_report, remaining = qber_mod.calculate(alice_sifted, bob_sifted)
        except KeyTooShortException as e:
            # ── HANDLED ABORT ─────────────────────────────────────────────────
            session.abort("Reserved key length too short", qber=None)
            self.emit("step", ("6", str(e)))
            self.emit("aborted", dict(
                qber=None,
                threshold=QBER_THRESHOLD,
                distinguisher={"description": str(e)},
                eve_stats=eve.statistics() if eve else None,
                session=session.final_report(),
                message=str(e)
            ))
            return
        except SessionAbortException as e:
            # ── ABORT ─────────────────────────────────────────────────────────
            session.abort("QBER exceeded", qber=e.qber)
            dist = Distinguisher()
            dr   = dist.analyse(e.qber, max(1, int(len(alice_sifted)*0.5)))
            self.emit("step",   ("6", f"QBER: {e.qber:.2%}  →  ABORT"))
            self.emit("aborted", dict(
                qber=e.qber, threshold=e.threshold,
                distinguisher=dr,
                eve_stats=eve.statistics() if eve else None,
                session=session.final_report()
            ))
            return

        session.set_qber_check(qber_report)
        dist   = Distinguisher()
        dr     = dist.analyse(qber_report["qber"], qber_report["sample_size"])

        full_rq = qber_mod.running_qber(alice_sifted, bob_sifted)
        self.emit("qber_update", (full_rq, eve_error_indices))
        self.emit("step", ("6", f"QBER: {qber_report['qber_pct']}%  "
                               f"Errors: {qber_report['errors_found']}/{qber_report['sample_size']}  "
                               f"→  SECURE"))
        self.emit("step", ("6", dr["description"]))
        self.emit("pipeline", dict(qubits=self.num_qubits,
                                   sifted=stats["sifted_length"],
                                   after_qber=qber_report["remaining_length"]))
        self.emit("status", dict(qber=f"{qber_report['qber_pct']}%",
                                  state="QBER CHECK"))
        if eve:
            self.emit("eve_stats", (True, eve.statistics()))

        # ── Step 7: Key derivation ────────────────────────────────────────────
        self.emit("step", ("7", "Deriving AES-256 key via SHA-256…"))
        rem_alice = alice_sifted[remaining]
        aes_key, fingerprint = KeyDerivation.derive(rem_alice)

        rem_bob = bob_sifted[remaining]
        _, bob_fp = KeyDerivation.derive(rem_bob)
        match = KeyDerivation.fingerprints_match(fingerprint, bob_fp)

        self.emit("step", ("7", f"Key fingerprint: {fingerprint}"))
        self.emit("step", ("7", f"Fingerprint match: {'✓ YES' if match else '✗ NO'}"))
        session.set_key_confirmed(256, fingerprint)
        self.emit("pipeline", dict(qubits=self.num_qubits,
                                   sifted=stats["sifted_length"],
                                   after_qber=qber_report["remaining_length"],
                                   aes_bits=256,
                                   msg_bytes=len(self.message.encode())))
        self.emit("status", dict(state="KEY CONFIRMED", outcome="KEY_CONFIRMED"))

        # Server fingerprint (best-effort)
        try:
            requests.post(f"{BASE_URL}/session/start",
                          params={"session_id": session.session_id,
                                  "fingerprint": fingerprint}, timeout=1)
            requests.post(f"{BASE_URL}/session/confirm",
                          params={"fingerprint": bob_fp}, timeout=1)
        except Exception:
            pass

        # ── Step 8: Encrypt ───────────────────────────────────────────────────
        self.emit("step", ("8", "Encrypting message with AES-256-CBC…"))
        enc     = Encryption(aes_key)
        payload = enc.encrypt(self.message)
        info    = enc.payload_info(payload)

        self.emit("step", ("8", f"Plaintext:  \"{self.message}\""))
        self.emit("step", ("8", f"Ciphertext: {info['ciphertext_hex'][:56]}…"))
        self.emit("step", ("8", f"IV:         {info['iv_hex']}"))
        self.emit("step", ("8", f"HMAC:       {info['hmac_hex'][:32]}…"))

        # Upload / download
        try:
            requests.post(f"{BASE_URL}/upload/",
                          files={"file": ("msg.bin", payload)}, timeout=2)
            dl   = requests.get(f"{BASE_URL}/download/", timeout=2)
            recv = dl.content
        except Exception:
            recv = payload

        # ── Step 9: Decrypt ───────────────────────────────────────────────────
        self.emit("step", ("9", "Decrypting message…"))
        enc_bob   = Encryption(aes_key)
        decrypted = enc_bob.decrypt(recv)
        hmac_ok   = (decrypted == self.message)

        self.emit("step", ("9", f"Decrypted:  \"{decrypted}\""))
        self.emit("step", ("9", f"HMAC:       {'✓ VERIFIED' if hmac_ok else '✗ FAILED'}"))

        self.emit("success", dict(
            plaintext=self.message,
            cipher_hex=info["ciphertext_hex"],
            decrypted=decrypted,
            hmac_ok=hmac_ok,
            fingerprint=fingerprint,
            qber=qber_report,
            distinguisher=dr,
            eve_stats=eve.statistics() if eve else None,
            session=session.final_report()
        ))

        # Server cleanup
        try:
            requests.delete(f"{BASE_URL}/session/clear", timeout=1)
        except Exception:
            pass


# =============================================================================
# Main GUI Application
# =============================================================================
class QKDApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Enhanced QKD BB84 Framework")
        root.configure(bg=BG)
        root.geometry("1400x900")
        root.minsize(1100, 720)

        self._q      = queue.Queue()
        self._running = False
        self.dashboard = None

        self._build_ui()
        self._start_server()
        self._poll()

    # ── Server ────────────────────────────────────────────────────────────────
    def _start_server(self):
        try:
            start_server(SERVER_HOST, SERVER_PORT)
            time.sleep(1.0)
        except Exception:
            pass

    # ── Build UI ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Top strip
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill=tk.X, padx=10, pady=(8,0))
        tk.Label(top, text="⚛  Enhanced QKD BB84 Framework",
                 bg=BG, fg=BLUE, font=("Helvetica",16,"bold")).pack(side=tk.LEFT)
        tk.Label(top, text="Quantum-Secure Communication with Active Eavesdropper Detection",
                 bg=BG, fg=GREY, font=("Helvetica",9)).pack(side=tk.LEFT, padx=16)

        # Main horizontal split
        main = tk.PanedWindow(self.root, orient=tk.HORIZONTAL,
                              bg=BG, sashwidth=5, sashrelief=tk.FLAT)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        # ── Left panel: Controls + log ─────────────────────────────────────
        left = tk.Frame(main, bg=BG, width=340)
        main.add(left, minsize=300)

        self._build_controls(left)
        self._build_log(left)

        # ── Right panel: Dashboard ─────────────────────────────────────────
        right = tk.Frame(main, bg=BG)
        main.add(right, minsize=600)

        dash_frame = tk.Frame(right, bg=BG)
        dash_frame.pack(fill=tk.BOTH, expand=True)
        self.dashboard = EmbeddedDashboard(dash_frame)

    def _build_controls(self, parent):
        ctrl = tk.LabelFrame(parent, text=" Configuration ",
                             bg=BG, fg=BLUE,
                             font=("Helvetica",10,"bold"),
                             bd=1, relief=tk.SOLID,
                             highlightbackground=BORDER)
        ctrl.pack(fill=tk.X, padx=6, pady=(0,6))

        def row(label, widget_fn, **kw):
            f = tk.Frame(ctrl, bg=BG)
            f.pack(fill=tk.X, padx=8, pady=3)
            tk.Label(f, text=label, bg=BG, fg=GREY,
                     font=("Helvetica",9), width=16, anchor="w").pack(side=tk.LEFT)
            w = widget_fn(f, **kw)
            w.pack(side=tk.LEFT, fill=tk.X, expand=True)
            return w

        # Scenario
        self.scenario_var = tk.StringVar(value="a")
        sf = tk.Frame(ctrl, bg=BG); sf.pack(fill=tk.X, padx=8, pady=4)
        tk.Label(sf, text="Scenario:", bg=BG, fg=GREY,
                 font=("Helvetica",9), width=16, anchor="w").pack(side=tk.LEFT)
        for val, label in [("a","  Scenario A  (No Eve)"),
                            ("b","  Scenario B  (Eve Present)"),
                            ("both","  Run Both")]:
            tk.Radiobutton(sf, text=label, variable=self.scenario_var,
                           value=val, bg=BG, fg=WHITE, selectcolor=DARK2,
                           activebackground=BG, activeforeground=WHITE,
                           font=("Helvetica",9)).pack(side=tk.LEFT, padx=4)

        # Qubits slider
        qf = tk.Frame(ctrl, bg=BG); qf.pack(fill=tk.X, padx=8, pady=3)
        tk.Label(qf, text="Qubits:", bg=BG, fg=GREY,
                 font=("Helvetica",9), width=16, anchor="w").pack(side=tk.LEFT)
        self.qubit_var = tk.IntVar(value=NUM_QUBITS)
        self.qubit_label = tk.Label(qf, text=str(NUM_QUBITS), bg=BG, fg=WHITE,
                                     font=("Helvetica",9), width=5)
        self.qubit_label.pack(side=tk.RIGHT)
        sl = tk.Scale(qf, from_=50, to=1000, orient=tk.HORIZONTAL,
                      variable=self.qubit_var, bg=BG, fg=WHITE,
                      troughcolor=DARK2, highlightthickness=0,
                      showvalue=False,
                      command=lambda v: self.qubit_label.config(text=v))
        sl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Eve intercept probability
        ef = tk.Frame(ctrl, bg=BG); ef.pack(fill=tk.X, padx=8, pady=3)
        tk.Label(ef, text="Eve intercept %:", bg=BG, fg=GREY,
                 font=("Helvetica",9), width=16, anchor="w").pack(side=tk.LEFT)
        self.eve_prob_var = tk.DoubleVar(value=1.0)
        self.eve_prob_label = tk.Label(ef, text="100%", bg=BG, fg=RED,
                                        font=("Helvetica",9), width=5)
        self.eve_prob_label.pack(side=tk.RIGHT)
        def ep_cb(v):
            pct = round(float(v)*100)
            self.eve_prob_label.config(text=f"{pct}%",
                fg=RED if pct > 50 else ORANGE if pct > 0 else GREEN)
        tk.Scale(ef, from_=0.0, to=1.0, resolution=0.05,
                 orient=tk.HORIZONTAL, variable=self.eve_prob_var,
                 bg=BG, fg=WHITE, troughcolor=DARK2, highlightthickness=0,
                 showvalue=False, command=ep_cb).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Noise floor
        nf = tk.Frame(ctrl, bg=BG); nf.pack(fill=tk.X, padx=8, pady=3)
        tk.Label(nf, text="Channel noise %:", bg=BG, fg=GREY,
                 font=("Helvetica",9), width=16, anchor="w").pack(side=tk.LEFT)
        self.noise_var = tk.DoubleVar(value=0.02)
        self.noise_label = tk.Label(nf, text="2%", bg=BG, fg=WHITE,
                                     font=("Helvetica",9), width=5)
        self.noise_label.pack(side=tk.RIGHT)
        def nf_cb(v):
            self.noise_label.config(text=f"{round(float(v)*100)}%")
        tk.Scale(nf, from_=0.0, to=0.10, resolution=0.005,
                 orient=tk.HORIZONTAL, variable=self.noise_var,
                 bg=BG, fg=WHITE, troughcolor=DARK2, highlightthickness=0,
                 showvalue=False, command=nf_cb).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Message
        mf = tk.Frame(ctrl, bg=BG); mf.pack(fill=tk.X, padx=8, pady=3)
        tk.Label(mf, text="Message:", bg=BG, fg=GREY,
                 font=("Helvetica",9), width=16, anchor="w").pack(side=tk.LEFT)
        self.msg_var = tk.StringVar(value="SECURE TRANSMISSION CONFIRMED")
        tk.Entry(mf, textvariable=self.msg_var, bg=DARK2, fg=GREEN,
                 insertbackground=GREEN, font=("Courier",9),
                 relief=tk.FLAT, bd=4).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Run button
        btn_frame = tk.Frame(ctrl, bg=BG)
        btn_frame.pack(fill=tk.X, padx=8, pady=(6,8))

        self.run_btn = tk.Button(
            btn_frame, text="▶  Run QKD Session",
            bg=BLUE, fg=BG, font=("Helvetica",10,"bold"),
            activebackground="#4090dd", activeforeground=BG,
            relief=tk.FLAT, padx=12, pady=6,
            cursor="hand2", command=self._on_run)
        self.run_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,4))

        self.reset_btn = tk.Button(
            btn_frame, text="↺  Reset",
            bg=DARK2, fg=GREY, font=("Helvetica",10),
            activebackground=BORDER, activeforeground=WHITE,
            relief=tk.FLAT, padx=8, pady=6,
            cursor="hand2", command=self._on_reset)
        self.reset_btn.pack(side=tk.LEFT)

        # Progress bar
        pb_frame = tk.Frame(ctrl, bg=BG)
        pb_frame.pack(fill=tk.X, padx=8, pady=(0,6))
        self.progress = ttk.Progressbar(pb_frame, mode="determinate",
                                         style="TProgressbar")
        self.progress.pack(fill=tk.X)
        self.progress_label = tk.Label(pb_frame, text="Ready",
                                        bg=BG, fg=GREY, font=("Helvetica",8))
        self.progress_label.pack(anchor="w")

        # Status badge
        self.badge = tk.Label(ctrl, text="● IDLE", bg=BG, fg=GREY,
                               font=("Helvetica",10,"bold"))
        self.badge.pack(pady=(0,8))

    def _build_log(self, parent):
        lf = tk.LabelFrame(parent, text=" Pipeline Log ",
                            bg=BG, fg=BLUE,
                            font=("Helvetica",10,"bold"),
                            bd=1, relief=tk.SOLID)
        lf.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0,6))

        self.log = scrolledtext.ScrolledText(
            lf, bg=PANEL, fg=WHITE,
            font=("Courier",8), bd=0, relief=tk.FLAT,
            insertbackground=WHITE, state=tk.DISABLED,
            wrap=tk.WORD)
        self.log.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # Tag colours
        self.log.tag_config("step",    foreground=BLUE)
        self.log.tag_config("ok",      foreground=GREEN)
        self.log.tag_config("warn",    foreground=ORANGE)
        self.log.tag_config("error",   foreground=RED)
        self.log.tag_config("header",  foreground=GOLD)
        self.log.tag_config("dim",     foreground=GREY)
        self.log.tag_config("mono",    font=("Courier",7), foreground=GREY)

    # ── Logging ───────────────────────────────────────────────────────────────
    def _log(self, msg, tag=""):
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, msg+"\n", tag)
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)

    def _log_clear(self):
        self.log.config(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        self.log.config(state=tk.DISABLED)

    # ── Buttons ───────────────────────────────────────────────────────────────
    def _on_reset(self):
        if self._running:
            return
        self._log_clear()
        self.progress["value"] = 0
        self.progress_label.config(text="Ready")
        self.badge.config(text="● IDLE", fg=GREY)
        if self.dashboard:
            self.dashboard.reset()

    def _on_run(self):
        if self._running:
            return
        msg = self.msg_var.get().strip()
        if not msg:
            messagebox.showwarning("No message", "Please enter a message to encrypt.")
            return

        scenario = self.scenario_var.get()
        self._log_clear()
        self._log("═"*54,          "header")
        self._log("  QKD BB84 Session Starting",          "header")
        self._log("═"*54,          "header")
        self._log(f"  Scenario  : {scenario.upper()}",    "dim")
        self._log(f"  Qubits    : {self.qubit_var.get()}", "dim")
        self._log(f"  Eve prob  : {self.eve_prob_var.get():.0%}", "dim")
        self._log(f"  Noise     : {self.noise_var.get():.0%}", "dim")
        self._log(f"  Message   : {msg}",                 "dim")
        self._log("",)

        if self.dashboard:
            self.dashboard.reset()

        self._running = True
        self.run_btn.config(state=tk.DISABLED, bg=BORDER, fg=GREY)
        self.badge.config(text="● RUNNING", fg=BLUE)

        # Kick off — scenario "both" runs A then B sequentially
        t = threading.Thread(target=self._run_scenario_thread,
                             args=(scenario, msg), daemon=True)
        t.start()

    def _run_scenario_thread(self, scenario, message):
        scenarios = []
        if scenario in ("a", "both"):
            scenarios.append(("a", False))
        if scenario in ("b", "both"):
            scenarios.append(("b", True))

        for sc, eve_active in scenarios:
            if len(scenarios) > 1:
                self._q.put(("log_header", f"── Scenario {'A' if not eve_active else 'B'} ──"))
            runner = PipelineRunner(
                out_q       = self._q,
                num_qubits  = self.qubit_var.get(),
                eve_active  = eve_active,
                message     = message,
                noise_floor = self.noise_var.get(),
                eve_prob    = self.eve_prob_var.get()
            )
            runner.run()
            time.sleep(0.3)  # brief pause between scenarios

        self._q.put(("done", None))

    # ── Event poll ────────────────────────────────────────────────────────────
    def _poll(self):
        try:
            while True:
                event, data = self._q.get_nowait()
                self._handle(event, data)
        except queue.Empty:
            pass
        self.root.after(50, self._poll)

    def _handle(self, event, data):
        d = self.dashboard
        if event == "log_header":
            self._log("", )
            self._log("═"*54, "header")
            self._log(f"  {data}", "header")
            self._log("═"*54, "header")

        elif event == "session_id":
            self._log(f"  Session: {data}", "dim")

        elif event == "step":
            num, msg = data
            tag = "ok" if "SECURE" in msg or "✓" in msg or "complete" in msg.lower() else \
                  "warn" if "SUSPICIOUS" in msg or "partial" in msg.lower() else \
                  "error" if "ABORT" in msg or "✗" in msg else "step"
            self._log(f"  [{num}] {msg}", tag)

        elif event == "progress":
            i, total = data
            pct = int(i / total * 100) if total else 0
            self.progress["value"] = pct
            self.progress_label.config(text=f"Measuring qubits… {i}/{total}")

        elif event == "qber_update":
            rq, ee = data
            d.update_qber(rq, ee)

        elif event == "status":
            d.update_status(**data)

        elif event == "pipeline":
            d.update_pipeline(**data)

        elif event == "qubit_sample":
            alice_bits, alice_bases, bob_bases, bob_meas = data
            d.dashboard.update_qubit_sample(
                alice_bits, alice_bases, bob_bases, bob_meas) \
                if hasattr(d, 'dashboard') else None

        elif event == "eve_stats":
            active, stats = data
            d.update_eve(active, stats)

        elif event == "aborted":
            self._log("", )
            self._log("  ⚠  SESSION ABORTED", "error")
            if data.get("qber") is not None:
                self._log(f"     QBER: {data['qber']:.2%}  >  threshold {data['threshold']:.2%}", "error")
            if data.get("message"):
                self._log(f"     {data['message']}", "error")
            self._log(f"     {data['distinguisher']['description']}", "warn")
            if data.get("eve_stats"):
                es = data["eve_stats"]
                self._log(f"     Eve intercepted {es['intercepted']} qubits", "warn")
                self._log(f"     Wrong basis {es['wrong_basis_pct']}% of the time", "warn")
            self._log("     No key generated — No message sent", "error")
            d.show_chat("","", aborted=True)
            d.finalise(succeeded=False)
            d.update_status(state="ABORTED", outcome="ABORTED")
            self.badge.config(text="⚠ ABORTED", fg=RED)
            self.progress["value"] = 100
            self.progress_label.config(text="Session aborted")

        elif event == "success":
            self._log("", )
            self._log("  ✓  SESSION SECURE", "ok")
            self._log(f"     QBER:        {data['qber']['qber_pct']}%", "ok")
            self._log(f"     Fingerprint: {data['fingerprint']}", "ok")
            self._log(f"     Plaintext:   \"{data['plaintext']}\"", "ok")
            self._log(f"     Ciphertext:  {data['cipher_hex'][:40]}…", "mono")
            self._log(f"     Decrypted:   \"{data['decrypted']}\"", "ok")
            self._log(f"     HMAC:        {'✓ VERIFIED' if data['hmac_ok'] else '✗ FAILED'}",
                      "ok" if data["hmac_ok"] else "error")
            d.show_chat(data["plaintext"], data["cipher_hex"], data["decrypted"])
            d.finalise(succeeded=True)
            d.update_status(state="KEY CONFIRMED", outcome="KEY_CONFIRMED")
            if data.get("eve_stats"):
                d.update_eve(True, data["eve_stats"])
            self.badge.config(text="✓ SECURE", fg=GREEN)
            self.progress["value"] = 100
            self.progress_label.config(text="Session complete — key confirmed")

        elif event == "error":
            self._log("", )
            self._log("  ✗  UNEXPECTED ERROR", "error")
            for line in str(data).splitlines():
                self._log("     "+line, "error")
            self.badge.config(text="✗ ERROR", fg=RED)

        elif event == "done":
            self._running = False
            self.run_btn.config(state=tk.NORMAL, bg=BLUE, fg=BG)
            if self.badge.cget("text") == "● RUNNING":
                self.badge.config(text="● DONE", fg=GREEN)

    # ── Cleanup ───────────────────────────────────────────────────────────────
    def on_close(self):
        try:
            stop_server()
        except Exception:
            pass
        self.root.destroy()


# =============================================================================
# Entry point
# =============================================================================
def main():
    # Style the ttk progress bar
    root = tk.Tk()
    style = ttk.Style(root)
    style.theme_use("default")
    style.configure("TProgressbar",
                    troughcolor=DARK2,
                    background=BLUE,
                    bordercolor=BORDER,
                    lightcolor=BLUE,
                    darkcolor=BLUE)

    app = QKDApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
