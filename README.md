# Social Media Automation Agent

> **⚠️ Compliance & risk notice — read before using**
>
> - Automating an account may **violate the target platform's Terms of Service** and can lead to rate-limiting, suspension or permanent bans.
> - Rewriting and republishing other creators' material raises **copyright and attribution risks**; generated captions are derived from third-party transcripts.
> - This repository is published **for learning and research only**. You are solely responsible for how you use it and for any consequences.

Full-cycle short-video publishing automation on a short-video platform: session-persistent login, AI-generated captions, scheduled daily posting — **337+ posts processed end-to-end without manual steps**.

## What it does

- **Persistent sessions** — profile/cookie-based login state survives restarts; automatic session validation runs before every batch, with fallback re-login
- **AI copy generation** — batch-generates captions via an OpenAI-compatible LLM API, resume-safe (finished items are skipped on re-runs; there is no automatic retry): 337 items produced, **0 empty outputs**
- **Scheduled publishing** — daily jobs via Windows Task Scheduler (cron-equivalent): each run publishes a queue and logs per-item results; failed items are not marked done and are retried on the next run; overlapping runs are prevented by a process lock
- **Resilient flows** — search / feed / publish flows with selector fallback strategies; failures trigger automatic screenshots (saved to `logs/`, timestamped) + logs for debugging

## Tech stack

`Python` · `DrissionPage (Chromium automation)` · `OpenAI-compatible LLM API` · `JSON state file` · `Windows Task Scheduler`

## Key numbers

| Metric | Value |
|---|---|
| AI captions generated | 337 (batch, resume-safe, 0 empty files) |
| Daily publish job | 5 posts per run, fixed daily schedule |
| Failure handling | auto screenshot + log per failed step |
| Session checks | validated before every run, auto re-login |

## How it works

```mermaid
flowchart TD
    A[Config] --> B{Session check<br/>DrissionPage + saved profile}
    B -- valid --> C[(Content queue<br/>markdown copy files)]
    B -- expired --> R[Auto re-login] --> C
    C --> D[Batch AI captions<br/>LLM API · retry/resume]
    D --> E[Publish flow<br/>login → fill → confirm → verify]
    E --> F[Result log<br/>+ error screenshots]
```

## Project layout

```
├── src/
│   ├── config.py          # all tunables, selectors & env-driven secrets
│   ├── fileutils.py       # atomic writes + single-instance process lock
│   ├── session.py         # login state & validation (--login / --check)
│   ├── copy_gen.py        # LLM caption batch generator (resume-safe)
│   ├── content.py         # caption parsing + image matching (offline-safe)
│   ├── publish.py         # publish flow with fallbacks & SMS handling
│   ├── scheduler_entry.py # scheduled job entry point (--dry / --confirm)
│   └── demo.py            # offline demo, no browser / key needed
├── logs/                  # failure screenshots (created at runtime, gitignored)
├── requirements.txt
└── .env.example           # keys never committed
```

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env        # add your LLM API key
python src/demo.py          # offline demo: parse -> classify -> image match
```

**Sample demo output** (real run, no keys needed):

```text
$ python src/demo.py
item     : demo-0001 (2026-12-01)
title    : AI won't replace you — people who use it will
category : tech (keyword hits=2)
tags     : #AI #productivity #automation #careergrowth...
------------------------------------------------------------
item     : demo-0002 (2026-12-02)
title    : How to save money on a 5000/month salary
category : money (keyword hits=7)
tags     : #personalfinance #saving #budgeting #moneyhabits...
------------------------------------------------------------
Pipeline OK: parse -> classify -> image match -> plan.
```


---
*Note: platform name and account details are redacted for compliance. This repo demonstrates the automation architecture; demo data only.*
