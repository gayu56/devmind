from __future__ import annotations

from pathlib import Path


def normalize_repo_path(raw: str) -> Path:
    s = (raw or "").strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()
    return Path(s)


def is_readable_dir(path: Path) -> bool:
    try:
        _ = next(path.iterdir(), None)
        return True
    except Exception:
        return False


def detect_stack(repo: Path) -> list[str]:
    stack: list[str] = []

    if (repo / "pyproject.toml").exists() or (repo / "requirements.txt").exists():
        stack.append("python")

    if (repo / "package.json").exists():
        stack.append("node")

    if (repo / "tsconfig.json").exists():
        stack.append("typescript")

    backend_api = repo / "backend" / "api" / "main.py"
    if backend_api.exists():
        try:
            text = backend_api.read_text(encoding="utf-8")
            if "FastAPI" in text:
                stack.append("fastapi")
        except Exception:
            pass

    return sorted(set(stack))


def is_git_repo(repo: Path) -> bool:
    return (repo / ".git").exists() and (repo / ".git").is_dir()

