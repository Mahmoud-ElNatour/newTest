from __future__ import annotations

import asyncio
import shlex
from pathlib import Path


BLOCKED_SUBSTRINGS = [
    "rm -rf /",
    "shutdown",
    "reboot",
    "mkfs",
    "dd if=",
    "curl http",
    "wget http",
]


class TerminalExecutor:
    def __init__(self, timeout_seconds: int):
        self.timeout_seconds = timeout_seconds

    def validate(self, command: str) -> None:
        lowered = command.lower()
        if any(token in lowered for token in BLOCKED_SUBSTRINGS):
            raise ValueError("Blocked command")

    async def run(self, command: str, cwd: Path) -> dict[str, str | int]:
        self.validate(command)
        args = shlex.split(command)
        process = await asyncio.create_subprocess_exec(
            *args,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=self.timeout_seconds)
            return {
                "stdout": stdout.decode(),
                "stderr": stderr.decode(),
                "exit_code": process.returncode,
            }
        except asyncio.TimeoutError:
            process.kill()
            return {"stdout": "", "stderr": "Command timed out", "exit_code": 124}
