"""Offline demo — exercises the caption parsing and image-matching logic
without any browser, login or API key.

Writes two sample copy files, parses them back, classifies them into image
categories and prints the publish plan. Run it to verify the pipeline wiring:

    python src/demo.py
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))

from config import COPY_FORMAT, QUEUE_DIR       # noqa: E402
from content import classify, parse_copy, pick_img  # noqa: E402

SAMPLE_1 = """# Copy · AI is reshaping personal productivity

- Source: [demo-0001](https://example.com/watch/0001) | 2026-12-01
- Generated: 2026-12-14 18:00

---

{titles}
1. AI won't replace you — people who use it will
2. How ordinary people capture the AI dividend
3. AI is a lever, not your opponent
{body}
Most people still fear being replaced by AI, but the real gap is not the model —
it's whether you point it at your repetitive work. Calculators didn't erase
mathematicians; they erased the people who refused to use them. My setup is
simple: the three things I repeat every day now run as automation scripts, and
the two hours I get back go into deep work. Tools keep changing. Leverage
thinking doesn't.
{tags}
#AI #productivity #automation #careergrowth
### Key takeaway
AI is leverage — the people who operate it capture the dividend."""

SAMPLE_2 = """# Copy · The first lesson of saving money is tracking it

- Source: [demo-0002](https://example.com/watch/0002) | 2026-12-02
- Generated: 2026-12-14 18:05

---

{titles}
1. How to save money on a 5000/month salary
2. Why your paycheck always disappears
3. Three months of expense tracking changed my wallet
{body}
The problem is rarely income — it's that you don't know where the money went.
I ran a three-month expense-tracking experiment and found takeout plus impulse
buys ate a fifth of my income. The fix is not willpower; it's setting a ceiling
per category and stopping when you hit it. Three months in, my savings crossed
five digits for the first time. Personal finance starts with seeing your cash
flow, not with investing.
{tags}
#personalfinance #saving #budgeting #moneyhabits
### Key takeaway
Seeing your cash flow beats suppressing your spending."""


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="automation_demo_"))
    # Format sample files exactly like the real queue does.
    for name, sample in [("copy_demo-0001.md", SAMPLE_1),
                         ("copy_demo-0002.md", SAMPLE_2)]:
        text = sample.format(titles=COPY_FORMAT["titles"],
                             body=COPY_FORMAT["body"],
                             tags=COPY_FORMAT["tags"])
        (tmp / name).write_text(text, encoding="utf-8")

    print(f"Demo queue: {tmp}\n")
    state: dict = {}
    image_lib = QUEUE_DIR.parent / "card_lib"
    for p in sorted(tmp.glob("copy_*.md")):
        c = parse_copy(p)
        title = (c["titles"][0] if c["titles"] else c["body"][:20]).strip()
        text = (c["titles"][0] + c["body"]) if c["titles"] else c["body"]

        cat, hits = classify(text)
        img = pick_img(text, state, image_lib)
        print(f"item     : {c['id']} ({c['date']})")
        print(f"title    : {title}")
        print(f"category : {cat} (keyword hits={hits})")
        print(f"image    : {Path(img).name if img else '(card_lib empty — offline demo)'}")
        print(f"tags     : {c['tags'][:60]}...")
        print("-" * 60)
        state[c["id"]] = {"img": img or "", "title": title, "ok": False}

    print("Pipeline OK: parse -> classify -> image match -> plan. "
          "Real publishing adds login + upload + submit (see publish.py).")


if __name__ == "__main__":
    main()
