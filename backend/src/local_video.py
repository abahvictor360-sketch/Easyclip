"""Videos picked by pasting a file path from the host computer.

Easyclip runs in Docker, so only folders shared with the containers can be
read. HOST_PATH_MAP maps each shared host folder to its read-only mount:

    HOST_PATH_MAP="C:/Users/me/Downloads=/host-media/downloads;/Users/me/Movies=/host-media/videos"

A pasted path such as ``"C:\\Users\\me\\Downloads\\film.mp4"`` (Windows "Copy as
path" adds the quotes) or ``/Users/me/Movies/film.mov`` is mapped to its mount,
checked, and copied once into the uploads folder, because processing writes
files next to the video and the mounts are read-only.
"""

import hashlib
import os
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import List, Optional, Tuple

from .config import get_config

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".wmv", ".flv", ".mts", ".m2ts", ".ts", ".mpg", ".mpeg", ".3gp"}
_WINDOWS_PATH = re.compile(r"^[A-Za-z]:[\\/]")


def clean_path(text: str) -> str:
    """Trim whitespace and the quotes that "Copy as path" adds."""
    return text.strip().strip('"').strip("'").strip()


def is_local_path(text: str) -> bool:
    path = clean_path(text)
    if "://" in path:
        return False
    return bool(_WINDOWS_PATH.match(path)) or path.startswith(("/", "\\\\"))


def _normalise(path: str) -> str:
    """Forward slashes, no trailing slash; drive letters compared case-insensitively."""
    value = path.replace("\\", "/").rstrip("/")
    return value.lower() if _WINDOWS_PATH.match(path) or value[:2] == "//" else value


def _path_map() -> List[Tuple[str, str]]:
    raw = os.getenv("HOST_PATH_MAP", "")
    pairs = []
    for entry in raw.split(";"):
        if "=" not in entry:
            continue
        host, mount = entry.rsplit("=", 1)
        if host.strip() and mount.strip():
            pairs.append((host.strip(), mount.strip()))
    # Longest host prefix first, so nested shared folders map correctly.
    return sorted(pairs, key=lambda pair: len(pair[0]), reverse=True)


def map_host_path(text: str) -> Optional[Path]:
    """The container path for a pasted host path, or None when no shared folder holds it."""
    path = clean_path(text)
    wanted = _normalise(path)
    original = path.replace("\\", "/")
    for host, mount in _path_map():
        prefix = _normalise(host)
        if wanted == prefix or wanted.startswith(prefix + "/"):
            relative = original[len(host.replace("\\", "/").rstrip("/")):].lstrip("/")
            candidate = Path(mount) / PurePosixPath(relative)
            root = Path(mount).resolve()
            resolved = candidate.resolve()
            # Refuse "..": the result must stay inside the shared folder.
            if resolved == root or root in resolved.parents:
                return resolved
            return None
    return None


def resolve_host_video(text: str) -> Path:
    """Readable container path of a pasted host video, with a clear error otherwise."""
    mapped = map_host_path(text)
    if mapped is None:
        shared = ", ".join(host for host, _ in _path_map()) or "none"
        raise ValueError(
            f"Easyclip can only open videos inside these shared folders: {shared}. "
            "Move the video there or upload it."
        )
    if mapped.suffix.lower() not in VIDEO_EXTENSIONS:
        raise ValueError(f"{mapped.name} is not a supported video file.")
    if not mapped.is_file():
        raise ValueError(f"Video not found: {clean_path(text)}")
    return mapped


def copy_host_video(text: str) -> Path:
    """Copy a pasted host video into uploads once and return the copy."""
    source = resolve_host_video(text)
    stat = source.stat()
    digest = hashlib.sha1(f"{source}|{stat.st_size}|{stat.st_mtime_ns}".encode()).hexdigest()[:16]
    target = Path(get_config().temp_dir) / "uploads" / f"local-{digest}{source.suffix.lower()}"
    if target.is_file() and target.stat().st_size == stat.st_size:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    shutil.copyfile(source, partial)
    partial.replace(target)
    return target
