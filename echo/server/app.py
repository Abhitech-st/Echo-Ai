"""FastAPI dashboard server."""
import asyncio, json
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from echo.events import bus, resolve_help
from echo.brain import procedural
from echo.brain.federation import BRAINS

app = FastAPI(title="Echo Dashboard")
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

HTML = static_dir / "dashboard.html"

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML.read_text(encoding="utf-8")

@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"type":"snapshot","data":bus.history[-50:]})
    q = bus.subscribe()
    try:
        while True:
            event = await q.get()
            await websocket.send_json(event)
    except (WebSocketDisconnect, asyncio.CancelledError):
        pass
    finally:
        bus.unsubscribe(q)

@app.post("/api/run_task")
async def run_task(req: Request):
    body = await req.json()
    asyncio.create_task(_runner(body["goal"]))
    return {"ok": True}

async def _runner(goal):
    from echo.agent.loop import smart_agent
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, smart_agent, goal)

@app.post("/api/pause")
def pause_task():
    from echo.agent.loop import set_paused
    set_paused(True)
    bus.emit("control", action="Task paused")
    return {"ok": True}

@app.post("/api/resume")
def resume_task():
    from echo.agent.loop import set_paused
    set_paused(False)
    bus.emit("control", action="Task resumed")
    return {"ok": True}

@app.post("/api/answer_help")
async def answer_help(req: Request):
    body = await req.json()
    req_id = body.get("id")
    answer = body.get("answer")
    
    # Resolve helper request from event queue
    success = resolve_help(req_id, answer)
    bus.emit("help_answered", id=req_id, answer=answer, success=success)
    return {"ok": success}

@app.post("/api/skills/{skill_id}/toggle_trusted")
def toggle_trusted(skill_id: str):
    recipe = procedural.load(skill_id)
    if recipe:
        recipe["trusted"] = not recipe.get("trusted", False)
        procedural.save(recipe)
        return {"ok": True, "trusted": recipe["trusted"]}
    return JSONResponse({"error": "Skill not found"}, status_code=404)

@app.get("/api/skills")
def get_skills():
    return procedural.list_all()

@app.get("/api/brains")
def get_brains():
    return {n: {"calls": b.calls, "failures": b.failures} for n,b in BRAINS.items()}

@app.get("/api/health")
def get_health():
    import requests
    from echo import config
    from echo.brain import memory
    
    # 1. Brains status
    brains_status = {
        name: {
            "status": "connected" if name in BRAINS else "disconnected",
            "calls": BRAINS[name].calls if name in BRAINS else 0,
            "failures": BRAINS[name].failures if name in BRAINS else 0
        }
        for name in ["local", "groq", "gemini"]
    }
    
    # 2. Telegram status
    telegram_status = "unconfigured"
    if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
        try:
            tg_url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getMe"
            r = requests.get(tg_url, timeout=2)
            telegram_status = "connected" if r.status_code == 200 else "auth_failed"
        except Exception:
            telegram_status = "network_error"
            
    # 3. Gmail status
    gmail_status = "unconfigured"
    token_path = Path("token.json")
    creds_path = Path("credentials.json")
    if token_path.exists():
        gmail_status = "connected"
    elif creds_path.exists():
        gmail_status = "ready_to_authenticate"
        
    # 4. Memory (ChromaDB) status
    memory_status = "disconnected"
    try:
        coll = memory.collection
        count = coll.count()
        memory_status = f"connected ({count} items)"
    except Exception as e:
        memory_status = f"error: {e}"
        
    # 5. Playwright status
    playwright_status = "available"
    try:
        import playwright
    except ImportError:
        playwright_status = "missing_dependencies"
        
    # 6. Reddit status
    reddit_status = "unconfigured"
    if config.REDDIT.get("client_id") and config.REDDIT.get("client_secret"):
        reddit_status = "configured"
        
    return {
        "brains": brains_status,
        "telegram": telegram_status,
        "gmail": gmail_status,
        "memory": memory_status,
        "playwright": playwright_status,
        "reddit": reddit_status,
    }