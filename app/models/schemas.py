from typing import Any, Literal
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str


class FilePayload(BaseModel):
    path: str
    content: str | None = None


class ChatRequest(BaseModel):
    project: str
    message: str
    open_files: list[str] = Field(default_factory=list)
    stream: bool = False


class AgentRunRequest(BaseModel):
    project: str
    prompt: str
    permissions: list[Literal["read", "write", "terminal"]] = Field(default_factory=lambda: ["read"])


class AgentAction(BaseModel):
    action: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    message: str | None = None


class AgentStatus(BaseModel):
    run_id: str
    status: Literal["queued", "running", "waiting_approval", "completed", "failed"]
    result: dict[str, Any] | None = None


class ApprovalRequest(BaseModel):
    run_id: str
    approved: bool


class TerminalExecuteRequest(BaseModel):
    project: str
    command: str
