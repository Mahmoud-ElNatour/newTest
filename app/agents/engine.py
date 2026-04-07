from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass
from typing import Any

from app.models.schemas import AgentAction
from app.services.context_memory import ContextMemory
from app.services.file_system import FileSystemManager
from app.services.ollama_client import OllamaClient
from app.services.terminal import TerminalExecutor
from app.tools.toolkit import ToolRegistry, ToolResult

logger = logging.getLogger(__name__)


@dataclass
class PendingApproval:
    tool_name: str
    args: dict[str, Any]


class AgentEngine:
    def __init__(
        self,
        fs: FileSystemManager,
        terminal: TerminalExecutor,
        ollama: OllamaClient,
        context: ContextMemory,
    ) -> None:
        self.fs = fs
        self.terminal = terminal
        self.ollama = ollama
        self.context = context
        self.status: dict[str, dict[str, Any]] = {}
        self.pending: dict[str, PendingApproval] = {}

    def _build_prompt(self, project: str, run_id: str, user_input: str) -> str:
        file_tree = "\n".join(self.fs.list_files(project)[:100])
        history = "\n".join(f"{m['role']}: {m['content']}" for m in self.context.get_recent(run_id))
        return f"""
You are an AI coding agent. Output ONLY strict JSON.
Allowed tools: read_file, write_file, list_files, delete_file, search_code, run_terminal, final
JSON schema:
{{"action":"tool_name_or_final","arguments":{{}},"message":"optional"}}
Project files:\n{file_tree}
Conversation:\n{history}
User: {user_input}
""".strip()

    def _parse_action(self, raw: str) -> AgentAction:
        try:
            payload = json.loads(raw)
            return AgentAction(**payload)
        except Exception as exc:
            raise ValueError(f"Invalid model JSON: {exc}") from exc

    def _needs_approval(self, action: AgentAction) -> bool:
        return action.action in {"write_file", "delete_file", "run_terminal"}

    async def _build_tools(self, project: str) -> ToolRegistry:
        tools = ToolRegistry()

        async def read_file(args: dict[str, Any]) -> ToolResult:
            path = args["path"]
            return ToolResult(ok=True, data={"content": self.fs.read_file(project, path)})

        async def write_file(args: dict[str, Any]) -> ToolResult:
            self.fs.write_file(project, args["path"], args["content"])
            return ToolResult(ok=True, data={"written": True})

        async def list_files(args: dict[str, Any]) -> ToolResult:
            return ToolResult(ok=True, data={"files": self.fs.list_files(project, args.get("path", "."))})

        async def delete_file(args: dict[str, Any]) -> ToolResult:
            self.fs.delete_file(project, args["path"])
            return ToolResult(ok=True, data={"deleted": True})

        async def search_code(args: dict[str, Any]) -> ToolResult:
            return ToolResult(ok=True, data={"matches": self.fs.search_code(project, args["query"])})

        async def run_terminal(args: dict[str, Any]) -> ToolResult:
            cwd = self.fs._resolve(project)
            result = await self.terminal.run(args["command"], cwd)
            return ToolResult(ok=True, data=result)

        tools.register("read_file", read_file)
        tools.register("write_file", write_file)
        tools.register("list_files", list_files)
        tools.register("delete_file", delete_file)
        tools.register("search_code", search_code)
        tools.register("run_terminal", run_terminal)
        return tools

    async def run(self, project: str, prompt: str, permissions: list[str]) -> str:
        run_id = str(uuid.uuid4())
        self.status[run_id] = {"status": "running", "result": None, "project": project, "permissions": permissions}
        self.context.add(run_id, "user", prompt)
        tools = await self._build_tools(project)

        for _ in range(8):
            model_prompt = self._build_prompt(project, run_id, prompt)
            raw = await self.ollama.generate(model_prompt)
            logger.info("model_response=%s", raw)
            action = self._parse_action(raw)

            if action.action == "final":
                self.status[run_id] = {"status": "completed", "result": {"message": action.message}}
                return run_id

            if not tools.exists(action.action):
                self.context.add(run_id, "system", f"Unknown action {action.action}")
                continue

            if self._needs_approval(action):
                self.pending[run_id] = PendingApproval(action.action, action.arguments)
                self.status[run_id] = {"status": "waiting_approval", "result": {"pending_action": action.action}}
                return run_id

            result = await tools.call(action.action, action.arguments)
            self.context.add(run_id, "tool", json.dumps(result.data))

        self.status[run_id] = {"status": "failed", "result": {"error": "max_iterations_exceeded"}}
        return run_id

    async def approve(self, run_id: str, approved: bool) -> dict[str, Any]:
        if run_id not in self.pending:
            raise ValueError("No pending approval")
        pending = self.pending.pop(run_id)
        status = self.status.get(run_id)
        if not status:
            raise ValueError("Unknown run_id")

        if not approved:
            status["status"] = "completed"
            status["result"] = {"message": "Action rejected by user"}
            return status

        tools = await self._build_tools(status["project"])
        result = await tools.call(pending.tool_name, pending.args)
        status["status"] = "completed"
        status["result"] = result.data
        return status
