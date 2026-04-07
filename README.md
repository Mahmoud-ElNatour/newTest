# AI-Powered Code Editor Backend (Ollama + Gemma)

FastAPI backend with modular services for:
- Project/file APIs
- Agent loop with manual tool calling
- Terminal execution with guardrails
- WebSocket streaming updates
- Approval workflow for writes/terminal commands

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload
```

## Ollama

Run Ollama locally and pull model:

```bash
ollama pull gemma:latest
```

Default endpoint: `http://localhost:11434`.
