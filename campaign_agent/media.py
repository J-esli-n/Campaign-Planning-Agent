from __future__ import annotations

import json
import base64
import struct
from pathlib import Path
from typing import Any


IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".mpeg"}
MEDIA_SUFFIXES = IMAGE_SUFFIXES | VIDEO_SUFFIXES


def discover_media(input_dir: Path) -> list[Path]:
    if not input_dir.exists():
        return []
    return sorted(
        path
        for path in input_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in MEDIA_SUFFIXES
    )


def _png_dimensions(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as stream:
            header = stream.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return struct.unpack(">II", header[16:24])
    except OSError:
        return None


def inspect_media(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    dimensions = _png_dimensions(path) if suffix == ".png" else None
    result = {
        "media_path": str(path),
        "media_name": path.name,
        "media_type": "image" if suffix in IMAGE_SUFFIXES else "video",
        "media_suffix": suffix,
        "media_size_bytes": path.stat().st_size,
        "width": dimensions[0] if dimensions else None,
        "height": dimensions[1] if dimensions else None,
    }
    if suffix in IMAGE_SUFFIXES:
        try:
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            mime = "image/jpeg" if suffix in {".jpg", ".jpeg"} else f"image/{suffix[1:]}"
            result["media_data_url"] = f"data:{mime};base64,{encoded}"
        except OSError:
            pass
    return result


def media_index(input_dir: Path) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for path in discover_media(input_dir):
        metadata = inspect_media(path)
        index[path.stem.lower()] = metadata
        index[path.name.lower()] = metadata
    return index
