"""Content helpers shared by the publisher and the demo — no browser imports.

parse_copy / pick_img only depend on the config and the local card library,
so they can be exercised offline (see demo.py).
"""
from __future__ import annotations

import random
import re
from pathlib import Path

from config import COPY_FORMAT, IMAGE_CATEGORIES, LOGS_DIR


def parse_copy(p: Path) -> dict:
    """Parse a generated copy file (markdown with fixed section headers)."""
    t = p.read_text(encoding="utf-8")

    def sec(name: str) -> str:
        m = re.search(r"%s\n(.*?)(?=\n###|\Z)" % re.escape(name), t, re.S)
        return m.group(1).strip() if m else ""

    titles = [re.sub(r"^\d+[\.、\)]\s*", "", x).strip()
              for x in sec(COPY_FORMAT["titles"]).splitlines() if x.strip()]
    body = sec(COPY_FORMAT["body"])
    tags = sec(COPY_FORMAT["tags"]).replace("\n", " ").strip()
    m = re.search(r"\|\s*(\d{4}-\d{2}-\d{2})", t)
    return {"id": p.stem[5:], "titles": titles, "body": body,
            "tags": tags, "date": m.group(1) if m else "1999-01-01"}


def classify(text: str) -> tuple[str, int]:
    """Return (best matching category, keyword hit count)."""
    best, cat = 0, next(iter(IMAGE_CATEGORIES))
    for c, kws in IMAGE_CATEGORIES.items():
        n = sum(1 for k in kws if k.lower() in text.lower())
        if n > best:
            best, cat = n, c
    return cat, best


def pick_img(text: str, state: dict, image_lib: Path) -> str | None:
    """Choose the least-used image whose category best matches the text."""
    cat, _ = classify(text)
    cands = sorted(image_lib.glob(f"{cat}_*.png")) or sorted(image_lib.glob("*.png"))
    # Defensive filter: never publish debug screenshots (publish_fail*) or
    # anything that ended up in the logs dir instead of the image library.
    cands = [c for c in cands
             if not c.name.startswith("publish_fail")
             and LOGS_DIR not in c.resolve().parents]
    if not cands:
        return None
    # Prefer images that have not been used yet (usage tracked in state).
    used: dict = {}
    for v in state.values():
        name = Path(v.get("img", "")).name
        if name:
            used[name] = used.get(name, 0) + 1
    cands.sort(key=lambda x: used.get(x.name, 0) * 100 + random.random())
    return str(cands[0])
