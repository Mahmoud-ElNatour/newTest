from __future__ import annotations

from collections import defaultdict


class ContextMemory:
    def __init__(self) -> None:
        self.history: dict[str, list[dict[str, str]]] = defaultdict(list)

    def add(self, run_id: str, role: str, content: str) -> None:
        self.history[run_id].append({"role": role, "content": content})

    def get_recent(self, run_id: str, limit: int = 8) -> list[dict[str, str]]:
        return self.history[run_id][-limit:]
