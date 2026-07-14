"""Vision: take screenshots, see screens, find UI elements."""
import pyautogui, json, re
from PIL import Image
from echo.config import SCREENSHOT_DIR
from echo.brain.federation import think

def screenshot(region=None, save_name=None):
    """Capture screen (or region: x,y,w,h)."""
    img = pyautogui.screenshot(region=region)
    name = save_name or "last_screen.png"
    path = SCREENSHOT_DIR / name
    img.save(path)
    return str(path)

def screenshot_window(title_part):
    import pygetwindow as gw
    wins = [w for w in gw.getAllWindows() if title_part.lower() in w.title.lower()]
    if not wins: return None
    w = wins[0]
    return screenshot(region=(w.left, w.top, w.width, w.height))

def see(image_path, question="What do you see?"):
    """Ask vision model about an image."""
    img = Image.open(image_path)
    return think(question, images=[img], task_type="vision")

def find_element(description, image_path=None):
    """Locate UI element by natural-language description.
       Returns {found, x, y, confidence, note}"""
    if not image_path:
        image_path = screenshot()
    img = Image.open(image_path)
    w, h = img.size
    prompt = f"""Look at this screenshot ({w}x{h} pixels).
Find: "{description}"
Reply ONLY with JSON: {{"found": true/false, "x": <center_x>, "y": <center_y>, "confidence": "high|med|low", "note": "..."}}
Coordinates in pixels from top-left."""
    raw = think(prompt, images=[img], task_type="vision")
    m = re.search(r'\{.*\}', raw, re.DOTALL)
    if m:
        try: return json.loads(m.group())
        except json.JSONDecodeError: pass
    return {"found": False, "note": "Could not parse vision response"}

def read_screen():
    """OCR-style: get all visible text."""
    path = screenshot()
    return see(path, "Transcribe ALL visible text on this screen, preserving layout.")

def compare_screens(path1, path2):
    """Use vision to detect changes between two screenshots."""
    img1, img2 = Image.open(path1), Image.open(path2)
    return think("Compare these two screenshots. What changed?",
                 images=[img1, img2], task_type="vision")