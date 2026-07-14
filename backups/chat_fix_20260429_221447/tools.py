"""Unified tool registry — single source of truth for what Echo can do."""
from echo.actions.hands import (open_app, focus_window, click, click_on,
                                  type_text, press, hotkey, scroll)
from echo.senses.eyes import (screenshot, see, find_element, read_screen)
from echo.actions.mail import (list_emails, read_email, send_email,
                                 reply, archive)
from echo.humans.owner import ask_owner
from echo.humans.visual_help import (solve_captcha, request_otp_from_owner,
                                       send_screenshot_to_owner,
                                       confirm_action_visually)
from echo.brain.memory import remember, recall

TOOLS = {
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
    # Humans
    "ask_owner": ask_owner,
    "solve_captcha": solve_captcha,
    "request_otp": request_otp_from_owner,
    "send_screenshot_to_owner": send_screenshot_to_owner,
    "confirm_visually": confirm_action_visually,
    # Memory
    "remember": remember, "recall": recall,
}

DANGEROUS = {"send_email","reply","click","click_on","type_text","hotkey","press"}
