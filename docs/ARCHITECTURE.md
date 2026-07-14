# Echo Architecture

## High-Level

```
┌─────────────────────────────────────────────────────────┐
│                     YOU (browser/CLI/Telegram)          │
└──────────────────────────┬──────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                 DASHBOARD (FastAPI + WS)                │
└──────────────────────────┬──────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   AGENT LOOP                            │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│   │ Planner  │→ │ Executor │→ │ Reflector│              │
│   └──────────┘  └──────────┘  └──────────┘              │
└──────────────────────────┬──────────────────────────────┘
                           │
       ┌───────────────────┼───────────────────┐
       ▼                   ▼                   ▼
  ┌─────────┐         ┌─────────┐         ┌─────────┐
  │  BRAIN  │         │ ACTIONS │         │ HUMANS  │
  │federate │         │ hands   │         │ owner   │
  │ memory  │         │ eyes    │         │ visual  │
  │ skills  │         │ mail    │         │ crowd   │
  └─────────┘         │ web     │         └─────────┘
                      └─────────┘
```

## Module Responsibilities

### `echo/brain/`
- **federation.py** — multi-LLM router with caching & fallback
- **memory.py** — semantic memory (ChromaDB)
- **procedural.py** — skill recipes (JSON workflows)

### `echo/senses/`
- **eyes.py** — screenshots + vision LLM for finding UI elements
- **reader.py** — file reading, OCR, directory listing

### `echo/actions/`
- **hands.py** — mouse, keyboard, app/window control
- **mail.py** — Gmail API integration
- **web.py** — Playwright browser automation

### `echo/humans/`
- **owner.py** — text Telegram bridge to you
- **visual_help.py** — screenshot escalation (captchas, OTPs, choices)
- **crowd.py** — Reddit, Stack Overflow, web search

### `echo/agent/`
- **planner.py** — goal → step list
- **executor.py** — step → tool call
- **reflector.py** — task → lesson
- **loop.py** — orchestrates plan/execute/reflect, hooks into procedural memory
- **tools.py** — unified tool registry

### `echo/server/`
- **app.py** — FastAPI app with WebSocket event stream
- **static/dashboard.html** — single-page dashboard

## Data Flow

```
User: "renew passport"
    │
    ▼
agent/loop.py:smart_agent()
    │
    ├── procedural.find_match()  ← do I have a skill for this?
    │       │
    │       └── YES: replay recipe (with parameter substitution)
    │       └── NO: continue to fresh planning
    │
    ├── planner.make_plan(goal)
    │       │
    │       └── brain.think(task_type="hard")
    │
    ├── for each step:
    │       ├── executor.decide_action(step)
    │       ├── tools[chosen_tool](*args)
    │       │       │
    │       │       ├── may emit help_request → Telegram
    │       │       └── awaits answer
    │       │
    │       └── log_action() → dashboard
    │
    ├── reflector.reflect(trace) → lesson stored in memory
    │
    └── procedural.save() → new skill saved
```

## Event Bus

Every meaningful action emits an event consumed by the dashboard via WebSocket:

| Event | Emitted by |
|-------|-----------|
| `task_start` / `task_end` | agent/loop |
| `thought` | agent/loop, planner |
| `action` | tool execution |
| `brain` | brain/federation |
| `help_request` / `help_resolved` | humans/* |
| `skill_replay` / `skill_saved` | brain/procedural |
| `error` | anywhere |