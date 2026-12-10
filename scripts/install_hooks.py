import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS = (
    "ruff check .",
    "ruff format --check .",
    "pytest -q",
)

HOOK_HEADER = """#!/bin/sh
PYTHON="{python}"

run_check() {{
    echo "pre-commit: python -m $*"
    if ! "$PYTHON" -m "$@"; then
        echo "pre-commit: FAILED: python -m $*"
        echo "pre-commit: commit blocked, fix the problems and try again"
        exit 1
    fi
}}

"""

HOOK_FOOTER = 'echo "pre-commit: all checks passed"\n'


def render_hook(python: str) -> str:
    checks = "".join(f"run_check {check}\n" for check in CHECKS)
    return HOOK_HEADER.format(python=python) + checks + HOOK_FOOTER


def git_hooks_dir(root: Path) -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--git-path", "hooks"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return (root / result.stdout.strip()).resolve()


def install(hooks_dir: Path, python: str) -> Path:
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook = hooks_dir / "pre-commit"
    hook.write_text(render_hook(python), encoding="utf-8", newline="\n")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook


def main() -> None:
    hook = install(git_hooks_dir(ROOT), Path(sys.executable).as_posix())
    print(f"pre-commit hook installed: {hook}")


if __name__ == "__main__":
    main()
