from __future__ import annotations

import asyncio
import logging
import subprocess
import threading
from collections.abc import AsyncIterator

from backend.app.services.llm.base import LLMProvider

logger = logging.getLogger(__name__)

# Sentinel put on the queue by the worker thread once the process has exited,
# carrying (returncode, stderr) so the async side can raise on failure.
_DONE = object()


class ClaudeCLIProvider(LLMProvider):
    def __init__(self, binary_path: str = "claude", extra_args: list[str] | None = None) -> None:
        self._binary = binary_path
        self._extra_args = extra_args or []

    @property
    def provider_label(self) -> str:
        return "claude-cli"

    async def summarize(self, transcript: str, prompt_template: str) -> AsyncIterator[str]:
        prompt = prompt_template.replace("{transcript}", transcript)
        cmd = [self._binary, "-p", prompt, *self._extra_args]

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def _run_process() -> None:
            # uvicorn forces the Windows SelectorEventLoop (needed for its
            # WebSocket transport), but SelectorEventLoop cannot create
            # subprocesses on Windows — only ProactorEventLoop can, and it
            # doesn't support the reader registration uvicorn's WS needs. So
            # the Claude CLI is run with plain blocking subprocess in a
            # worker thread instead of asyncio.create_subprocess_exec, and
            # its output is bridged back to the event loop via this queue.
            try:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
            except OSError as exc:
                loop.call_soon_threadsafe(queue.put_nowait, (_DONE, -1, str(exc)))
                return

            assert process.stdout is not None
            for line in process.stdout:
                loop.call_soon_threadsafe(
                    queue.put_nowait, line.decode("utf-8", errors="replace")
                )
            process.stdout.close()
            returncode = process.wait()
            stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
            loop.call_soon_threadsafe(queue.put_nowait, (_DONE, returncode, stderr))

        threading.Thread(target=_run_process, daemon=True).start()

        while True:
            item = await queue.get()
            if isinstance(item, tuple) and item[0] is _DONE:
                _, returncode, stderr = item
                if returncode != 0:
                    logger.error("claude CLI error: %s", stderr)
                    raise RuntimeError(f"claude CLI exited with code {returncode}: {stderr}")
                return
            yield item
