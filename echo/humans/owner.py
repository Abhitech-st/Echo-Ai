"""Telegram bridge — ask the owner anything (text)."""
import requests, time
from echo.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from echo.events import log_help_request, log_help_resolved

TG = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}" if TELEGRAM_BOT_TOKEN else None

def _check_setup():
    if not TG or not TELEGRAM_CHAT_ID:
        return False
    return True

def ask_owner(question, context="", urgency="normal", timeout_min=15):
    """Send text question, wait for reply."""
    import uuid, queue
    from echo.events import register_help, unregister_help, log_help_request
    from echo.brain.memory import remember
    from echo import config
    
    is_server = getattr(config, "is_server_mode", False)
    
    req_id = str(uuid.uuid4())
    q = register_help(req_id)
    sent_time = time.time()
    deadline = sent_time + timeout_min * 60
    
    # Fallback to direct console input if CLI mode and no Telegram
    if not is_server and not _check_setup():
        ans = input(f"🎯 Echo needs you: {question}\nYour answer: ").strip()
        log_help_resolved(ans, 0)
        unregister_help(req_id)
        remember(f"User fact: '{ans}' to question: '{question}'", kind="fact")
        return ans
        
    log_help_request(kind="text", question=question, req_id=req_id)
    
    if _check_setup():
        msg = f"🤖 Echo needs you\n\n❓ {question}\n"
        if context: msg += f"\n📋 {context}\n"
        msg += f"\n⏰ {timeout_min} min before I proceed without you."
        try:
            requests.post(f"{TG}/sendMessage",
                          json={"chat_id": TELEGRAM_CHAT_ID, "text": msg})
        except Exception as e:
            print(f"Telegram send failed: {e}")
    else:
        print(f"⚠️ Telegram not configured. Resolve in Dashboard or Telegram (if setup). Question: {question}")
        
    last_update = _get_last_update_id()
    
    while time.time() < deadline:
        # 1. Check dashboard queue
        try:
            ans = q.get(timeout=2)
            log_help_resolved(ans, int(time.time()-sent_time))
            unregister_help(req_id)
            remember(f"User fact: '{ans}' to question: '{question}'", kind="fact")
            return ans
        except queue.Empty:
            pass
            
        # 2. Check Telegram
        if _check_setup():
            try:
                updates = requests.get(f"{TG}/getUpdates",
                    params={"offset": last_update + 1, "timeout": 2}).json()
                for upd in updates.get("result", []):
                    last_update = upd["update_id"]
                    if "message" in upd:
                        m = upd["message"]
                        if m["date"] >= sent_time and m.get("text"):
                            ans = m["text"].strip()
                            log_help_resolved(ans, int(time.time()-sent_time))
                            unregister_help(req_id)
                            remember(f"User fact: '{ans}' to question: '{question}'", kind="fact")
                            return ans
            except Exception as e:
                print(f"Telegram polling: {e}")
        time.sleep(1)
        
    unregister_help(req_id)
    return None  # timeout

def _get_last_update_id():
    if not TG: return 0
    try:
        r = requests.get(f"{TG}/getUpdates", params={"limit": 1, "offset": -1})
        res = r.json().get("result", [])
        return res[0]["update_id"] if res else 0
    except Exception:
        return 0

def notify_owner(message):
    """One-way notification, no reply needed."""
    if not _check_setup(): 
        print(f"📢 {message}")
        return
    requests.post(f"{TG}/sendMessage",
                  json={"chat_id": TELEGRAM_CHAT_ID, "text": f"📢 {message}"})