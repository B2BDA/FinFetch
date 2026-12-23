"""Persistent per-output-format record of successfully processed releases."""
import json
import logging
from pathlib import Path
from uuid import uuid4

log = logging.getLogger(__name__)


def load_manifest(path: Path) -> dict:
    """Read a URL-keyed manifest; fail safely on invalid JSON rather than overwrite it."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not all(isinstance(v, dict) for v in data.values()):
        raise ValueError(f"Invalid release manifest: {path}")
    return data


def save_manifest(path: Path, entries: dict) -> None:
    """Atomically replace the manifest after the dataset has been saved."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    log.debug("Saved release manifest %s", path)
