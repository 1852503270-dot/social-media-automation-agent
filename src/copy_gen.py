"""Batch caption generation via an OpenAI-compatible LLM API.

Reads source material (video transcripts / post descriptions) from a metadata
JSON file, then produces publish-ready captions with resume-safe batching:
every finished item is written to copy_queue/ and skipped on re-runs (there
is no automatic retry — re-run the command to resume where it stopped).

Usage:
    python src/copy_gen.py --list                 # show material status
    python src/copy_gen.py --batch 10             # generate next 10 captions
    python src/copy_gen.py --id <source-id>       # regenerate one specific item
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
import urllib.request

from config import (COPY_FORMAT, LLM_API_KEY, LLM_BASE_URL, LLM_MAX_TOKENS,
                    LLM_MODEL, LLM_TEMPERATURE, LLM_TIMEOUT, QUEUE_DIR)
from fileutils import atomic_write_text

# Metadata file with scraped source material:
# {"posts": [{"id","title","date","url","likes","type","transcript"}, ...]}
META_FILE = os.getenv(
    "SOURCE_META",
    str((QUEUE_DIR.parent / "runtime_data" / "source_meta.json").resolve()),
)

STYLE_FILE = QUEUE_DIR.parent / "runtime_data" / "style_guide.md"

DEFAULT_STYLE = """# Style guide (content account)
- Positioning: cognitive growth / self-improvement in the AI era
- Tone: conversational, short sentences, direct, sharp — like a smart friend
- Structure: 3-second hook (counter-intuitive / pain point / suspense)
  -> one core idea + one example (cut everything secondary)
  -> closing one-liner + engagement question
- Script length: 150-220 words (~60s read aloud)
- Ban: clickbait exaggeration, exclamation piles, empty chicken soup
- Tags: 5-8, mix broad-traffic and niche tags
"""


def load_style() -> str:
    """Load the style guide, writing a default one on first run."""
    if STYLE_FILE.is_file():
        return STYLE_FILE.read_text(encoding="utf-8")
    STYLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STYLE_FILE.write_text(DEFAULT_STYLE, encoding="utf-8")
    return DEFAULT_STYLE


def llm_chat(key: str, base_url: str, model: str,
             system: str, user: str) -> str:
    """Minimal OpenAI-compatible /chat/completions client (stdlib only)."""
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": LLM_TEMPERATURE,
        "max_tokens": LLM_MAX_TOKENS,
    }).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as r:
        d = json.loads(r.read().decode("utf-8"))
    return d["choices"][0]["message"]["content"]


def pick_source(args) -> dict:
    """Choose the next source item to process (resume-safe ordering).

    --id selects explicitly, --random picks a random not-yet-generated item,
    the default is newest-first among pending items.
    """
    with open(META_FILE, encoding="utf-8") as f:
        posts = json.load(f)["posts"]
    vids = [x for x in posts
            if x.get("type") == "video" and len(x.get("transcript") or "") > 80]
    if args.id:
        for x in vids:
            if x["id"] == args.id:
                return x
        raise SystemExit(f"[!] No transcribed video with id={args.id}")
    pending = [x for x in vids
               if not (QUEUE_DIR / f"copy_{x['id']}.md").is_file()]
    if args.random:
        if not pending:
            raise SystemExit("[random] All items already generated.")
        return random.choice(pending)
    # Default: newest first, skipping items already generated (resume-safe).
    pending.sort(key=lambda v: v.get("date") or "", reverse=True)
    if not pending:
        raise SystemExit("[list] All items already generated.")
    return pending[0]


def build_prompt(src: dict, style: str) -> str:
    """Compose the rewrite prompt: extract ideas, re-express, never copy."""
    return f"""You are a top short-video content strategist. Below is the full transcript
of one video by a source creator. Based on it, write a caption for MY OWN account:
distill the core idea and the best example, re-express in our own voice —
not a copy, not a paraphrase; sharpness of the insight must only increase.

{style}

## Source
- Original title: {src.get('title', '')}
- Original date: {src.get('date', '')}
- Original link: {src.get('url', '')}
- Full transcript:
{src['transcript'].strip()}

## Output format (strictly follow)
{COPY_FORMAT['titles']}
1. ...
2. ...
3. ...
{COPY_FORMAT['body']}
(150-220 words)
{COPY_FORMAT['tags']}
#tag1 #tag2 ...
### Key takeaway
(one line: what this video is really about)"""


def generate_one(src: dict, key: str, base_url: str, model: str) -> str:
    """Generate one caption and save it to copy_queue/."""
    system = ("You are a short-video caption writer. You turn deep content into "
              "conversational short sentences. Quality bar: does the idea make "
              "people listen to the end and want to comment?")
    text = llm_chat(key, base_url, model, system, build_prompt(src, load_style()))
    out_path = QUEUE_DIR / f"copy_{src['id']}.md"
    header = (f"# Copy · {src.get('title', '')[:40]}\n\n"
              f"- Source: [{src['id']}]({src.get('url', '')}) | {src.get('date', '')}\n"
              f"- Generated: {time.strftime('%Y-%m-%d %H:%M')}\n\n---\n\n")
    atomic_write_text(out_path, header + text)
    return str(out_path)


def main() -> None:
    ap = argparse.ArgumentParser(description="Source material -> publish-ready captions")
    ap.add_argument("--id", help="process one specific source id")
    ap.add_argument("--random", action="store_true",
                    help="pick a random not-yet-generated item (single mode)")
    ap.add_argument("--batch", type=int, default=0, help="generate N items")
    ap.add_argument("--list", action="store_true", help="show material status")
    ap.add_argument("--base-url", default=LLM_BASE_URL)
    ap.add_argument("--model", default=LLM_MODEL)
    a = ap.parse_args()

    posts = json.load(open(META_FILE, encoding="utf-8"))["posts"]
    vids = [x for x in posts
            if x.get("type") == "video" and len(x.get("transcript") or "") > 80]
    vids.sort(key=lambda v: v.get("date") or "", reverse=True)
    done = sum(1 for x in vids if (QUEUE_DIR / f"copy_{x['id']}.md").is_file())

    if a.list:
        print(f"Material: {len(vids)} transcribed | captions generated: {done}")
        for x in vids[:10]:
            mark = "✓" if (QUEUE_DIR / f"copy_{x['id']}.md").is_file() else " "
            print(f" {mark} {x['id']} {x.get('date', '')} {x.get('title', '')[:36]}")
        return
    if done >= len(vids) and not a.id:
        print("All material already generated. Use --id to force regeneration.")
        return
    if not LLM_API_KEY:
        print("[!] No LLM_API_KEY in environment / .env.")
        raise SystemExit(1)

    if a.id:
        todo = [x for x in vids if x["id"] == a.id]
    elif a.batch:
        todo = [x for x in vids
                if not (QUEUE_DIR / f"copy_{x['id']}.md").is_file()][:a.batch]
    else:
        # Single-item mode: pick_source honors --random and the default
        # newest-first ordering (the all-done case was handled above).
        todo = [pick_source(a)]

    ok = 0
    for i, src in enumerate(todo):
        try:
            p = generate_one(src, LLM_API_KEY, a.base_url, a.model)
            ok += 1
            print(f"[{i+1}/{len(todo)}] {src['id']} -> {p}")
        except Exception as e:
            print(f"[{i+1}/{len(todo)}] {src['id']} ERR: {str(e)[:120]}")
        time.sleep(1)
    print(f"Done {ok}/{len(todo)}")


if __name__ == "__main__":
    main()
