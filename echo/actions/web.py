"""Web automation via Playwright (for sites no API serves)."""
from playwright.sync_api import sync_playwright
from echo.config import SCREENSHOT_DIR
import time, uuid, threading

_local = threading.local()

def _ensure_browser():
    if not getattr(_local, "browser", None):
        p = sync_playwright().start()
        _local.playwright = p
        _local.browser = p.chromium.launch(headless=False)
        _local.context = _local.browser.new_context()
        _local.page = _local.context.new_page()
    return _local.page

def browse(url, wait_for=None, timeout=15000):
    """Navigate to a URL, optionally wait for a selector."""
def browse(url, wait_for=None, timeout=15000):
    """Navigate to a URL, optionally wait for a selector."""
    try:
        timeout = int(timeout)
    except (ValueError, TypeError):
        timeout = 15000
    page = _ensure_browser()
    page.goto(url, timeout=timeout)
    if wait_for:
        try:
            page.wait_for_selector(wait_for, timeout=timeout)
        except Exception:
            pass
    return f"Loaded {url}"

def get_page_text(max_chars=4000):
    try:
        max_chars = int(max_chars)
    except (ValueError, TypeError):
        max_chars = 4000
    page = _ensure_browser()
    text = page.inner_text("body")
    return text[:max_chars]

def click_selector(selector):
    page = _ensure_browser()
    page.click(selector)
    return f"Clicked {selector}"

def fill_field(selector, value):
    page = _ensure_browser()
    page.fill(selector, value)
    return f"Filled {selector}"

def screenshot_page(name=None):
    page = _ensure_browser()
    name = name or f"web_{uuid.uuid4().hex[:8]}.png"
    path = SCREENSHOT_DIR / name
    page.screenshot(path=str(path), full_page=True)
    return str(path)

def web_search(query, num_results=5):
    """Playwright-based search to bypass anti-bot blocks on requests."""
    try:
        num_results = int(num_results)
    except (ValueError, TypeError):
        num_results = 5
    page = _ensure_browser()
    page.goto(f"https://html.duckduckgo.com/html/?q={query}", timeout=10000)
    
    # Wait for result elements
    try:
        page.wait_for_selector(".result", timeout=5000)
    except Exception:
        pass
        
    content = page.content()
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(content, "html.parser")
    results = []
    for res in soup.select(".result")[:num_results]:
        title = res.select_one(".result__title")
        snip  = res.select_one(".result__snippet")
        link  = res.select_one(".result__url")
        if title and snip:
            results.append({
                "title": title.get_text(strip=True),
                "snippet": snip.get_text(strip=True),
                "url": link.get_text(strip=True) if link else ""
            })
    return results

def close_browser():
    browser = getattr(_local, "browser", None)
    if browser:
        try:
            browser.close()
        except Exception:
            pass
        _local.browser = None
        
    playwright = getattr(_local, "playwright", None)
    if playwright:
        try:
            playwright.stop()
        except Exception:
            pass
        _local.playwright = None
        
    _local.context = None
    _local.page = None