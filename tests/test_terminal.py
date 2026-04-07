import pytest

from app.services.terminal import TerminalExecutor


def test_terminal_run_blocked() -> None:
    executor = TerminalExecutor(3)
    with pytest.raises(ValueError):
        executor.validate("rm -rf /")
