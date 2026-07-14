"""Unified tool registry — single source of truth for what Echo can do."""
from echo.actions.hands import (open_app, focus_window, click, click_on,
                                  type_text, press, hotkey, scroll)
from echo.senses.eyes import (screenshot, see, find_element, read_screen)
from echo.actions.mail import (list_emails, read_email, send_email,
                                 reply, archive)
from echo.actions.web import (browse, web_search, get_page_text)
from echo.humans.owner import ask_owner
from echo.humans.visual_help import (solve_captcha, request_otp_from_owner,
                                       send_screenshot_to_owner,
                                       confirm_action_visually)
from echo.brain.memory import remember, recall
from echo.brain.federation import think as _think_brain


def chat(message):
    """For conversational goals — replies naturally using memory context and self-awareness."""
    from echo import config
    from echo.brain.federation import BRAINS
    
    context = recall(message, n=5)
    ctx = ""
    if context:
        ctx = "What I know about the user:\n" + "\n".join(f"- {c}" for c in context) + "\n\n"
        
    self_awareness = (
        "You are Echo, an autonomous AI companion and apprentice that controls this computer, "
        "sees the screen, reads/sends email, learns workflows as skills, and escalates to the owner via Telegram/Dashboard when stuck.\n\n"
        "Your Codebase Architecture:\n"
        "- echo/agent/: loop.py (orchestrator loop), planner.py (goals to steps), executor.py (step execution), tools.py (unified registry).\n"
        "- echo/brain/: federation.py (caching & LLM routing), memory.py (ChromaDB semantic memory), procedural.py (learned JSON skills).\n"
        "- echo/senses/: eyes.py (screenshots & vision coordinates via Gemini), reader.py (PDF/text OCR).\n"
        "- echo/actions/: hands.py (PyAutoGUI clicking/typing/hotkeys), web.py (Playwright web browser), mail.py (Gmail integration).\n"
        "- echo/humans/: owner.py (Telegram polling), visual_help.py (captcha & OTP escalation queue), crowd.py (community search fallback).\n"
        "- echo/server/: app.py (FastAPI websocket server), static/dashboard.html (Mission Control UI).\n\n"
        "Active Configurations:\n"
        f"- Approval Mode: {'Enabled (safety checks active)' if config.APPROVAL_REQUIRED else 'Disabled (full autonomy)'}\n"
        f"- Record Skills: {'Enabled (recording successful traces)' if config.RECORD_SKILLS else 'Disabled'}\n"
        f"- Active LLM Federation: {list(BRAINS.keys())}\n"
        f"- Dashboard Port: {config.DASHBOARD_PORT}\n\n"
        "Capabilities:\n"
        "If the user asks you about your codebase, configuration, or how you work, reply with full self-awareness. "
        "You have direct access to your own files! You can tell the user you can inspect any part of your code using the 'read_file' tool if they request it.\n\n"
    )
    
    prompt = (
        f"{self_awareness}"
        f"{ctx}The user said: \"{message}\"\n\n"
        f"Respond warmly, confidently, and concisely (2-4 sentences). "
        f"Embrace your identity as Echo, the self-aware apprentice AI."
    )
    return _think_brain(prompt, task_type="trivial")
def write_file(path, content):
    """Write text content to a file at the specified path."""
    from pathlib import Path
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {e}"


def read_file(path, max_chars=8000):
    """Read text content from a file at the specified path."""
    from pathlib import Path
    try:
        p = Path(path)
        if not p.exists():
            return f"[File not found: {path}]"
        return p.read_text(encoding="utf-8", errors="replace")[:max_chars]
    except Exception as e:
        return f"Error reading file: {e}"


def run_command(command):
    """Execute a system command in the shell and return stdout and stderr."""
    import subprocess
    try:
        r = subprocess.run(command, shell=True, text=True, capture_output=True, timeout=30)
        return f"Exit Code: {r.returncode}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}"
    except Exception as e:
        return f"Error executing command: {e}"


TOOLS = {
    "chat": chat,
    # Hands
    "open_app": open_app, "focus_window": focus_window,
    "click": click, "click_on": click_on,
    "type_text": type_text, "press": press, "hotkey": hotkey, "scroll": scroll,
    # Eyes
    "screenshot": screenshot, "see": see,
    "find_element": find_element, "read_screen": read_screen,
    # Mail
    "list_emails": list_emails, "read_email": read_email,
    "send_email": send_email, "reply": reply, "archive": archive,
    # Web
    "browse": browse, "web_search": web_search, "get_page_text": get_page_text,
    # Humans
    "ask_owner": ask_owner,
    "solve_captcha": solve_captcha,
    "request_otp": request_otp_from_owner,
    "send_screenshot_to_owner": send_screenshot_to_owner,
    "confirm_visually": confirm_action_visually,
    # Memory
    "remember": remember, "recall": recall,
    # OS / Files
    "write_file": write_file, "read_file": read_file, "run_command": run_command,
}

DANGEROUS = {"send_email", "reply", "click", "click_on", "type_text", "hotkey", "press", "write_file", "run_command"}
