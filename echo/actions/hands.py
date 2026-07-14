"""OS-level control: mouse, keyboard, apps, windows."""
import pyautogui, pygetwindow as gw, pyperclip
import subprocess, time, platform, os

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3

# ============ APPS / WINDOWS ============
def open_app(name):
    sys = platform.system()
    try:
        if sys == "Windows":
            try:
                os.startfile(name)
            except Exception:
                os.system(f'start "" "{name}"')
        elif sys == "Darwin":
            subprocess.run(["open", "-a", name])
        else:
            subprocess.Popen([name.lower()])
        time.sleep(1.5)
        return f"Opened {name}"
    except Exception as e:
        return f"Couldn't open {name}: {e}"

def focus_window(title_part):
    wins = [w for w in gw.getAllWindows() if title_part.lower() in w.title.lower()]
    if not wins:
        return f"No window matching '{title_part}'"
    try:
        w = wins[0]
        if hasattr(w, "isMinimized") and w.isMinimized:
            w.restore()
        elif hasattr(w, "minimized") and w.minimized:
            w.restore()
        w.activate()
        return f"Focused: {w.title}"
    except Exception as e:
        try:
            wins[0].restore()
            wins[0].activate()
            return f"Focused (restored): {wins[0].title}"
        except Exception as e2:
            return f"Couldn't focus: {e2}"

def list_windows():
    try:
        return [w.title for w in gw.getAllWindows() if w.title.strip()]
    except Exception:
        return []

def close_window(title_part):
    wins = [w for w in gw.getAllWindows() if title_part.lower() in w.title.lower()]
    if not wins:
        return "No matching window"
    try:
        wins[0].close()
        return f"Closed {wins[0].title}"
    except Exception as e:
        return f"Failed to close window: {e}"

# ============ MOUSE ============
def click(x, y, button="left", double=False):
    try:
        x, y = int(float(x)), int(float(y))
        if double:
            pyautogui.doubleClick(x, y)
        else:
            pyautogui.click(x, y, button=button)
        return f"Clicked ({x},{y})"
    except Exception as e:
        return f"Failed to click ({x},{y}): {e}"

def click_on(description):
    """Visually find and click an element by description."""
    try:
        from echo.senses.eyes import find_element
        loc = find_element(description)
        if loc.get("found"):
            x, y = loc["x"], loc["y"]
            try:
                x, y = int(float(x)), int(float(y))
            except (ValueError, TypeError):
                pass
            pyautogui.click(x, y)
            return f"Clicked '{description}' at ({x},{y})"
        return f"Couldn't find '{description}': {loc.get('note', 'not found')}"
    except Exception as e:
        return f"Failed to click on '{description}': {e}"

def move_to(x, y):
    try:
        x, y = int(float(x)), int(float(y))
        pyautogui.moveTo(x, y, duration=0.4)
        return f"Moved to ({x},{y})"
    except Exception as e:
        return f"Failed to move to ({x},{y}): {e}"

def scroll(amount):
    try:
        amount = int(float(amount))
        pyautogui.scroll(amount)
        return f"Scrolled {amount}"
    except Exception as e:
        return f"Failed to scroll {amount}: {e}"

def drag(x1, y1, x2, y2):
    try:
        x1, y1 = int(float(x1)), int(float(y1))
        x2, y2 = int(float(x2)), int(float(y2))
        pyautogui.moveTo(x1, y1)
        pyautogui.dragTo(x2, y2, duration=0.6, button='left')
        return f"Dragged ({x1},{y1})→({x2},{y2})"
    except Exception as e:
        return f"Failed to drag from ({x1},{y1}) to ({x2},{y2}): {e}"

# ============ KEYBOARD ============
def type_text(text, interval=0.02):
    """Use clipboard for unicode safety."""
    try:
        pyperclip.copy(text)
        time.sleep(0.1)
        mod = "cmd" if platform.system() == "Darwin" else "ctrl"
        pyautogui.hotkey(mod, "v")
        time.sleep(0.1)
        return f"Typed {len(text)} chars"
    except Exception:
        try:
            pyautogui.typewrite(text, interval=interval)
            return f"Typed {len(text)} chars (fallback)"
        except Exception as e:
            return f"Failed to type text: {e}"

def press(key):
    try:
        pyautogui.press(key)
        return f"Pressed {key}"
    except Exception as e:
        return f"Failed to press {key}: {e}"

def hotkey(*keys):
    try:
        pyautogui.hotkey(*keys)
        return f"Hotkey {'+'.join(keys)}"
    except Exception as e:
        return f"Failed hotkey {'+'.join(keys)}: {e}"

# ============ INFO ============
def screen_size():
    try:
        w, h = pyautogui.size()
        return {"width": w, "height": h}
    except Exception as e:
        return {"width": 1920, "height": 1080, "error": str(e)}

def mouse_position():
    try:
        p = pyautogui.position()
        return {"x": p.x, "y": p.y}
    except Exception as e:
        return {"x": 0, "y": 0, "error": str(e)}