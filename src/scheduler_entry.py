"""Scheduled publishing entry point — designed to be called by cron /
Windows Task Scheduler once per day.

Reads the caption queue (copy_queue/copy_*.md), skips items already published
(state tracked in runtime_data/publish_state.json — re-runs never duplicate),
and publishes N items per run with randomized human-like delays in between.

Usage:
    python src/scheduler_entry.py --dry            # print today's plan only
    python src/scheduler_entry.py --confirm        # real publish (default 5)
    python src/scheduler_entry.py --confirm --n 3  # custom batch size
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

from config import PUBLISH_BATCH_DELAY, QUEUE_DIR, STATE_FILE
import publish


def load_state() -> dict:
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(s: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=1),
                          encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="plan only, no login/publish")
    ap.add_argument("--confirm", action="store_true", help="really publish")
    ap.add_argument("--n", type=int, default=5, help="items per run")
    a = ap.parse_args()

    state = load_state()
    copies = [publish.parse_copy(p) for p in sorted(QUEUE_DIR.glob("copy_*.md"))]
    todo = [c for c in copies if c["id"] not in state]
    todo.sort(key=lambda c: (c["date"], c["id"]), reverse=True)
    batch = todo[: a.n]
    publish.log("queue: total=%d pending=%d today=%d (dry=%s confirm=%s)"
                % (len(copies), len(todo), len(batch), a.dry, a.confirm))

    image_lib = QUEUE_DIR.parent / "card_lib"
    for c in batch:
        title = (c["titles"][0] if c["titles"] else c["body"][:20]).strip()
        img = publish.pick_img(
            c["titles"][0] + c["body"] if c["titles"] else c["body"],
            state, image_lib)
        publish.log("PLAN %s %s img=%s title=%s"
                    % (c["id"], c["date"], Path(img).name if img else "none",
                       title[:24]))
        if a.dry:
            continue
        if not img:
            publish.log("SKIP %s image library empty" % c["id"])
            continue
        try:
            ok = publish.publish_one(img, title, c["body"], c["tags"])
            state[c["id"]] = {"date": time.strftime("%Y-%m-%d %H:%M"),
                              "img": img, "title": title, "ok": ok}
            save_state(state)
            publish.log("DONE %s" % c["id"])
        except Exception as e:
            publish.log("FAIL %s %s" % (c["id"], e))
        time.sleep(random.uniform(*PUBLISH_BATCH_DELAY))
    publish.log("ALL DONE (run finished)")


if __name__ == "__main__":
    main()
