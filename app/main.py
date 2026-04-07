from fastapi import FastAPI

from app.agents.engine import AgentEngine
from app.api.routes import build_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.services.context_memory import ContextMemory
from app.services.file_system import FileSystemManager
from app.services.ollama_client import OllamaClient
from app.services.terminal import TerminalExecutor

setup_logging()

app = FastAPI(title="AI Code Editor Backend", version="0.1.0")

fs = FileSystemManager(settings.project_root)
terminal = TerminalExecutor(settings.terminal_timeout_seconds)
ollama = OllamaClient(settings.ollama_base_url, settings.ollama_model)
context = ContextMemory()
agent = AgentEngine(fs, terminal, ollama, context)

app.include_router(build_router(fs, terminal, agent), prefix="/api")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
