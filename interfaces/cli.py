"""
Rich terminal UI for Grand Vertex Hotel AI Receptionist.

Controls:
  Enter  — record voice
  T      — type a message
  C      — clear conversation
  Q      — quit
"""

from __future__ import annotations

import io
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

# ── Windows UTF-8 fix ───────────────────────────────────────────────────────
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except AttributeError:
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True
        )  # type: ignore[assignment]
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True
        )  # type: ignore[assignment]

import colorama

colorama.init()

# ── ANSI codes ───────────────────────────────────────────────────────────────
R = "\033[0m"  # Reset
BOLD = "\033[1m"
DIM = "\033[2m"
B = "\033[34m"  # Blue
C = "\033[36m"  # Cyan
Y = "\033[33m"  # Yellow
G = "\033[32m"  # Green
M = "\033[35m"  # Magenta
RED = "\033[31m"  # Red
W = "\033[37m"  # White

# 256-color for gold and teal
GOLD = "\033[38;5;220m"
TEAL = "\033[38;5;51m"

# Box-drawing characters
HZ = "\u2500"  # ─
VT = "\u2502"  # │
TL = "\u256d"  # ╭
TR = "\u256e"  # ╮
BL = "\u2570"  # ╰
BR = "\u256f"  # ╯
MT = "\u251c"  # ├
ME = "\u2524"  # ┤

SPINNER_FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

# Terminal width
_WIDTH = 80


def _clr() -> None:
    """Clear terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


def _amplitude_bar(rms: float, width: int = 22) -> str:
    """Colored amplitude bar for microphone level."""
    ratio = min(1.0, rms / 0.05)  # scale so 0.05 rms = 100%
    filled = int(ratio * width)
    empty = width - filled
    if ratio > 0.75:
        color = RED
    elif ratio > 0.4:
        color = Y
    else:
        color = G
    return f"{color}{'█' * filled}{DIM}{'░' * empty}{R}"


def _wrap(text: str, width: int, prefix: str = "") -> list[str]:
    """Simple word-wrap returning list of lines."""
    words = text.split()
    lines: list[str] = []
    current = prefix

    for word in words:
        if len(current) + len(word) + 1 <= width:
            current += ("" if current == prefix else " ") + word
        else:
            if current != prefix:
                lines.append(current)
            current = prefix + word
    if current != prefix:
        lines.append(current)
    if not lines:
        lines.append(prefix)
    return lines


# ── Message dataclass ────────────────────────────────────────────────────────


@dataclass
class ChatMessage:
    role: str  # "user" | "assistant" | "system"
    text: str
    latency: float = 0.0
    ts: float = field(default_factory=time.time)


# ── UI class ─────────────────────────────────────────────────────────────────


class UI:
    """Manages all terminal rendering."""

    MAX_MESSAGES = 20

    def __init__(self, persona_name: str = "Priya") -> None:
        self._persona_name = persona_name
        self._messages: list[ChatMessage] = []
        self._status = "Starting up..."
        self._turn = 0
        self._stt_ms = 0
        self._llm_ms = 0
        self._tts_ms = 0
        self._lock = threading.Lock()

    # ── State mutators ────────────────────────────────────────────────────

    def add_message(self, role: str, text: str, latency: float = 0.0) -> None:
        with self._lock:
            self._messages.append(ChatMessage(role, text, latency))
            if len(self._messages) > self.MAX_MESSAGES:
                self._messages = self._messages[-self.MAX_MESSAGES :]

    def set_status(self, text: str) -> None:
        with self._lock:
            self._status = text

    def set_latency(self, stt_ms: int = 0, llm_ms: int = 0, tts_ms: int = 0) -> None:
        with self._lock:
            self._stt_ms = stt_ms
            self._llm_ms = llm_ms
            self._tts_ms = tts_ms

    def bump_turn(self) -> None:
        with self._lock:
            self._turn += 1

    def clear_messages(self) -> None:
        with self._lock:
            self._messages.clear()
            self._turn = 0

    # ── Rendering ─────────────────────────────────────────────────────────

    def redraw(self) -> None:
        """Full redraw of the terminal UI."""
        with self._lock:
            _clr()
            w = _WIDTH

            # Header
            inner = w - 2
            print(f"{TEAL}{TL}{HZ * inner}{TR}{R}")
            title = f"★ GRAND VERTEX HOTEL — {self._persona_name.upper()} ★"
            pad = (inner - len(title)) // 2
            print(
                f"{TEAL}{VT}{R}{GOLD}{BOLD}{' ' * pad}{title}{' ' * (inner - pad - len(title))}{R}{TEAL}{VT}{R}"
            )
            print(f"{TEAL}{MT}{HZ * inner}{ME}{R}")

            # Messages area (last 12 messages)
            shown = self._messages[-12:]
            for msg in shown:
                if msg.role == "user":
                    prefix = f"  {C}You › {R}"
                    color = W
                elif msg.role == "assistant":
                    prefix = f"  {GOLD}{BOLD}{self._persona_name} › {R}"
                    color = Y
                else:
                    prefix = f"  {DIM}• "
                    color = DIM

                text_w = w - 6
                lines = _wrap(msg.text, text_w)
                for i, line in enumerate(lines):
                    if i == 0:
                        print(f"{TEAL}{VT}{R} {prefix}{color}{line}{R}")
                    else:
                        indent = "  " + " " * (
                            len(prefix) - len(R) - len(prefix.lstrip())
                        )
                        print(f"{TEAL}{VT}{R}  {color}{line}{R}")

                if msg.latency > 0.05 and msg.role == "assistant":
                    print(f"{TEAL}{VT}{R}  {DIM}({msg.latency:.1f}s){R}")

            # Fill blank lines so status bar stays at bottom
            for _ in range(max(0, 12 - len(shown))):
                print(f"{TEAL}{VT}{R}")

            # Status / latency bar
            lat = f"STT {self._stt_ms}ms  LLM {self._llm_ms}ms  TTS {self._tts_ms}ms"
            turn_str = f"Turn {self._turn}"
            status_r = f"{self._status}"
            status_line = f" {DIM}{lat}  │  {turn_str}  │{R} {Y}{status_r}{R}"
            print(f"{TEAL}{MT}{HZ * inner}{ME}{R}")
            print(f"{TEAL}{VT}{R}{status_line}")

            # Controls bar
            controls = (
                f"{DIM}[Enter]{R} speak  "
                f"{DIM}[T]{R} type  "
                f"{DIM}[C]{R} clear  "
                f"{DIM}[Q]{R} quit"
            )
            print(f"{TEAL}{MT}{HZ * inner}{ME}{R}")
            print(f"{TEAL}{VT}{R}  {controls}")
            print(f"{TEAL}{BL}{HZ * inner}{BR}{R}")

    # ── Live animations ───────────────────────────────────────────────────

    def recording_spinner(
        self,
        stop_event: threading.Event,
        audio_level_fn: Callable[[], float],
    ) -> None:
        """Show live recording bar until stop_event is set."""
        t0 = time.perf_counter()
        i = 0
        while not stop_event.is_set():
            rms = audio_level_fn()
            elapsed = time.perf_counter() - t0
            bar = _amplitude_bar(rms)
            spinner = SPINNER_FRAMES[i % len(SPINNER_FRAMES)]
            line = (
                f"\r{TEAL}{VT}{R} {RED}{BOLD}{spinner} RECORDING{R} "
                f"[{bar}] {Y}{elapsed:.1f}s{R}  {DIM}[Enter] to send{R}  "
            )
            sys.stdout.write(line)
            sys.stdout.flush()
            time.sleep(0.08)
            i += 1
        sys.stdout.write("\r" + " " * (_WIDTH - 1) + "\r")
        sys.stdout.flush()

    def thinking_animation(
        self,
        stop_event: threading.Event,
        label: str = "Thinking",
    ) -> None:
        """Show thinking spinner until stop_event is set."""
        i = 0
        while not stop_event.is_set():
            spinner = SPINNER_FRAMES[i % len(SPINNER_FRAMES)]
            dots = "." * ((i // 2) % 4)
            line = f"\r{TEAL}{VT}{R} {M}{BOLD}{spinner} {label}{dots}{R}   "
            sys.stdout.write(line)
            sys.stdout.flush()
            time.sleep(0.1)
            i += 1
        sys.stdout.write("\r" + " " * (_WIDTH - 1) + "\r")
        sys.stdout.flush()


# ── Main run_cli entry point ─────────────────────────────────────────────────


def run_cli() -> None:
    """Main loop for the hotel receptionist CLI."""
    from core.pipeline import create_pipeline
    from core.audio_recorder import get_recorder
    from data.database import get_tool_handler

    tool_handler = get_tool_handler()
    pipeline = create_pipeline("hotel", tool_handler)
    recorder = get_recorder()
    persona_name = pipeline.persona.name
    ui = UI(persona_name)
    session_id = "default"

    ui.set_status("Loading models...")
    ui.redraw()

    # Greet in background so UI stays responsive
    def _greet():
        try:
            greeting = pipeline.persona.greeting
            ui.add_message("assistant", greeting)
            ui.set_status("Ready")
            ui.redraw()
            pipeline.speak(greeting)
        except Exception as e:
            ui.set_status(f"TTS error: {e}")
            ui.redraw()

    threading.Thread(target=_greet, daemon=True).start()

    # ── Main input loop ───────────────────────────────────────────────────
    while True:
        try:
            choice = input().strip().upper()
        except (EOFError, KeyboardInterrupt):
            break

        if choice == "Q":
            ui.set_status("Goodbye!")
            ui.redraw()
            time.sleep(0.5)
            break

        elif choice == "C":
            pipeline.clear_session(session_id)
            ui.clear_messages()
            ui.set_status("Conversation cleared")
            ui.redraw()

        elif choice == "T":
            ui.set_status("Type your message:")
            ui.redraw()
            try:
                user_text = input("  > ").strip()
            except (EOFError, KeyboardInterrupt):
                continue
            if not user_text:
                ui.set_status("Ready")
                ui.redraw()
                continue

            ui.add_message("user", user_text)
            ui.set_status("Thinking...")
            ui.redraw()

            think_stop = threading.Event()
            think_thread = threading.Thread(
                target=ui.thinking_animation, args=(think_stop, "Thinking"), daemon=True
            )
            think_thread.start()

            try:
                t0 = time.perf_counter()
                _, response = pipeline.process_text(user_text, session_id)
                elapsed = time.perf_counter() - t0
                pipeline.stats["llm_ms"] = int(elapsed * 1000)
            except Exception as e:
                response = f"Sorry, I encountered an error: {e}"
                elapsed = 0.0
            finally:
                think_stop.set()
                think_thread.join(timeout=1)

            ui.set_latency(llm_ms=pipeline.stats.get("llm_ms", 0))
            ui.add_message("assistant", response, latency=elapsed)
            ui.bump_turn()
            ui.set_status("Speaking...")
            ui.redraw()

            try:
                pipeline.speak(response)
            except Exception as e:
                ui.set_status(f"TTS error: {e}")

            ui.set_status("Ready")
            ui.redraw()

        else:
            # Voice mode (Enter or any unrecognized key)
            ui.set_status("Listening... speak now")
            ui.redraw()

            rec_stop = threading.Event()
            rec_audio = []
            rec_error = []

            def _record():
                try:
                    audio = recorder.record_until_silence(stop_event=rec_stop)
                    rec_audio.append(audio)
                except Exception as e:
                    rec_error.append(str(e))
                finally:
                    rec_stop.set()

            rec_thread = threading.Thread(target=_record, daemon=True)

            # Spinner thread
            spin_stop = threading.Event()
            spin_thread = threading.Thread(
                target=ui.recording_spinner,
                args=(spin_stop, lambda: recorder.current_rms),
                daemon=True,
            )

            rec_thread.start()
            spin_thread.start()

            # Wait for recording to finish OR user presses Enter
            try:
                input()  # Enter pressed = stop recording early
                rec_stop.set()
            except (EOFError, KeyboardInterrupt):
                rec_stop.set()

            rec_thread.join(timeout=25)
            spin_stop.set()
            spin_thread.join(timeout=1)

            if rec_error:
                ui.set_status(f"Mic error: {rec_error[0]}")
                ui.redraw()
                continue

            import numpy as np

            audio = rec_audio[0] if rec_audio else np.array([], dtype=np.float32)

            if len(audio) == 0:
                ui.set_status("No speech detected — try again")
                ui.redraw()
                continue

            # STT
            ui.set_status("Transcribing...")
            ui.redraw()

            think_stop = threading.Event()
            think_thread = threading.Thread(
                target=ui.thinking_animation,
                args=(think_stop, "Transcribing"),
                daemon=True,
            )
            think_thread.start()

            try:
                import time as _time

                t0 = _time.perf_counter()
                user_text = pipeline._stt.transcribe(audio)
                pipeline.stats["stt_ms"] = int((_time.perf_counter() - t0) * 1000)
            except Exception as e:
                user_text = ""
                pipeline.stats["stt_ms"] = 0
                ui.set_status(f"STT error: {e}")
            finally:
                think_stop.set()
                think_thread.join(timeout=1)

            if not user_text.strip():
                ui.set_status("Could not understand — try again")
                ui.redraw()
                continue

            ui.add_message("user", user_text)
            ui.set_status("Thinking...")
            ui.redraw()

            # LLM
            think_stop2 = threading.Event()
            think_thread2 = threading.Thread(
                target=ui.thinking_animation,
                args=(think_stop2, "Thinking"),
                daemon=True,
            )
            think_thread2.start()

            try:
                t1 = time.perf_counter()
                _, response = pipeline.process_text(user_text, session_id)
                pipeline.stats["llm_ms"] = int((time.perf_counter() - t1) * 1000)
            except Exception as e:
                response = f"I'm sorry, I had an issue: {e}"
                pipeline.stats["llm_ms"] = 0
            finally:
                think_stop2.set()
                think_thread2.join(timeout=1)

            total_latency = (
                pipeline.stats.get("stt_ms", 0) + pipeline.stats.get("llm_ms", 0)
            ) / 1000
            ui.set_latency(
                stt_ms=pipeline.stats.get("stt_ms", 0),
                llm_ms=pipeline.stats.get("llm_ms", 0),
            )
            ui.add_message("assistant", response, latency=total_latency)
            ui.bump_turn()
            ui.set_status("Speaking...")
            ui.redraw()

            # TTS
            try:
                t2 = time.perf_counter()
                pipeline.speak(response)
                pipeline.stats["tts_ms"] = int((time.perf_counter() - t2) * 1000)
                ui.set_latency(
                    stt_ms=pipeline.stats.get("stt_ms", 0),
                    llm_ms=pipeline.stats.get("llm_ms", 0),
                    tts_ms=pipeline.stats.get("tts_ms", 0),
                )
            except Exception as e:
                ui.set_status(f"TTS error: {e}")
                ui.redraw()
                continue

            ui.set_status("Ready")
            ui.redraw()
