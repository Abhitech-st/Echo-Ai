"""Ask the internet — Reddit, Stack Overflow, web search."""
import requests, os
from bs4 import BeautifulSoup
from echo.config import REDDIT
from echo.events import log_help_request

def search_existing_answer(question):
    """Before asking, check if someone already answered."""
    try:
        r = requests.get("https://duckduckgo.com/html/",
            params={"q": f"{question} site:stackoverflow.com OR site:reddit.com"},
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")
        results = []
        for res in soup.select(".result")[:3]:
            t = res.select_one(".result__title")
            s = res.select_one(".result__snippet")
            l = res.select_one(".result__url")
            if t and s:
                results.append({
                    "title": t.get_text(strip=True),
                    "snippet": s.get_text(strip=True),
                    "url": l.get_text(strip=True) if l else ""
                })
        return results
    except Exception as e:
        return [{"error": str(e)}]

def ask_reddit(subreddit, title, body):
    """Post a question to a subreddit."""
    if not REDDIT.get("client_id"):
        return {"error": "Reddit not configured (see .env.example)"}
    try:
        import praw
        r = praw.Reddit(**REDDIT)
        sub = r.subreddit(subreddit)
        submission = sub.submit(title[:300], selftext=body)
        log_help_request(kind="reddit", question=title)
        return {"url": submission.url, "id": submission.id}
    except Exception as e:
        return {"error": str(e)}

def check_reddit_replies(post_id):
    if not REDDIT.get("client_id"):
        return []
    try:
        import praw
        r = praw.Reddit(**REDDIT)
        s = r.submission(id=post_id)
        s.comments.replace_more(limit=0)
        return [{"author": str(c.author), "text": c.body, "score": c.score}
                for c in s.comments[:10]]
    except Exception as e:
        return [{"error": str(e)}]

def ask_stackoverflow(question, tags=None):
    """Stub — Stack Exchange API write needs OAuth.
       For now, returns the URL to manually post."""
    log_help_request(kind="stackoverflow", question=question)
    import urllib.parse
    base = "https://stackoverflow.com/questions/ask?"
    params = {"title": question[:150]}
    if tags: params["tags"] = ",".join(tags[:5])
    return {"manual_post_url": base + urllib.parse.urlencode(params),
            "note": "Stack Overflow API write requires OAuth. Click URL to post manually."}

def format_question_for_humans(raw_question, what_tried=""):
    """Make questions well-formed (high-quality questions get answers)."""
    return f"""**What I'm trying to do:**
{raw_question}

**What I've tried:**
{what_tried or "- Asked AI models, they couldn't help conclusively"}

**Environment:**
- OS: {os.name}
- Python: {os.sys.version.split()[0]}

Any pointers appreciated!"""