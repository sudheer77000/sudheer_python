"""
Minimal Cursor SDK example (Grok Build local agent).

Requires:
  - Python >= 3.12
  - pip install "cursor-sdk>=1.6.1" python-dotenv
  - Grok Build / Cursor desktop installed (signed in)
  - .env with CURSOR_API_KEY (https://cursor.com/dashboard/integrations)

Run:
  python grok.py
  python grok.py "Your question here"
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path
from queue import Empty, Queue
from typing import Any, Mapping

if sys.version_info < (3, 12):
    print(f"Need Python 3.12+, not {sys.version.split()[0]}.", file=sys.stderr)
    sys.exit(1)


def _patch_cursor_bridge_discovery_on_windows() -> None:
    """cursor-sdk selectors on stderr fail on Windows with WinError 10038."""
    if sys.platform != "win32":
        return

    import cursor_sdk._bridge as bridge_mod
    from cursor_sdk._bridge import parse_discovery_line
    from cursor_sdk._bridge_stderr import StderrLines
    from cursor_sdk.errors import CursorSDKError

    if getattr(bridge_mod, "_grok_py_windows_patch", False):
        return

    def _read_discovery_threaded(
        process: Any,
        timeout: float,
        lines: StderrLines | None = None,
    ) -> Mapping[str, Any]:
        if process.stderr is None:
            raise CursorSDKError("Bridge process stderr is unavailable")

        buffered = lines if lines is not None else StderrLines()
        deadline = time.monotonic() + timeout
        stderr_lines: list[str] = []
        queue: Queue[str | None] = Queue()

        def pump() -> None:
            try:
                assert process.stderr is not None
                for line in iter(process.stderr.readline, ""):
                    queue.put(line)
            finally:
                queue.put(None)

        threading.Thread(target=pump, name="cursor-bridge-stderr", daemon=True).start()

        while time.monotonic() < deadline:
            try:
                line = queue.get(timeout=0.1)
            except Empty:
                if process.poll() is not None:
                    break
                continue

            if line is None:
                break

            stderr_lines.append(line)
            buffered.feed(line.encode("utf-8"))
            discovery = parse_discovery_line(line)
            if discovery is not None:
                return discovery

        tail = buffered.finish()
        if tail:
            stderr_lines.append(tail)
            discovery = parse_discovery_line(tail)
            if discovery is not None:
                return discovery

        code = process.poll()
        if code is not None:
            raise CursorSDKError(
                f"Bridge exited before discovery with status {code}: "
                + "".join(stderr_lines)
            )
        raise CursorSDKError("Timed out waiting for bridge discovery")

    bridge_mod._read_discovery = _read_discovery_threaded
    bridge_mod._grok_py_windows_patch = True


_patch_cursor_bridge_discovery_on_windows()

from dotenv import load_dotenv
from cursor_sdk import Agent, AgentOptions, CursorAgentError, LocalAgentOptions

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_PROMPT = "Explain what an API key is in one sentence."
# e.g. D:\VS\sudheer_python\sudheer_python\.env (walk up from Basics_2)
PROJECT_ENV = SCRIPT_DIR.parent.parent / ".env"


def _load_env() -> Path | None:
    explicit = os.getenv("DOTENV_PATH")
    if explicit:
        path = Path(explicit)
        if path.is_file():
            load_dotenv(path)
            return path
    for candidate in (SCRIPT_DIR / ".env", PROJECT_ENV):
        if candidate.is_file():
            load_dotenv(candidate)
            return candidate
    load_dotenv()
    return None


def main() -> None:
    env_path = _load_env()

    api_key = (os.getenv("CURSOR_API_KEY") or "").strip()
    if not api_key:
        print(
            f"Set CURSOR_API_KEY in {PROJECT_ENV} or {SCRIPT_DIR / '.env'}",
            file=sys.stderr,
        )
        sys.exit(1)

    prompt = " ".join(sys.argv[1:]).strip() or DEFAULT_PROMPT
    workspace = SCRIPT_DIR

    if env_path:
        print(f"Loaded .env: {env_path}")
    print(f"Workspace: {workspace}")
    print(f"Prompt: {prompt}\n")

    try:
        result = Agent.prompt(
            prompt,
            AgentOptions(
                api_key=api_key,
                model="composer-2.5",
                local=LocalAgentOptions(cwd=str(workspace)),
            ),
        )
    except CursorAgentError as err:
        print(f"Cursor API error: {err}", file=sys.stderr)
        sys.exit(1)

    if result.status != "finished":
        print(f"Run ended with status={result.status!r}", file=sys.stderr)
        if result.result:
            print(result.result)
        sys.exit(2)

    print(result.result or "(no text returned)")


if __name__ == "__main__":
    main()