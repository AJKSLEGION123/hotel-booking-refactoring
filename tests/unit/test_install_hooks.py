from pathlib import Path

from scripts.install_hooks import CHECKS, install, render_hook


def test_hook_runs_every_check_with_given_python() -> None:
    hook = render_hook("C:/Python/python.exe")

    assert hook.startswith("#!/bin/sh\n")
    assert 'PYTHON="C:/Python/python.exe"' in hook
    assert "run_check ruff check .\n" in hook
    assert "run_check ruff format --check .\n" in hook
    assert "run_check pytest -q\n" in hook
    assert "exit 1" in hook
    assert len(CHECKS) == 3


def test_checks_run_in_order_lint_format_tests() -> None:
    hook = render_hook("python")

    positions = [hook.index(f"run_check {check}\n") for check in CHECKS]

    assert positions == sorted(positions)
    assert hook.index("run_check pytest -q") < hook.index("all checks passed")


def test_install_writes_hook_with_unix_line_endings(tmp_path: Path) -> None:
    hooks_dir = tmp_path / "hooks"

    hook = install(hooks_dir, "python")

    assert hook == hooks_dir / "pre-commit"
    content = hook.read_bytes()
    assert b"\r\n" not in content
    assert content.decode("utf-8") == render_hook("python")
