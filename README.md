# Social Media Automation Agent

Full-cycle short-video publishing automation on a short-video platform: session-persistent login, AI-generated captions, scheduled daily posting — **337+ posts processed end-to-end without manual steps**.

## What it does

- **Persistent sessions** — profile/cookie-based login state survives restarts; automatic session validation runs before every batch, with fallback re-login
- **AI copy generation** — batch-generates captions via an OpenAI-compatible LLM API with retry & resume: 337 items produced, **0 empty outputs**
- **Scheduled publishing** — daily jobs via Windows Task Scheduler (cron-equivalent): each run publishes a queue and logs per-item results
- **Resilient flows** — search / feed / publish flows with selector fallback strategies; failures trigger automatic screenshots + logs for debugging

## Tech stack

`Python` · `DrissionPage (Chromium automation)` · `OpenAI-compatible LLM API` · `SQLite` · `Windows Task Scheduler`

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
│   ├── session.py         # login state & validation (--login / --check)
│   ├── copy_gen.py        # LLM caption batch generator (resume-safe)
│   ├── content.py         # caption parsing + image matching (offline-safe)
│   ├── publish.py         # publish flow with fallbacks & SMS handling
│   ├── scheduler_entry.py # scheduled job entry point (--dry / --confirm)
│   └── demo.py            # offline demo, no browser / key needed
├── screenshots/
├── requirements.txt
└── .env.example           # keys never committed
```

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env        # add your LLM API key
python src/demo.py          # offline demo: parse -> classify -> image match
```

---
*Note: platform name and account details are redacted for compliance. This repo demonstrates the automation architecture; demo data only.*
