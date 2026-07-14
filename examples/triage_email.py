"""
Example: have Echo triage your inbox.

Prerequisites:
- Gmail OAuth set up (see docs/SETUP.md)
- credentials.json in repo root

Run:
    python examples/triage_email.py
"""
import sys
from pathlib import Path

# Make sure we can import echo from anywhere
sys.path.insert(0, str(Path(__file__).parent.parent))

from echo.agent.loop import smart_agent

# Run the triage
smart_agent(
    "Read my unread emails. Archive newsletters and promotional emails. "
    "Draft replies for anything that looks urgent or personal. "
    "At the end, give me a summary of what you did."
)