"""The user guide points at pictures that exist and at words the app really shows."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "docs" / "user-guide.md"
SOURCES = ("gui/app.py", "gui/state.py", "io/wording.py", "core/choices.py")

if not GUIDE.exists():  # docs are left out of some distributions
    pytest.skip("user guide not present", allow_module_level=True)

text = GUIDE.read_text(encoding="utf-8")


def test_pictures_exist():
    pictures = re.findall(r"!\[[^\]]+\]\(([^)]+)\)", text)
    assert pictures and all((GUIDE.parent / p).is_file() for p in pictures)


def test_bold_labels_are_words_the_app_shows():
    """Bold in the guide is kept for labels on screen, so a renamed button fails here."""
    shown = "".join(
        (ROOT / "src" / "multiverse_studio" / name).read_text(encoding="utf-8") for name in SOURCES
    ).replace("&amp;", "&")
    not_labels = {
        "does a finding hold up",
        "If you later change your question, check every answer again.",
        "Reopen",
        "Changing the plan after you have seen results",
        "⋮",
    }
    labels = set(re.findall(r"\*\*([^*]+)\*\*", text)) - not_labels
    missing = sorted(label for label in labels if label not in shown)
    assert labels and not missing, missing
