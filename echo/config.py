"""Central config — read once, used everywhere."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Optimize CPU execution: restrict multi-threading libraries to single-thread execution
# to prevent CPU context-switching overhead and CPU thrashing on non-GPU/CPU-only machines.
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

HF_TOKEN = os.getenv("HF_TOKEN")
if HF_TOKEN:
    os.environ["HUGGING_FACE_HUB_TOKEN"] = HF_TOKEN  # ← what HF actually checks
    os.environ["HF_TOKEN"] = HF_TOKEN                # ← also set this for newer libs

# Paths are computed dynamically to allow test environment isolation (via ECHO_DATA_DIR env var)
def __getattr__(name):
    if name in {"DATA_DIR", "MEMORY_DIR", "SKILLS_DIR", "CACHE_DIR", "SCREENSHOT_DIR"}:
        data_dir = Path(os.getenv("ECHO_DATA_DIR", "./data"))
        if name == "DATA_DIR":
            return data_dir
        
        subdirs = {
            "MEMORY_DIR": "memory",
            "SKILLS_DIR": "skills",
            "CACHE_DIR": "cache",
            "SCREENSHOT_DIR": "screenshots"
        }
        target_dir = data_dir / subdirs[name]
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir
    raise AttributeError(f"module {__name__} has no attribute {name}")

# API keys
GEMINI_API_KEY     = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY       = os.getenv("GROQ_API_KEY")
ANTHROPIC_API_KEY  = os.getenv("ANTHROPIC_API_KEY")
OLLAMA_HOST        = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")

# Reddit
REDDIT = {
    "client_id":     os.getenv("REDDIT_CLIENT_ID"),
    "client_secret": os.getenv("REDDIT_SECRET"),
    "username":      os.getenv("REDDIT_USER"),
    "password":      os.getenv("REDDIT_PASS"),
    "user_agent":    "EchoAgent/1.0",
}

# Settings
APPROVAL_REQUIRED = os.getenv("ECHO_APPROVAL_REQUIRED", "true").lower() == "true"
RECORD_SKILLS     = os.getenv("ECHO_RECORD_SKILLS", "true").lower() == "true"
MAX_TASK_ITERS    = int(os.getenv("ECHO_MAX_TASK_ITERS", 15))
DASHBOARD_PORT    = int(os.getenv("ECHO_DASHBOARD_PORT", 8765))

# Tools considered dangerous (need approval if APPROVAL_REQUIRED)
DANGEROUS_TOOLS = {
    "send_email", "reply", "type_text",   # could send wrong info
    "click", "click_on", "hotkey",        # could click wrong thing
    "run_code", "write_file",             # could damage filesystem
    "call_api",                           # could spend money
}