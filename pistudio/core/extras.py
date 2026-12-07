"""Install hints for optional extras.

The package is not on PyPI, so a hint has to carry the git URL. It also has to
avoid telling someone to install a single extra: re-running an install with
extras replaces the installed set, so ``[barcode]`` on an ``[embed]`` install
removes the PDF writer. Hints therefore name the extra, give the requirement,
and point at the README section that explains combining them.
"""

from __future__ import annotations

REPO_URL = "git+https://github.com/Mindgard/prompt-injection-studio"

README_POINTER = 'See "Adding extras later" in the README; list every extra you want to keep.'


def requirement(extras: str) -> str:
    """Return the quoted install requirement for *extras*, e.g. ``"embed,barcode"``."""
    return f"'prompt-injection-studio[{extras}] @ {REPO_URL}'"


def extra_hint(extra: str) -> str:
    """Return the sentence telling the user which extra provides a missing dependency."""
    return f"It ships in the `{extra}` extra:\n  {requirement(extra)}\n{README_POINTER}"
