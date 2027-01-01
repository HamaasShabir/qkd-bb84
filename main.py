# =============================================================================
# main.py — Enhanced QKD BB84 Framework — Main Orchestrator
# =============================================================================

import sys
import time
import argparse
import numpy as np
import requests

from rich.console import Console
from rich.panel   import Panel
from rich.rule    import Rule
from rich         import box
from rich.table   import Table

# ── Project imports ───────────────────────────────────────────────────────────
from config import (
    NUM_QUBITS, SERVER_HOST, SERVER_PORT,
    EVE_ACTIVE, EVE_INTERCEPT_PROB, QBER_UPDATE_INTERVAL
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
from visualization.dashboard  import Dashboard
from visualization.explainer  import run_explainer

console = Console()

BASE_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"


# =============================================================================
# Pipeline helpers
# =============================================================================

def _header(title: str):
    console.print()
    console.print(Rule(f"[bold cyan]{title}[/bold cyan]", style="cyan"))
    console.print()


def _run_scenario(scenario_name: str, eve_active: bool,
                  message: str, dashboard: Dashboard) -> dict:
    """
    Run a complete QKD session end-to-end.
    Returns the session final report dict.
    """
    _header(scenario_name)
    session = Session()

    console.print(f"[dim]Session ID:[/dim] [bold]{session.session_id}[/bold]")
    console.print(f"[dim]Qubits:   [/dim] [bold]{NUM_QUBITS}[/bold]")
    console.print(f"[dim]Eve:      [/dim] [bold]{'ACTIVE' if eve_active else 'INACTIVE'}[/bold]")
    console.print()

    dashboard.update_status(
        session_id=session.session_id,
        state="INITIATED",
        elapsed="0.0s",
        qubits=NUM_QUBITS,
    )

    try:
        # ── Step 1: Alice generates qubits ────────────────────────────────────
        console.print("[cyan]► Step 1:[/cyan] Alice generating qubits…")
        alice = Alice(NUM_QUBITS)

        # Print math explainer for first scenario only
        if eve_active is False:
            run_explainer(alice.bits, alice.bases, None)

        # ── Step 2: Set up Eve (optional) ─────────────────────────────────────
        eve = None
        if eve_active:
            console.print("[red]► Eve:[/red]   Eavesdropper initialised — intercept probability "
                          f"{EVE_INTERCEPT_PROB:.0%}")
            eve = Eve(intercept_prob=EVE_INTERCEPT_PROB)

        # ── Step 3: Transmit through quantum channel ───────────────────────────
        console.print("[cyan]► Step 2:[/cyan] Transmitting qubits through quantum channel…")
        session.set_transmitting(NUM_QUBITS)
        dashboard.update_status(
            session_id=session.session_id, state="TRANSMITTING",
            elapsed=f"{session.duration()}s", qubits=NUM_QUBITS
        )

        channel = QuantumChannel(eve=eve, noise_enabled=True)
        received_circuits = channel.transmit(alice.get_circuits(), alice.bases)

        # ── Step 4: Bob measures ───────────────────────────────────────────────
        console.print("[cyan]► Step 3:[/cyan] Bob measuring qubits…")
        bob = Bob(NUM_QUBITS)

        running_qber_values = []
        eve_error_indices   = []

        def progress_cb(i, partial_results, total):
            """Called every 50 qubits with partial measurement results."""
            nonlocal running_qber_values
            # Compute running QBER on partial sifted key
            partial_alice_bases = alice.bases[:i]
            partial_bob_bases   = bob.bases[:i]
            partial_match       = partial_alice_bases == partial_bob_bases
            partial_indices     = np.where(partial_match)[0]

            if len(partial_indices) < 2:
                return

            a_partial = alice.bits[partial_indices]
            b_partial = partial_results[partial_indices]
            rq = QBER().running_qber(a_partial, b_partial)
            running_qber_values = rq

            # Eve errors: qubit positions where Eve used wrong basis
            eve_err = []
            if eve and len(eve.intercepted_indices) > 0:
                for k, idx in enumerate(eve.intercepted_indices):
                    if idx < i and k < len(eve.eve_bases):
                        if alice.bases[idx] != eve.eve_bases[k]:
                            eve_err.append(idx)

            dashboard.update_qber(rq, eve_err)
            dashboard.update_status(
                session_id=session.session_id,
                state="TRANSMITTING",
                elapsed=f"{session.duration()}s",
                qubits=NUM_QUBITS,
                qber=f"{rq[-1]:.2%}" if len(rq) > 0 else "—"
            )

        bob.measure_all(received_circuits, progress_callback=progress_cb)
        console.print(f"   [dim]Measurement complete.[/dim]")

        # ── Step 5: Sifting ───────────────────────────────────────────────────
        console.print("[cyan]► Step 4:[/cyan] Sifting — comparing bases…")
        session.set_sifting({"sifted_length": 0})

        sift_result   = Sifting.sift(
            alice.announce_bases(), bob.announce_bases(),
            alice.bits, bob.measurements
        )
        alice_sifted  = sift_result["alice_sifted"]
        bob_sifted    = sift_result["bob_sifted"]
        sift_stats    = sift_result["stats"]
        session.set_sifting(sift_stats)

        console.print(f"   Sifted key length: [bold]{sift_stats['sifted_length']}[/bold] bits "
                      f"({sift_stats['efficiency_pct']}% efficiency)")

        dashboard.update_pipeline(
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"]
        )
        dashboard.update_qubit_sample(
            alice.bits, alice.bases, bob.bases, bob.measurements
        )
        dashboard.update_status(
            session_id=session.session_id, state="SIFTING",
            elapsed=f"{session.duration()}s",
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"]
        )

        # ── Step 6: QBER check ────────────────────────────────────────────────
        console.print("[cyan]► Step 5:[/cyan] QBER calculation…")
        session.set_qber_check({"qber_pct": 0, "passed": False})
        dashboard.update_status(
            session_id=session.session_id, state="QBER CHECK",
            elapsed=f"{session.duration()}s",
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"]
        )

        qber_module = QBER()
        qber_report, remaining_indices = qber_module.calculate(alice_sifted, bob_sifted)
        session.set_qber_check(qber_report)

        console.print(f"   QBER: [bold]{qber_report['qber_pct']}%[/bold]  "
                      f"Errors: {qber_report['errors_found']}/{qber_report['sample_size']}  "
                      f"Verdict: [bold green]{qber_report['verdict']}[/bold green]")

        # Distinguisher analysis
        dist    = Distinguisher()
        d_report = dist.analyse(qber_report["qber"], qber_report["sample_size"])
        console.print(f"   [dim]{d_report['description']}[/dim]")

        # Final running QBER for full sifted key
        full_running_qber = qber_module.running_qber(alice_sifted, bob_sifted)
        dashboard.update_qber(full_running_qber)

        dashboard.update_pipeline(
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"],
            after_qber=qber_report["remaining_length"]
        )
        dashboard.update_status(
            session_id=session.session_id, state="QBER CHECK",
            elapsed=f"{session.duration()}s",
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"],
            qber=f"{qber_report['qber_pct']}%",
            verdict=qber_report["verdict"],
            verdict_color="#44ff88"
        )

        if eve:
            eve_stats = eve.statistics()
            dashboard.update_eve_panel(
                active=True,
                intercepted=eve_stats["intercepted"],
                wrong_basis=eve_stats["wrong_basis_guesses"],
                info_gain=eve_stats["estimated_info_gain"],
                eve_fraction=d_report["eve_fraction_pct"],
                confidence=d_report["confidence_pct"],
            )

        # ── Step 7: Key derivation ────────────────────────────────────────────
        console.print("[cyan]► Step 6:[/cyan] Deriving AES-256 key…")
        remaining_alice = alice_sifted[remaining_indices]
        aes_key, fingerprint = KeyDerivation.derive(remaining_alice)

        console.print(f"   Key fingerprint: [bold cyan]{fingerprint}[/bold cyan]")
        session.set_key_confirmed(256, fingerprint)

        dashboard.update_pipeline(
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"],
            after_qber=qber_report["remaining_length"],
            aes_bits=256,
            msg_bytes=len(message.encode())
        )
        dashboard.update_status(
            session_id=session.session_id, state="KEY CONFIRMED",
            elapsed=f"{session.duration()}s",
            qubits=NUM_QUBITS,
            sifted=sift_stats["sifted_length"],
            qber=f"{qber_report['qber_pct']}%",
            verdict="KEY CONFIRMED ✓",
            verdict_color="#44ff88"
        )

        # ── Step 8: Fingerprint exchange via server ────────────────────────────
        # Derive Bob's key from same remaining indices and compare fingerprints directly
        remaining_bob = bob_sifted[remaining_indices]
        _, bob_fp     = KeyDerivation.derive(remaining_bob)
        keys_match    = KeyDerivation.fingerprints_match(fingerprint, bob_fp)
        console.print(f"   Key fingerprint match: "
                      f"[bold]{'[green]✓ YES[/green]' if keys_match else '[red]✗ NO[/red]'}[/bold]")
        # Also notify server (best-effort, non-blocking)
        try:
            requests.post(f"{BASE_URL}/session/start",
                          params={"session_id": session.session_id,
                                  "fingerprint": fingerprint}, timeout=1)
            requests.post(f"{BASE_URL}/session/confirm",
                          params={"fingerprint": bob_fp}, timeout=1)
        except Exception:
            pass

        # ── Step 9: Encrypt and send message ──────────────────────────────────
        console.print("[cyan]► Step 7:[/cyan] Encrypting message with AES-256-CBC…")
        enc         = Encryption(aes_key)
        payload     = enc.encrypt(message)
        info        = enc.payload_info(payload)
        cipher_hex  = enc.ciphertext_hex(payload)

        console.print(f"   Plaintext:   [green]{message}[/green]")
        console.print(f"   Ciphertext:  [yellow]{cipher_hex[:48]}…[/yellow]")
        console.print(f"   IV:          [dim]{info['iv_hex']}[/dim]")
        console.print(f"   HMAC:        [dim]{info['hmac_hex'][:32]}…[/dim]")

        # Upload to server
        try:
            requests.post(f"{BASE_URL}/upload/",
                          files={"file": ("msg.bin", payload)}, timeout=2)
            dl   = requests.get(f"{BASE_URL}/download/", timeout=2)
            recv = dl.content
        except Exception:
            recv = payload  # Loopback if server not running

        # ── Step 10: Decrypt ──────────────────────────────────────────────────
        console.print("[cyan]► Step 8:[/cyan] Decrypting message…")
        enc_bob   = Encryption(aes_key)
        decrypted = enc_bob.decrypt(recv)
        hmac_ok   = (decrypted == message)

        console.print(f"   Decrypted:   [bold green]{decrypted}[/bold green]")
        console.print(f"   HMAC check:  [bold]{'✓ VERIFIED' if hmac_ok else '✗ FAILED'}[/bold]")

        dashboard.update_chat(
            plaintext=message,
            cipher_hex=cipher_hex,
            decrypted=decrypted,
            hmac_ok=hmac_ok
        )
        dashboard.finalise(True)

        # Cleanup server session
        try:
            requests.delete(f"{BASE_URL}/session/clear", timeout=2)
        except Exception:
            pass

        _print_session_report(session.final_report(), eve_stats=eve.statistics() if eve else None)
        return session.final_report()

    except SessionAbortException as e:
        console.print()
        console.print(Panel.fit(
            f"[bold red]⚠  SESSION ABORTED[/bold red]\n\n"
            f"QBER: [bold]{e.qber:.2%}[/bold]  (threshold: {e.threshold:.2%})\n"
            f"Eavesdropper confirmed. No key generated. No message sent.",
            border_style="red"
        ))
        session.abort("QBER threshold exceeded", qber=e.qber)

        # Distinguisher even on abort
        dist     = Distinguisher()
        d_report = dist.analyse(e.qber, 1)
        console.print(f"[dim]{d_report['description']}[/dim]")

        dashboard.show_abort(e.qber * 100)
        dashboard.finalise(False)
        dashboard.update_status(
            session_id=session.session_id, state="ABORTED",
            elapsed=f"{session.duration()}s",
            qubits=NUM_QUBITS,
            qber=f"{e.qber:.2%}",
            verdict="ABORTED — Eve Detected",
            verdict_color="#ff4444"
        )
        if eve:
            eve_stats = eve.statistics()
            dashboard.update_eve_panel(
                active=True,
                intercepted=eve_stats["intercepted"],
                wrong_basis=eve_stats["wrong_basis_guesses"],
                info_gain=eve_stats["estimated_info_gain"],
                eve_fraction=d_report["eve_fraction_pct"],
                confidence=d_report["confidence_pct"],
            )
        _print_session_report(session.final_report())
        return session.final_report()

    except KeyTooShortException as e:
        console.print(f"[red]Key too short:[/red] {e}")
        session.fail(str(e))
        return session.final_report()

    except Exception as e:
        import traceback
        console.print(f"[red]Unexpected error:[/red] {e}")
        traceback.print_exc()
        session.fail(str(e))
        return session.final_report()


def _print_session_report(report: dict, eve_stats: dict = None):
    _header("Session Report")
    table = Table(box=box.SIMPLE_HEAVY, show_header=True,
                  header_style="bold white on dark_blue")
    table.add_column("Field", style="cyan", width=22)
    table.add_column("Value", width=40)

    rows = [
        ("Session ID",   report.get("session_id", "—")),
        ("Outcome",      report.get("outcome", "—")),
        ("Duration",     f"{report.get('duration_s', 0)}s"),
        ("Qubits sent",  str(report.get("num_qubits", "—"))),
    ]
    if "sifting" in report:
        s = report["sifting"]
        rows += [
            ("Sifted key length", str(s.get("sifted_length", "—"))),
            ("Sifting efficiency", f"{s.get('efficiency_pct', '—')}%"),
        ]
    if "qber" in report:
        q = report["qber"]
        rows += [
            ("QBER",          f"{q.get('qber_pct', '—')}%"),
            ("Errors found",  str(q.get("errors_found", "—"))),
            ("Sample size",   str(q.get("sample_size", "—"))),
            ("Remaining key", str(q.get("remaining_length", "—")) + " bits"),
        ]
    if "key_length" in report:
        rows.append(("AES key", f"{report['key_length']} bits"))
    if "fingerprint" in report:
        rows.append(("Key fingerprint", report["fingerprint"]))
    if "abort_qber" in report:
        rows.append(("Abort QBER", f"{report['abort_qber']}%"))
    if eve_stats:
        rows += [
            ("Eve intercepted",    str(eve_stats["intercepted"])),
            ("Eve wrong basis",    str(eve_stats["wrong_basis_guesses"])),
            ("Eve info gain est.", f"{eve_stats['estimated_info_gain']}%"),
        ]

    for field, val in rows:
        table.add_row(field, val)

    console.print(table)


def _compare_scenarios(report_a: dict, report_b: dict):
    _header("Scenario Comparison")
    table = Table(box=box.ROUNDED, show_header=True,
                  header_style="bold white on dark_blue")
    table.add_column("Metric",     style="cyan",   width=22)
    table.add_column("Scenario A\n(No Eve)", style="green",  width=25)
    table.add_column("Scenario B\n(Eve Present)", style="red", width=25)

    def get(r, key, sub=None):
        if sub:
            return str(r.get(sub, {}).get(key, "—"))
        return str(r.get(key, "—"))

    rows = [
        ("Outcome",       get(report_a, "outcome"),       get(report_b, "outcome")),
        ("Duration",      f"{get(report_a, 'duration_s')}s", f"{get(report_b, 'duration_s')}s"),
        ("Sifted length", get(report_a, "sifted_length", "sifting"),
                          get(report_b, "sifted_length", "sifting")),
        ("QBER",          get(report_a, "qber_pct", "qber") + "%",
                          get(report_b, "qber_pct", "qber") + "%"),
        ("Errors found",  get(report_a, "errors_found", "qber"),
                          get(report_b, "errors_found", "qber")),
        ("Key generated", "YES ✓" if report_a.get("outcome") == "KEY_CONFIRMED" else "NO",
                          "YES ✓" if report_b.get("outcome") == "KEY_CONFIRMED" else "NO ✗"),
        ("Message sent",  "YES ✓" if report_a.get("outcome") == "KEY_CONFIRMED" else "NO",
                          "YES ✓" if report_b.get("outcome") == "KEY_CONFIRMED" else "NO ✗"),
    ]
    for r in rows:
        table.add_row(*r)
    console.print(table)


# =============================================================================
# Entry point
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Enhanced QKD BB84 Framework")
    parser.add_argument("--scenario", choices=["a", "b", "both"],
                        default="both", help="Which scenario to run")
    parser.add_argument("--message", type=str,
                        default="SECURE TRANSMISSION CONFIRMED",
                        help="Message to encrypt in Scenario A")
    parser.add_argument("--no-server", action="store_true",
                        help="Skip starting the FastAPI server")
    args = parser.parse_args()

    # Banner
    console.print()
    console.print(Panel.fit(
        "[bold cyan]Enhanced QKD BB84 Framework[/bold cyan]\n"
        "[dim]Quantum-Secure Communication with Active Eavesdropper Detection[/dim]\n"
        "[dim]RV College of Engineering — Dept. of ISE — 2024-25[/dim]",
        border_style="cyan", box=box.DOUBLE
    ))
    console.print()

    # Start server
    if not args.no_server:
        console.print("[dim]Starting classical channel server…[/dim]")
        try:
            start_server(SERVER_HOST, SERVER_PORT)
            time.sleep(1.5)
            console.print(f"[dim]Server running at http://{SERVER_HOST}:{SERVER_PORT}[/dim]")
        except Exception as e:
            console.print(f"[yellow]Server failed to start ({e}) — continuing without it.[/yellow]")

    # Dashboard
    console.print("[dim]Initialising dashboard…[/dim]")
    dashboard = Dashboard()

    report_a, report_b = None, None

    try:
        if args.scenario in ("a", "both"):
            report_a = _run_scenario(
                "SCENARIO A — Secure Channel (No Eavesdropper)",
                eve_active=False,
                message=args.message,
                dashboard=dashboard
            )
            console.print("\n[dim]Pausing before Scenario B…[/dim]")
            time.sleep(2)

        if args.scenario in ("b", "both"):
            report_b = _run_scenario(
                "SCENARIO B — Compromised Channel (Eve Present)",
                eve_active=True,
                message=args.message,
                dashboard=dashboard
            )

        if report_a and report_b:
            _compare_scenarios(report_a, report_b)

        console.print()
        console.print(Panel.fit(
            "[bold green]Both scenarios complete.[/bold green]\n"
            "[dim]Dashboard is live — close the window to exit.[/dim]",
            border_style="green"
        ))
        dashboard.keep_open()

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    finally:
        if not args.no_server:
            stop_server()
        console.print("[dim]Done.[/dim]")


if __name__ == "__main__":
    main()
