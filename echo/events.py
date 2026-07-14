"""Pub-sub event bus — Echo's nervous system."""
import asyncio, datetime, queue, sys
from typing import List

def safe_print(text):
    try:
        print(text)
    except UnicodeEncodeError:
        try:
            print(text.encode("ascii", errors="replace").decode("ascii"))
        except Exception:
            pass

class EventBus:
    def __init__(self):
        self.subscribers: List[asyncio.Queue] = []
        self.history: list = []
    
    def subscribe(self) -> asyncio.Queue:
        q = asyncio.Queue(maxsize=200)
        self.subscribers.append(q)
        return q
    
    def unsubscribe(self, q):
        if q in self.subscribers: self.subscribers.remove(q)
    
    def emit(self, event_type: str, **payload):
        event = {
            "type": event_type,
            "ts": datetime.datetime.now().isoformat(),
            "data": payload,
        }
        self.history.append(event)
        if len(self.history) > 500: self.history.pop(0)
        for q in list(self.subscribers):
            try: q.put_nowait(event)
            except asyncio.QueueFull: pass

bus = EventBus()

# Thread-safe help registry to coordinate Telegram & Dashboard responses
pending_helps = {}

def register_help(req_id):
    q = queue.Queue()
    pending_helps[req_id] = q
    return q

def unregister_help(req_id):
    pending_helps.pop(req_id, None)

def resolve_help(req_id, answer):
    # Try direct lookup
    q = pending_helps.get(req_id)
    if q:
        q.put(answer)
        return True
    # Fallback to key iteration (for loose matching or string-coerced IDs)
    for r_id, q_obj in list(pending_helps.items()):
        if str(r_id) == str(req_id):
            q_obj.put(answer)
            return True
    return False

# Convenience helpers with stdout prints for verbose CLI mode
def log_thought(text):
    safe_print(f"💭 Thought: {text}")
    bus.emit("thought", text=text)

def log_action(tool, args, result):
    safe_print(f"🔧 Action: {tool}({args}) -> {str(result)[:150]}...")
    bus.emit("action", tool=tool, args=args, result=str(result)[:300])

def log_brain(model, latency_ms, cached=False):
    safe_print(f"🧠 Brain: {model} · {latency_ms}ms" + (" (cached)" if cached else ""))
    bus.emit("brain", model=model, latency_ms=latency_ms, cached=cached)

def log_help_request(kind, question, image_url=None, options=None, req_id=None):
    safe_print(f"❓ Help Request [{kind.upper()}]: {question} (ID: {req_id})")
    bus.emit("help_request", kind=kind, question=question, image_url=image_url, options=options, req_id=req_id)

def log_help_resolved(answer, took_sec):
    safe_print(f"✅ Resolved Help: {answer} (took {took_sec}s)")
    bus.emit("help_resolved", answer=str(answer)[:200], took_sec=took_sec)

def log_task_start(goal):
    safe_print(f"\n🎯 Starting Task: {goal}")
    bus.emit("task_start", goal=goal)

def log_task_end(success, duration):
    safe_print(f"🏁 Task End: {'Success' if success else 'Failed'} (took {duration:.1f}s)\n")
    bus.emit("task_end", success=success, duration=duration)

def log_skill_replay(name, runs):
    safe_print(f"♻️ Replaying Skill: {name} (run #{runs})")
    bus.emit("skill_replay", name=name, runs=runs)

def log_skill_saved(name):
    safe_print(f"📚 Saved Skill: {name}")
    bus.emit("skill_saved", name=name)

def log_error(where, msg):
    safe_print(f"❌ Error in {where}: {msg}")
    bus.emit("error", where=where, msg=msg)

def log_chat_response(user_message, echo_response):
    safe_print(f"🤖 Chat Response: {echo_response}")
    bus.emit("chat_response", user_message=user_message, echo_response=echo_response)