from __future__ import annotations

from pathlib import Path
from threading import Lock


class FileSystemManager:
    def __init__(self, root: Path):
        self.root = root
        self._lock = Lock()

    def _resolve(self, project: str, relative_path: str | None = None) -> Path:
        project_root = (self.root / project).resolve()
        project_root.mkdir(parents=True, exist_ok=True)
        target = (project_root / (relative_path or "")).resolve()
        if not str(target).startswith(str(project_root)):
            raise ValueError("Path escapes project root")
        return target

    def list_projects(self) -> list[str]:
        return sorted([p.name for p in self.root.iterdir() if p.is_dir()])

    def create_project(self, name: str) -> Path:
        path = self._resolve(name)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def list_files(self, project: str, path: str = ".") -> list[str]:
        base = self._resolve(project, path)
        if not base.exists():
            return []
        return sorted(str(p.relative_to(self._resolve(project))) for p in base.rglob("*") if p.is_file())

    def read_file(self, project: str, path: str) -> str:
        file_path = self._resolve(project, path)
        return file_path.read_text(encoding="utf-8")

    def write_file(self, project: str, path: str, content: str) -> None:
        file_path = self._resolve(project, path)
        with self._lock:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")

    def delete_file(self, project: str, path: str) -> None:
        file_path = self._resolve(project, path)
        with self._lock:
            if file_path.exists():
                file_path.unlink()

    def search_code(self, project: str, query: str) -> list[dict[str, str | int]]:
        project_root = self._resolve(project)
        matches: list[dict[str, str | int]] = []
        for file_path in project_root.rglob("*"):
            if not file_path.is_file():
                continue
            try:
                for idx, line in enumerate(file_path.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
                    if query in line:
                        matches.append({
                            "path": str(file_path.relative_to(project_root)),
                            "line": idx,
                            "snippet": line.strip(),
                        })
            except OSError:
                continue
        return matches
