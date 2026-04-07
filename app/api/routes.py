from __future__ import annotations

import asyncio
import json
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect

from app.agents.engine import AgentEngine
from app.models.schemas import (
    AgentRunRequest,
    ApprovalRequest,
    ChatRequest,
    FilePayload,
    ProjectCreate,
    TerminalExecuteRequest,
)
from app.services.file_system import FileSystemManager
from app.services.terminal import TerminalExecutor


class ConnectionManager:
    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active.remove(websocket)

    async def broadcast(self, payload: dict) -> None:
        data = json.dumps(payload)
        for ws in list(self.active):
            await ws.send_text(data)


def build_router(fs: FileSystemManager, terminal: TerminalExecutor, agent: AgentEngine) -> APIRouter:
    router = APIRouter()
    ws_manager = ConnectionManager()

    @router.get("/projects")
    async def get_projects() -> dict:
        return {"projects": fs.list_projects()}

    @router.post("/projects")
    async def create_project(payload: ProjectCreate) -> dict:
        fs.create_project(payload.name)
        return {"created": payload.name}

    @router.get("/files")
    async def get_files(project: str = Query(...), path: str = Query(".")) -> dict:
        return {"files": fs.list_files(project, path)}

    @router.post("/files")
    async def create_file(project: str, payload: FilePayload) -> dict:
        fs.write_file(project, payload.path, payload.content or "")
        return {"written": payload.path}

    @router.put("/files")
    async def update_file(project: str, payload: FilePayload) -> dict:
        if payload.content is None:
            raise HTTPException(status_code=400, detail="content required")
        fs.write_file(project, payload.path, payload.content)
        return {"updated": payload.path}

    @router.delete("/files")
    async def delete_file(project: str, path: str) -> dict:
        fs.delete_file(project, path)
        return {"deleted": path}

    @router.post("/chat")
    async def chat(payload: ChatRequest) -> dict:
        run_id = await agent.run(payload.project, payload.message, ["read", "write", "terminal"])
        return {"run_id": run_id, "status": agent.status[run_id]}

    @router.post("/agent/run")
    async def run_agent(payload: AgentRunRequest) -> dict:
        run_id = await agent.run(payload.project, payload.prompt, payload.permissions)
        await ws_manager.broadcast({"type": "agent_update", "run_id": run_id, "status": agent.status[run_id]})
        return {"run_id": run_id}

    @router.get("/agent/status")
    async def agent_status(run_id: str) -> dict:
        if run_id not in agent.status:
            raise HTTPException(status_code=404, detail="run_id not found")
        return agent.status[run_id]

    @router.post("/agent/approve-action")
    async def approve_agent(payload: ApprovalRequest) -> dict:
        try:
            status = await agent.approve(payload.run_id, payload.approved)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        await ws_manager.broadcast({"type": "agent_update", "run_id": payload.run_id, "status": status})
        return status

    @router.post("/terminal/execute")
    async def terminal_execute(payload: TerminalExecuteRequest) -> dict:
        cwd = fs._resolve(payload.project)
        result = await terminal.run(payload.command, cwd)
        return result

    @router.get("/terminal/output")
    async def terminal_output() -> dict:
        return {"note": "Use /terminal/execute for direct command execution in this MVP"}

    @router.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await ws_manager.connect(websocket)
        try:
            while True:
                await websocket.receive_text()
                await asyncio.sleep(0.01)
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)

    return router
