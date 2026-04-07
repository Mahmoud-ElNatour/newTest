from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Awaitable


@dataclass
class ToolResult:
    ok: bool
    data: dict[str, Any]
    error: str | None = None


ToolCallable = Callable[[dict[str, Any]], Awaitable[ToolResult]]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolCallable] = {}

    def register(self, name: str, fn: ToolCallable) -> None:
        self._tools[name] = fn

    def exists(self, name: str) -> bool:
        return name in self._tools

    async def call(self, name: str, args: dict[str, Any]) -> ToolResult:
        if name not in self._tools:
            return ToolResult(ok=False, data={}, error=f"Unknown tool: {name}")
        return await self._tools[name](args)
