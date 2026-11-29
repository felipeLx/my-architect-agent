"""File access restricted to workspace/. The agent cannot touch anything else."""

from pathlib import Path

from smolagents import tool

from da_agents.config import WORKSPACE_DIR


def resolve_in_workspace(relative_path: str) -> Path:
    """Resolve a path inside workspace/, refusing anything that escapes it."""
    target = (WORKSPACE_DIR / relative_path).resolve()
    if not target.is_relative_to(WORKSPACE_DIR.resolve()):
        raise ValueError(f"Path outside workspace refused: {relative_path}")
    return target


@tool
def write_file(path: str, content: str) -> str:
    """Write a text file inside the workspace folder (creates folders as needed).

    Args:
        path: Path relative to workspace/, e.g. "dags/daily_sales.py" or "tests/test_sales.py".
        content: Full file content.
    """
    target = resolve_in_workspace(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} chars to workspace/{path}"


@tool
def read_file(path: str) -> str:
    """Read a text file from the workspace folder.

    Args:
        path: Path relative to workspace/.
    """
    return resolve_in_workspace(path).read_text(encoding="utf-8")


@tool
def list_files(subdir: str = "") -> str:
    """List files in the workspace folder, recursively.

    Args:
        subdir: Optional sub-folder relative to workspace/. Empty string lists everything.
    """
    base = resolve_in_workspace(subdir)
    if not base.exists():
        return "(empty)"
    files = [
        str(p.relative_to(WORKSPACE_DIR)).replace("\\", "/")
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    ]
    return "\n".join(files) or "(empty)"
