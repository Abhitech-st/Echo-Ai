"""Send screenshots to the owner via Telegram for visual decisions."""
import requests, time, io, json, uuid
import pyautogui
from echo.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from echo.events import log_help_request, log_help_resolved
from echo.humans.owner import _get_last_update_id

TG = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}" if TELEGRAM_BOT_TOKEN else None

def send_screenshot_to_owner(question, region=None, timeout_min=10, quick_options=None):
    """Capture screen, send to Telegram, wait for response."""
    import uuid, queue
    from echo.events import register_help, unregister_help, log_help_request
    from echo.config import is_server_mode
    from pathlib import Path
    
    req_id = str(uuid.uuid4())
    q = register_help(req_id)
    sent_time = time.time()
    deadline = sent_time + timeout_min * 60
    
    # Try capturing screenshot
    buf = None
    try:
        img = pyautogui.screenshot(region=region)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
    except Exception as e:
        print(f"Screenshot capture failed: {e}")
        
    # Check if CLI mode and no Telegram
    if not getattr(is_server_mode, "is_server_mode", False) and (not TG or not TELEGRAM_CHAT_ID):
        ans = input(f"🎯 Echo needs you (visual task): {question}\nYour answer: ").strip()
        log_help_resolved(ans, 0)
        unregister_help(req_id)
        return {"answer": ans, "via": "console", "took_sec": 0}
        
    # Save screenshot locally in static folder so dashboard can render it
    image_url = None
    if buf:
        try:
            static_dir = Path(__file__).parent.parent / "server" / "static" / "screenshots"
            static_dir.mkdir(parents=True, exist_ok=True)
            img_path = static_dir / f"{req_id}.png"
            img.save(img_path)
            image_url = f"/static/screenshots/{req_id}.png"
        except Exception as e:
            print(f"Failed to save static screenshot: {e}")
            
    log_help_request(kind="visual", question=question, image_url=image_url, options=quick_options, req_id=req_id)
    
    if TG and TELEGRAM_CHAT_ID and buf:
        reply_markup = None
        if quick_options:
            reply_markup = json.dumps({
                "inline_keyboard": [[
                    {"text": opt, "callback_data": f"ans:{opt}"} for opt in quick_options
                ]]
            })
        
        caption = (f"🤖 Echo needs your eyes\n\n❓ {question}\n\n"
                   f"Reply or tap a button.\n⏱ {timeout_min} min")
        data = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption}
        if reply_markup: data["reply_markup"] = reply_markup
        
        try:
            requests.post(f"{TG}/sendPhoto", data=data,
                          files={"photo": ("screen.png", buf, "image/png")})
        except Exception as e:
            print(f"Telegram photo send failed: {e}")
    else:
        print(f"⚠️ Telegram not configured/photo failed. Question: {question}")
        
    last_update = _get_last_update_id()
    
    while time.time() < deadline:
        # 1. Check dashboard queue
        try:
            ans = q.get(timeout=2)
            log_help_resolved(ans, int(time.time()-sent_time))
            unregister_help(req_id)
            return {"answer": ans, "via": "dashboard", "took_sec": int(time.time()-sent_time)}
        except queue.Empty:
            pass
            
        # 2. Check Telegram
        if TG and TELEGRAM_CHAT_ID:
            try:
                updates = requests.get(f"{TG}/getUpdates",
                    params={"offset": last_update + 1, "timeout": 2}).json()
                for upd in updates.get("result", []):
                    last_update = upd["update_id"]
                    # Button tap
                    if "callback_query" in upd:
                        cq = upd["callback_query"]
                        if cq["data"].startswith("ans:"):
                            ans = cq["data"][4:]
                            requests.post(f"{TG}/answerCallbackQuery",
                                json={"callback_query_id": cq["id"], "text": f"Got: {ans}"})
                            log_help_resolved(ans, int(time.time()-sent_time))
                            unregister_help(req_id)
                            return {"answer": ans, "via": "button",
                                    "took_sec": int(time.time()-sent_time)}
                    # Text reply
                    if "message" in upd:
                        m = upd["message"]
                        if m["date"] >= sent_time and m.get("text"):
                            ans = m["text"].strip()
                            log_help_resolved(ans, int(time.time()-sent_time))
                            unregister_help(req_id)
                            return {"answer": ans, "via": "text",
                                    "took_sec": int(time.time()-sent_time)}
            except Exception as e:
                print(f"polling: {e}")
        time.sleep(1)
        
    unregister_help(req_id)
    return {"answer": None, "via": "timeout", "took_sec": timeout_min*60}

def solve_captcha(captcha_region=None, type_into_field=None):
    """Send captcha to owner, type their answer back."""
    result = send_screenshot_to_owner(
        question="Captcha — type the characters you see.",
        region=captcha_region, timeout_min=5)
    
    if not result["answer"]:
        return {"success": False, "reason": "timeout"}
    
    text = result["answer"]
    if type_into_field:
        if isinstance(type_into_field, tuple):
            pyautogui.click(*type_into_field)
        else:
            from echo.actions.hands import click_on
            click_on(type_into_field)
        time.sleep(0.3)
        pyautogui.typewrite(text, interval=0.05)
    
    return {"success": True, "captcha_text": text,
            "solved_in_sec": result["took_sec"]}

def request_otp_from_owner(service_name, timeout_min=3):
    """Ask owner for an OTP that came to their phone."""
    import uuid, queue
    from echo.events import register_help, unregister_help, log_help_request
    from echo.config import is_server_mode
    
    req_id = str(uuid.uuid4())
    q = register_help(req_id)
    sent_time = time.time()
    deadline = sent_time + timeout_min * 60
    
    # Check if CLI mode and no Telegram
    if not getattr(is_server_mode, "is_server_mode", False) and not TG:
        ans = input(f"🎯 OTP for {service_name}: ").strip()
        log_help_resolved(ans, 0)
        unregister_help(req_id)
        return ans
        
    log_help_request(kind="otp", question=f"OTP for {service_name}", req_id=req_id)
    
    if TG and TELEGRAM_CHAT_ID:
        msg = f"🔐 OTP needed\n\nService: {service_name}\nReply with just the code."
        try:
            requests.post(f"{TG}/sendMessage",
                          json={"chat_id": TELEGRAM_CHAT_ID, "text": msg})
        except Exception as e:
            print(f"Telegram OTP send failed: {e}")
    else:
        print(f"⚠️ Telegram not configured. Resolve in Dashboard for OTP: {service_name}")
        
    last_update = _get_last_update_id()
    
    while time.time() < deadline:
        # 1. Check dashboard queue
        try:
            ans = q.get(timeout=2)
            log_help_resolved(ans, int(time.time()-sent_time))
            unregister_help(req_id)
            return ans
        except queue.Empty:
            pass
            
        # 2. Check Telegram
        if TG and TELEGRAM_CHAT_ID:
            try:
                updates = requests.get(f"{TG}/getUpdates",
                    params={"offset": last_update + 1, "timeout": 2}).json()
                for upd in updates.get("result", []):
                    last_update = upd["update_id"]
                    text = upd.get("message", {}).get("text", "")
                    if text:
                        import re
                        digits = re.findall(r'\b\d{4,8}\b', text)
                        if digits:
                            log_help_resolved(digits[0], int(time.time()-sent_time))
                            unregister_help(req_id)
                            return digits[0]
            except Exception as e:
                print(f"Telegram polling: {e}")
        time.sleep(1)
        
    unregister_help(req_id)
    return None

def confirm_action_visually(action_description):
    """Before risky action: screenshot + ask 'proceed?'"""
    return send_screenshot_to_owner(
        question=f"About to: {action_description}\nLooks right?",
        quick_options=["✅ Yes", "❌ Cancel", "✏️ Wait, I'll guide you"],
        timeout_min=5)

def ask_owner_to_choose(question, region=None, options=None):
    return send_screenshot_to_owner(
        question=question, region=region,
        quick_options=options or ["1","2","3","Skip"], timeout_min=10)