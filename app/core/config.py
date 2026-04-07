from pathlib import Path
from pydantic import BaseModel


class Settings(BaseModel):
    project_root: Path = Path("/workspace/newTest/projects").resolve()
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma:latest"
    terminal_timeout_seconds: int = 20


settings = Settings()
settings.project_root.mkdir(parents=True, exist_ok=True)
