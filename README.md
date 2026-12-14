# Social Media Automation Agent

Full-cycle short-video publishing automation on a short-video platform: session-persistent login, AI-generated captions, scheduled daily posting — **337+ posts processed end-to-end without manual steps**.

![demo](screenshots/demo.gif)
<!-- 【主人填：30秒录屏GIF——终端跑批+发布结果出现的那段 -->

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
    B -- valid --> C[(Content queue<br/>SQLite)]
    B -- expired --> R[Auto re-login] --> C
    C --> D[Batch AI captions<br/>LLM API · retry/resume]
    D --> E[Publish flow<br/>login → fill → confirm → verify]
    E --> F[Result log<br/>+ error screenshots]
```

## Project layout

```
├── src/
│   ├── session.py        # login state & validation
│   ├── copy_gen.py       # LLM caption batch generator
│   ├── publish.py        # publish flow with fallbacks
│   └── scheduler_entry.py# scheduled job entry point
├── screenshots/
├── requirements.txt
└── .env.example          # keys never committed
```

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env   # add your LLM API key
python src/publish.py --dry-run
```

---
*Note: platform name and account details are redacted for compliance. This repo demonstrates the automation architecture; demo data only.*
