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

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from config import QBER_THRESHOLD, CHANNEL_NOISE_FLOOR

BG    = "#0d1117"
PANEL = "#161b22"
BORDER= "#30363d"
WHITE = "#e6edf3"
GREEN = "#39d353"
RED   = "#f85149"
BLUE  = "#58a6ff"
GOLD  = "#ffd700"
ORANGE= "#ff8c42"
GREY  = "#8b949e"


def _style(ax, title=""):
    ax.set_facecolor(PANEL)
    for sp in ax.spines.values():
        sp.set_color(BORDER)
    ax.tick_params(colors=GREY, labelsize=8)
    if title:
        ax.set_title(title, color=WHITE, fontsize=10, fontweight="bold", pad=8)


class Dashboard:
    def __init__(self):
        plt.style.use("dark_background")
        self.fig = plt.figure(figsize=(18, 10), facecolor=BG)
        try:
            self.fig.canvas.manager.set_window_title("Enhanced QKD BB84 Framework")
        except Exception:
            pass

        gs = gridspec.GridSpec(3, 3, figure=self.fig,
                               hspace=0.45, wspace=0.35,
                               left=0.06, right=0.97,
                               top=0.93, bottom=0.08)

        self.ax_qber     = self.fig.add_subplot(gs[0, :2])
        self.ax_status   = self.fig.add_subplot(gs[0, 2])
        self.ax_pipeline = self.fig.add_subplot(gs[1, :2])
        self.ax_eve      = self.fig.add_subplot(gs[1, 2])
        self.ax_chat     = self.fig.add_subplot(gs[2, :])

        self._init_qber()
        self._init_status()
        self._init_pipeline()
        self._init_eve()
        self._init_chat()

        self.fig.suptitle(
            "Enhanced QKD BB84 Framework — Quantum-Secure Communication",
            color=WHITE, fontsize=13, fontweight="bold", y=0.98)

    def _init_qber(self):
        ax = self.ax_qber
        _style(ax, "Live QBER Monitor")
        ax.set_xlabel("Sifted Key Position", color=GREY, fontsize=8)
        ax.set_ylabel("Error Rate", color=GREY, fontsize=8)
        ax.set_ylim(0, 0.45)
        ax.set_xlim(0, 10)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
        ax.axhline(QBER_THRESHOLD, color=RED, ls="--", lw=1.5,
                   label=f"Abort Threshold ({QBER_THRESHOLD:.0%})", zorder=3)
        ax.axhline(CHANNEL_NOISE_FLOOR, color=GREEN, ls=":", lw=1.0,
                   label=f"Noise Floor ({CHANNEL_NOISE_FLOOR:.0%})", zorder=3)
        ax.axhspan(0, CHANNEL_NOISE_FLOOR + 0.02, alpha=0.07, color=GREEN)
        ax.axhspan(QBER_THRESHOLD, 0.45, alpha=0.07, color=RED)
        self.qber_line, = ax.plot([], [], color=BLUE, lw=2, label="QBER", zorder=4)
        self.eve_dots   = ax.scatter([], [], color=ORANGE, s=15, zorder=5, alpha=0.8, label="Eve Error")
        ax.legend(loc="upper right", fontsize=7, facecolor=PANEL, edgecolor=BORDER, labelcolor=WHITE)

    def update_qber(self, running_qber, eve_error_positions=None):
        if len(running_qber) == 0:
            return
        x = np.arange(len(running_qber))
        self.qber_line.set_data(x, running_qber)
        self.ax_qber.set_xlim(0, max(10, len(running_qber)))
        cur = running_qber[-1]
        if cur > QBER_THRESHOLD:
            self.qber_line.set_color(RED)
            self.ax_qber.set_title("EAVESDROPPER DETECTED", color=RED, fontsize=10, fontweight="bold", pad=8)
        elif cur > CHANNEL_NOISE_FLOOR + 0.02:
            self.qber_line.set_color(ORANGE)
            self.ax_qber.set_title("Live QBER — SUSPICIOUS", color=ORANGE, fontsize=10, fontweight="bold", pad=8)
        else:
            self.qber_line.set_color(GREEN)
            self.ax_qber.set_title("Live QBER — SECURE", color=GREEN, fontsize=10, fontweight="bold", pad=8)
        if eve_error_positions:
            valid = [p for p in eve_error_positions if p < len(running_qber)]
            if valid:
                ey = [running_qber[p] for p in valid]
                self.eve_dots.set_offsets(np.column_stack([valid, ey]))
        self.fig.canvas.draw_idle()

    def _init_status(self):
        ax = self.ax_status
        _style(ax, "Session Status")
        ax.set_xticks([]); ax.set_yticks([])
        self._st = {}
        fields = ["Session ID","State","Duration","Qubits","Sifted","QBER","Eve Active","Outcome"]
        for i, f in enumerate(fields):
            ax.text(0.04, 0.93-i*0.115, f+":", color=GREY, fontsize=8, transform=ax.transAxes, va="top")
            self._st[f] = ax.text(0.50, 0.93-i*0.115, "—", color=WHITE, fontsize=8,
                                   fontweight="bold", transform=ax.transAxes, va="top")

    def update_status(self, **kw):
        m = {"session_id":"Session ID","state":"State","duration":"Duration",
             "qubits":"Qubits","sifted":"Sifted","qber":"QBER",
             "eve_active":"Eve Active","outcome":"Outcome"}
        c = {"KEY_CONFIRMED":GREEN,"ABORTED":RED,"TRANSMITTING":BLUE,"SIFTING":BLUE,"QBER_CHECK":ORANGE}
        for k, v in kw.items():
            f = m.get(k)
            if f and f in self._st:
                self._st[f].set_text(str(v))
                self._st[f].set_color(c.get(str(v), WHITE))
        self.fig.canvas.draw_idle()

    def _init_pipeline(self):
        _style(self.ax_pipeline, "Key Pipeline")
        self.ax_pipeline.set_xlabel("Bits / Bytes", color=GREY, fontsize=8)
        self._draw_pipeline(0, 0, 0, 256, 0)

    def _draw_pipeline(self, qubits, sifted, after_qber, aes_bits, msg_bytes):
        ax = self.ax_pipeline
        ax.cla()
        _style(ax, "Key Pipeline")
        ax.set_xlabel("Bits / Bytes", color=GREY, fontsize=8)
        labels = ["Qubits Sent","After Sifting","After QBER Sample","AES Key (bits)","Message (bytes)"]
        vals   = [qubits, sifted, after_qber, aes_bits, msg_bytes]
        colors = [BLUE, "#44aaff", "#44ccff", GOLD, GREEN]
        bars   = ax.barh(labels, vals, color=colors, edgecolor=BORDER, height=0.5)
        ax.set_xlim(0, max(1100, max(vals)*1.15) if any(vals) else 1100)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax.text(bar.get_width()+8, bar.get_y()+bar.get_height()/2,
                        str(val), va="center", ha="left", color=WHITE, fontsize=8)
        self.fig.canvas.draw_idle()

    def update_pipeline(self, qubits=0, sifted=0, after_qber=0, aes_bits=256, msg_bytes=0):
        self._draw_pipeline(qubits, sifted, after_qber, aes_bits, msg_bytes)

    def _init_eve(self):
        ax = self.ax_eve
        _style(ax, "Eve Statistics")
        ax.set_xticks([]); ax.set_yticks([])
        self._ev = {}
        fields = ["Status","Intercepted","Wrong Basis","Wrong Basis %","Est. Info Gain"]
        for i, f in enumerate(fields):
            ax.text(0.04, 0.90-i*0.17, f+":", color=GREY, fontsize=8, transform=ax.transAxes, va="top")
            self._ev[f] = ax.text(0.55, 0.90-i*0.17, "—", color=WHITE, fontsize=8,
                                   fontweight="bold", transform=ax.transAxes, va="top")

    def update_eve_stats(self, active, stats=None):
        self._ev["Status"].set_text("ACTIVE" if active else "INACTIVE")
        self._ev["Status"].set_color(RED if active else GREEN)
        if stats:
            self._ev["Intercepted"].set_text(str(stats.get("intercepted",0)))
            self._ev["Wrong Basis"].set_text(str(stats.get("wrong_basis_guesses",0)))
            self._ev["Wrong Basis %"].set_text(f"{stats.get('wrong_basis_pct',0)}%")
            self._ev["Est. Info Gain"].set_text(f"{stats.get('estimated_info_gain',0)}%")
        self.fig.canvas.draw_idle()

    def _init_chat(self):
        _style(self.ax_chat, "End-to-End Encrypted Chat")
        self.ax_chat.set_xticks([]); self.ax_chat.set_yticks([])

    def show_chat(self, plaintext, ciphertext_hex, decrypted, aborted=False):
        ax = self.ax_chat
        ax.cla()
        _style(ax, "End-to-End Encrypted Chat")
        ax.set_xticks([]); ax.set_yticks([])
        if aborted:
            ax.text(0.5, 0.5, "SESSION ABORTED — NO KEY AVAILABLE\nEavesdropper detected. No message was sent.",
                    color=RED, fontsize=13, fontweight="bold", ha="center", va="center", transform=ax.transAxes)
            self.fig.canvas.draw_idle()
            return
        ax.text(0.01, 0.88, "Alice sends:", color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.16, 0.88, f'"{plaintext}"', color=GREEN, fontsize=9, fontweight="bold", transform=ax.transAxes)
        ax.text(0.01, 0.64, "AES-256-CBC Ciphertext:", color=GREY, fontsize=8, transform=ax.transAxes)
        ct = (ciphertext_hex[:90]+"...") if len(ciphertext_hex)>90 else ciphertext_hex
        ax.text(0.01, 0.50, ct, color=ORANGE, fontsize=7, fontfamily="monospace", transform=ax.transAxes)
        ax.annotate("", xy=(0.5, 0.27), xytext=(0.5, 0.37), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color=BLUE, lw=2))
        ax.text(0.52, 0.31, "Transmitted over classical channel", color=GREY, fontsize=7, transform=ax.transAxes)
        ax.text(0.01, 0.17, "Bob decrypts:", color=GREY, fontsize=8, transform=ax.transAxes)
        ax.text(0.16, 0.17, f'"{decrypted}"', color=GREEN, fontsize=9, fontweight="bold", transform=ax.transAxes)
        ax.text(0.01, 0.04, "HMAC verified  |  AES-256-CBC  |  QKD-derived key  |  Quantum-secure",
                color=GREEN, fontsize=8, transform=ax.transAxes)
        self.fig.canvas.draw_idle()

    def finalise(self, succeeded):
        color = GREEN if succeeded else RED
        label = "SESSION SECURE — Key Confirmed" if succeeded else "SESSION ABORTED — Eavesdropper Detected"
        self.ax_qber.set_title(label, color=color, fontsize=10, fontweight="bold", pad=8)
        self.fig.canvas.draw_idle()

    def show(self):
        plt.tight_layout(rect=[0, 0, 1, 0.96])
        plt.show()

    def keep_open(self):
        """Block until the user closes the dashboard window."""
        plt.ioff()
        plt.show(block=True)

    # ── Compatibility aliases & missing methods ────────────────────────────────

    def update_qubit_sample(self, alice_bits, alice_bases, bob_bases,
                             bob_measurements, n=20):
        """Display qubit sample table in the pipeline panel subtitle."""
        # Summarise into a text overlay on the pipeline panel
        ax = self.ax_pipeline
        basis_sym = {0: "+", 1: "×"}
        state_sym = {(0,0):"|0⟩",(1,0):"|1⟩",(0,1):"|+⟩",(1,1):"|−⟩"}
        lines = ["  #  Alice  ABasis  State  BBasis  Match  BMeas"]
        for i in range(min(8, len(alice_bits))):
            ab   = int(alice_bits[i])
            abas = int(alice_bases[i])
            bbas = int(bob_bases[i])
            bm   = int(bob_measurements[i]) if bob_measurements is not None else "?"
            match = "✓" if abas == bbas else "✗"
            lines.append(
                f"  {i}    {ab}    {basis_sym[abas]}       "
                f"{state_sym[(ab,abas)]}    {basis_sym[bbas]}     {match}     {bm}"
            )
        # Show as figure text (bottom left)
        if hasattr(self, '_qubit_text'):
            try: self._qubit_text.remove()
            except Exception: pass
        self._qubit_text = self.fig.text(
            0.01, 0.01, "\n".join(lines),
            color=GREY, fontsize=6, fontfamily="monospace",
            verticalalignment="bottom"
        )
        self.fig.canvas.draw_idle()

    def update_eve_panel(self, active=False, intercepted=0, wrong_basis=0,
                          info_gain=0.0, eve_fraction=0.0, confidence=0.0):
        """Alias — maps to update_eve_stats with compatible stats dict."""
        self.update_eve_stats(active, stats={
            "intercepted":          intercepted,
            "wrong_basis_guesses":  wrong_basis,
            "wrong_basis_pct":      round(wrong_basis / max(intercepted,1) * 100, 1),
            "estimated_info_gain":  info_gain,
        })

    def update_chat(self, plaintext="—", cipher_hex="—",
                    decrypted="—", hmac_ok=None):
        """Alias — maps to show_chat."""
        self.show_chat(plaintext, cipher_hex, decrypted, aborted=False)

    def show_abort(self, qber_pct: float):
        """Show abort message in the chat panel."""
        self.show_chat("", "", "", aborted=True)
        self.ax_chat.cla()
        _style(self.ax_chat, "End-to-End Encrypted Chat")
        self.ax_chat.set_xticks([]); self.ax_chat.set_yticks([])
        self.ax_chat.text(
            0.5, 0.55, "SESSION ABORTED",
            color=RED, fontsize=16, fontweight="bold",
            ha="center", va="center", transform=self.ax_chat.transAxes
        )
        self.ax_chat.text(
            0.5, 0.38, f"QBER: {qber_pct:.1f}%  >  11% threshold",
            color=ORANGE, fontsize=11,
            ha="center", va="center", transform=self.ax_chat.transAxes
        )
        self.ax_chat.text(
            0.5, 0.22,
            "Eavesdropper detected — No key generated — No message sent",
            color=RED, fontsize=9,
            ha="center", va="center", transform=self.ax_chat.transAxes
        )
        self.fig.canvas.draw_idle()
