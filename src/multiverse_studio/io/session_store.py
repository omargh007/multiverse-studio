"""Save and reopen a session (.msession = JSON)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..core.blind import file_sha256
from ..core.serialize import session_from_dict, session_to_dict
from ..core.types import Session

SUFFIX = ".msession"


def session_text(session: Session, data_sha256: str | None) -> str:
    """The .msession file contents. ``data_sha256`` identifies the data behind the results."""
    return json.dumps(session_to_dict(session) | {"data_sha256": data_sha256}, indent=2)


def data_unchanged(saved: dict[str, Any], data_path: str | Path) -> bool | None:
    """Is this the data file the session was saved with? None if it holds no fingerprint."""
    lock = saved.get("blind")
    # a locked plan's fingerprint comes first: it is covered by the plan hash
    stored = (lock and lock["plan"].get("data_sha256")) or saved.get("data_sha256")
    return file_sha256(data_path) == stored if stored else None


def save_session(session: Session, path: str | Path) -> Path:
    path = Path(path)
    if path.suffix != SUFFIX:
        path = path.with_suffix(SUFFIX)
    sha = file_sha256(session.data_path) if session.data_path else None
    path.write_text(session_text(session, sha), encoding="utf-8")
    return path


def load_session(path: str | Path) -> Session:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not open '{path.name}': {exc}") from exc
    return session_from_dict(data)
