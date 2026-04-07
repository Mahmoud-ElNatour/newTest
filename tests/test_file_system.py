from pathlib import Path

from app.services.file_system import FileSystemManager


def test_file_crud(tmp_path: Path) -> None:
    fs = FileSystemManager(tmp_path)
    fs.create_project("demo")
    fs.write_file("demo", "src/a.py", "print('ok')")

    content = fs.read_file("demo", "src/a.py")
    assert "ok" in content

    files = fs.list_files("demo")
    assert "src/a.py" in files

    matches = fs.search_code("demo", "print")
    assert matches

    fs.delete_file("demo", "src/a.py")
    assert "src/a.py" not in fs.list_files("demo")
