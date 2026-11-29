"""Python tools: ruff lint and pytest, both scoped to workspace/."""

import subprocess
import sys

from smolagents import tool

from da_agents.config import WORKSPACE_DIR
from da_agents.tools.files import resolve_in_workspace

TIMEOUT_S = 300
MAX_OUTPUT = 6000


def _run(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(
            cmd, check=False, cwd=WORKSPACE_DIR, capture_output=True, text=True, timeout=TIMEOUT_S
        )
    except subprocess.TimeoutExpired:
        return f"ERROR: timed out after {TIMEOUT_S}s"
    out = (proc.stdout + proc.stderr).strip()
    if len(out) > MAX_OUTPUT:
        out = "...(truncated)...\n" + out[-MAX_OUTPUT:]
    return f"exit code {proc.returncode}\n{out}"


@tool
def lint_python(path: str = ".") -> str:
    """Run ruff (lint) on a file or folder inside workspace/.

    Args:
        path: File or folder relative to workspace/. Default "." lints everything.
    """
    resolve_in_workspace(path)
    return _run([sys.executable, "-m", "ruff", "check", path])


@tool
def run_pytest(path: str = "tests", keyword: str = "") -> str:
    """Run pytest inside workspace/ and return the output (pass/fail + tracebacks).

    Args:
        path: Test file or folder relative to workspace/. Default "tests".
        keyword: Optional pytest -k expression to select tests. Empty runs all.
    """
    resolve_in_workspace(path)
    cmd = [sys.executable, "-m", "pytest", path, "-q", "--no-header", "-p", "no:cacheprovider"]
    if keyword:
        cmd += ["-k", keyword]
    return _run(cmd)
