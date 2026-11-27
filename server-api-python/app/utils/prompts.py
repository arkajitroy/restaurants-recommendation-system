"""Load versioned prompt files from the package."""

from __future__ import annotations

from importlib import resources


def load_prompt(name: str) -> str:
    """Load ``app/prompts/<name>`` as UTF-8 text."""
    return resources.files("app.prompts").joinpath(name).read_text(encoding="utf-8")
