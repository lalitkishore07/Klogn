from __future__ import annotations

import hashlib
import shutil
import subprocess
import uuid
from urllib.parse import urlparse
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
}


@dataclass(frozen=True)
class CodeFile:
    path: Path
    relative_path: str
    content: str
    sha256: str


def clone_repository(git_url: str, repo_id: str | None = None) -> Path:
    """Clone a repository into repo_storage using the local git executable."""
    settings = get_settings()
    repo_name = repo_id or _repo_name_from_url(git_url)
    destination = settings.repo_storage_dir / repo_name
    if shutil.which("git") is None:
        raise FileNotFoundError(
            "Git executable not found. Install Git and make sure it is on your PATH before cloning a GitHub repo."
        )
    settings.repo_storage_dir.mkdir(parents=True, exist_ok=True)

    temp_destination = settings.repo_storage_dir / f"{repo_name}.tmp-{uuid.uuid4().hex}"
    try:
        subprocess.run(["git", "clone", "--depth", "1", git_url, str(temp_destination)], check=True)
        if destination.exists():
            shutil.rmtree(destination)
        shutil.move(str(temp_destination), str(destination))
        return destination
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Git clone failed for {git_url}. "
            f"Check repository access and whether git can write to {settings.repo_storage_dir}."
        ) from exc
    except PermissionError as exc:
        raise PermissionError(
            f"Permission denied while cloning {git_url} into {settings.repo_storage_dir}. "
            f"Ensure the directory is writable and no other process is locking files."
        ) from exc
    finally:
        if temp_destination.exists() and temp_destination != destination:
            try:
                shutil.rmtree(temp_destination)
            except Exception:
                pass


def is_git_url(value: str) -> bool:
    lowered = value.lower().strip()
    return lowered.startswith("http://") or lowered.startswith("https://") or lowered.startswith("git@")


def _repo_name_from_url(git_url: str) -> str:
    if git_url.startswith("git@"):
        tail = git_url.split(":", 1)[-1]
        return Path(tail.rstrip("/").removesuffix(".git")).name or "repo"
    parsed = urlparse(git_url)
    path = parsed.path.rstrip("/").removesuffix(".git")
    return Path(path).name or "repo"


def reset_repo_storage(repo_id: str) -> None:
    destination = get_settings().repo_storage_dir / repo_id
    if destination.exists():
        shutil.rmtree(destination)


def load_repository(repo_path: str | Path) -> list[CodeFile]:
    settings = get_settings()
    root = Path(repo_path).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Repository path does not exist: {root}")

    files: list[CodeFile] = []
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in settings.allowed_extensions:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = path.read_text(encoding="latin-1")
        relative_path = path.relative_to(root).as_posix()
        digest = hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()
        files.append(CodeFile(path=path, relative_path=relative_path, content=content, sha256=digest))
    return files
