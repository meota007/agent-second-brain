"""Drive OpenCode (`opencode run`) as the d-brain engine.

The upstream brain keeps ONE interactive Claude Code TUI alive in tmux and
types prompts into it (that is what keeps usage on a subscription). OpenCode
has no subscription session to preserve: `opencode run --format json` is a
normal one-shot invocation, and `opencode run -s <id>` continues the same
stored session. So this engine:

* runs one `opencode` subprocess per ask();
* persists the OpenCode session id in the runtime dir, which keeps the
  conversational context across restarts (OpenCode stores it under
  ``$XDG_DATA_HOME/opencode``);
* parses structured JSON events instead of scraping a terminal UI, so a
  stalled/misrendered TUI can never silently drop a reply;
* keeps the exact public interface of ClaudeSession (ask / ensure_session /
  force_recover / steer / interrupt / is_* / clear) so the bot, cron runner,
  watchdog and processor are unchanged.

Timeouts and interrupts kill the whole process group: a tool call spawned by
OpenCode must not survive its turn.

NOTE: runtime_dir must be on a LOCAL filesystem (fcntl.flock).
"""

import fcntl
import json
import logging
import os
import signal
import subprocess
import threading
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

from d_brain.services.claude_session import DEFAULT_TIMEOUT, AskResult
from d_brain.services.opencode_parse import classify_failure, extract_reply
from d_brain.services.tmux_parse import PaneState

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "opencode-go/deepseek-v4.1-flash"


class OpenCodeSession:
    """A persistent OpenCode session addressed by a saved session id."""

    def __init__(
        self,
        session_name: str,
        work_dir: Path,
        runtime_dir: Path,
        *,
        model: str | None = None,
        binary: str = "opencode",
        timeout: float = DEFAULT_TIMEOUT,
        environ: dict[str, str] | None = None,
        popen_factory: Callable[..., subprocess.Popen] = subprocess.Popen,
    ) -> None:
        self.session_name = session_name
        self.work_dir = Path(work_dir)
        self.runtime_dir = Path(runtime_dir)
        self.model = model or DEFAULT_MODEL
        self.binary = binary
        self.timeout = timeout
        self._environ = environ
        self._popen = popen_factory

        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.runtime_dir, 0o700)
        except OSError as exc:  # pragma: no cover - Windows/permission edge
            logger.warning(
                "could not restrict %s to owner-only: %s", self.runtime_dir, exc
            )

        self._session_file = self.runtime_dir / "session.id"
        self._ready_flag = self.runtime_dir / "ready"
        self._inflight = self.runtime_dir / "inflight"
        self._lock_file = self.runtime_dir / "ask.lock"
        self._proc_guard = threading.Lock()
        self._proc: subprocess.Popen | None = None

    # ── lock ─────────────────────────────────────────────────────────

    @contextmanager
    def _locked(self, *, blocking: bool = True):
        fd = os.open(self._lock_file, os.O_CREAT | os.O_RDWR, 0o644)
        acquired = False
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
            acquired = True
            yield True
        except BlockingIOError:
            yield False
        finally:
            if acquired:
                fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    # ── state ────────────────────────────────────────────────────────

    def _session_id(self) -> str | None:
        try:
            value = self._session_file.read_text().strip()
        except OSError:
            return None
        return value or None

    def _write_session_id(self, session_id: str) -> None:
        if self._session_id() == session_id:
            return
        tmp = self._session_file.with_suffix(".tmp")
        tmp.write_text(session_id + "\n")
        tmp.replace(self._session_file)

    def _data_dir(self) -> Path:
        root = os.environ.get("XDG_DATA_HOME")
        base = Path(root) if root else Path.home() / ".local" / "share"
        return base / "opencode"

    def _auth_ok(self) -> bool:
        provider = self.model.split("/", 1)[0] if "/" in self.model else None
        if provider == "opencode-go" and os.environ.get("OPENCODE_GO_API_KEY"):
            return True
        auth = self._data_dir() / "auth.json"
        try:
            payload = json.loads(auth.read_text())
        except (OSError, json.JSONDecodeError):
            return False
        if not isinstance(payload, dict):
            return False
        if provider:
            return provider in payload
        return bool(payload)

    def _env(self) -> dict[str, str]:
        env = dict(self._environ if self._environ is not None else os.environ)
        env.setdefault("NO_COLOR", "1")
        env.setdefault("OPENCODE_DISABLE_AUTOUPDATE", "1")
        return env

    # ── lifecycle ────────────────────────────────────────────────────

    def ensure_session(self) -> None:
        """Validate the engine and credentials. No model call, no cost."""
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        resolved = self.binary if os.path.isabs(self.binary) else _which(self.binary)
        if not resolved:
            raise RuntimeError(
                f"opencode binary not found: {self.binary!r} "
                "(install: npm install -g opencode-ai)"
            )
        if not self._auth_ok():
            raise RuntimeError(
                "opencode has no credentials — run `opencode auth login` "
                "in the container terminal (or set OPENCODE_GO_API_KEY)"
            )
        self._ready_flag.write_text("ready\n")

    def is_healthy(self) -> bool:
        return bool(
            self.binary if os.path.isabs(self.binary) else _which(self.binary)
        )

    def current_state(self) -> PaneState:
        if not self.is_healthy() or not self._auth_ok():
            return PaneState.LOGGED_OUT
        return PaneState.READY

    def is_working(self) -> bool:
        with self._proc_guard:
            proc = self._proc
        return proc is not None and proc.poll() is None

    def force_recover(self) -> bool:
        """Kill a stuck run if no ask() holds the lock. Session id survives."""
        with self._locked(blocking=False) as got:
            if not got:
                return False
            self._terminate_current()
            self._ready_flag.unlink(missing_ok=True)
            self._inflight.unlink(missing_ok=True)
            self.ensure_session()
            return True

    def kill(self) -> None:
        with self._locked() as got:
            if got:
                self._terminate_current()
                self._ready_flag.unlink(missing_ok=True)
                self._inflight.unlink(missing_ok=True)

    # ── steering (not supported by the one-shot CLI) ──────────────────

    def steer(self, text: str) -> None:
        """OpenCode's CLI has no mid-turn steering channel.

        Documented no-op: the chat handler already falls back to a normal
        turn when ``is_steerable_turn`` is False.
        """
        logger.info("steer ignored by opencode engine: %s", text[:80])

    def interrupt(self) -> None:
        self._terminate_current()

    def is_turn_active(self) -> bool:
        with self._locked(blocking=False) as got:
            return not got

    def is_steerable_turn(self) -> bool:
        return False

    def send_control(self, text: str) -> None:
        command = text.strip().split(maxsplit=1)[0] if text.strip() else ""
        if command in {"/clear", "/reset"}:
            self.clear()
            return
        logger.info(
            "control command %r has no opencode equivalent; ignored", command
        )

    def clear(self) -> None:
        """Start a fresh OpenCode session (durable vault data is untouched)."""
        with self._locked() as got:
            if got:
                self._session_file.unlink(missing_ok=True)
                self._inflight.unlink(missing_ok=True)

    # ── ask ──────────────────────────────────────────────────────────

    def _build_cmd(self, prompt: str) -> list[str]:
        cmd = [self.binary, "run", "--format", "json", "--auto"]
        if self.model:
            cmd += ["-m", self.model]
        session_id = self._session_id()
        if session_id:
            cmd += ["-s", session_id]
        cmd.append(prompt)
        return cmd

    def ask(
        self,
        prompt: str,
        *,
        timeout: float | None = None,
        request_id: str | None = None,
        wrap: bool = True,
    ) -> AskResult:
        """Run one OpenCode turn; never raises and never hangs forever.

        wrap is accepted for interface parity: structured JSON already
        isolates the final assistant text, so no marker instruction is added.
        """
        rid = uuid.uuid4().hex[:8]
        log_id = request_id or rid
        limit = timeout if timeout is not None else self.timeout

        with self._locked() as got:
            if not got:
                return AskResult("error", detail="could not acquire session lock")
            self._inflight.write_text(f"{log_id}\n{rid}\n")
            try:
                self.ensure_session()
            except Exception as exc:  # noqa: BLE001 — must never escape ask()
                logger.error("ensure_session failed for %s: %s", log_id, exc)
                self._inflight.unlink(missing_ok=True)
                status = "logged_out" if "credential" in str(exc) else "error"
                return AskResult(status, detail=f"session start failed: {exc}")

            cmd = self._build_cmd(prompt)
            logger.info("opencode ask %s (timeout=%ss)", log_id, limit)
            try:
                proc = self._popen(
                    cmd,
                    cwd=str(self.work_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    start_new_session=True,
                    env=self._env(),
                )
            except OSError as exc:
                self._inflight.unlink(missing_ok=True)
                return AskResult("error", detail=f"could not start opencode: {exc}")

            with self._proc_guard:
                self._proc = proc
            try:
                try:
                    stdout, stderr = proc.communicate(timeout=limit)
                except subprocess.TimeoutExpired:
                    self._terminate(proc)
                    stdout, stderr = proc.communicate()
                    self._inflight.unlink(missing_ok=True)
                    return AskResult("timeout", detail=f"no reply in {limit}s")
            finally:
                with self._proc_guard:
                    self._proc = None
                self._inflight.unlink(missing_ok=True)

            reply, session_id = extract_reply(stdout or "")
            if session_id:
                self._write_session_id(session_id)
            if reply:
                return AskResult("ok", reply=reply)
            if proc.returncode == 0:
                return AskResult("error", detail="opencode returned no text")
            status, detail = classify_failure(stderr or "", stdout or "")
            return AskResult(status, detail=detail)

    # ── process helpers ──────────────────────────────────────────────

    def _terminate_current(self) -> None:
        with self._proc_guard:
            proc = self._proc
        if proc is not None:
            self._terminate(proc)

    def _terminate(self, proc: subprocess.Popen) -> None:
        if proc.poll() is not None:
            return
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            proc.terminate()
        except OSError:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
            except OSError:
                proc.kill()


def _which(binary: str) -> str | None:
    from shutil import which

    return which(binary)
