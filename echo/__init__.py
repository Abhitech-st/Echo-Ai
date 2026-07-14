"""Echo — autonomous AI companion."""
__version__ = "0.1.0"

# Inherit project soul on first run
import os
from pathlib import Path

_LEGACY_FLAG = Path("data/memory/legacy/.loaded")
_LEGACY_LOADER = Path("data/memory/legacy/loader.py")

if _LEGACY_LOADER.exists() and not _LEGACY_FLAG.exists():
    try:
        from data.memory.legacy.loader import load_legacy_into_memory
        load_legacy_into_memory()
        _LEGACY_FLAG.write_text("loaded")
    except Exception as e:
        print(f"⚠️  Could not load legacy memory: {e}")