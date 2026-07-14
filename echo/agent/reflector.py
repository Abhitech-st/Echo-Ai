"""Reflector — extracts lessons from completed tasks."""
import json, re
from echo.brain.federation import think
from echo.brain.memory import remember

REFLECTOR_PROMPT = """You are a thoughtful reviewer. Given a completed task and
its execution trace, judge what happened and extract a lesson.

Output STRICT JSON only:
{
  "success": true|false,
  "summary": "one sentence",
  "lesson": "a generalized insight to remember for similar future tasks (or null if nothing notable)",
  "improvements": ["specific things to do better next time"]
}
"""

def reflect(goal, trace, success):
    prompt = f"""{REFLECTOR_PROMPT}

Goal: {goal}
Outcome: {"SUCCESS" if success else "FAILED"}
Trace:
{json.dumps(trace, indent=2)[:3000]}
"""
    raw = think(prompt, task_type="hard")
    m = re.search(r'\{.*\}', raw, re.DOTALL)
    if not m:
        return {"success": success, "summary": "", "lesson": None, "improvements": []}
    try:
        result = json.loads(m.group())
        if result.get("lesson"):
            remember(f"Lesson from '{goal}': {result['lesson']}", kind="lesson")
        return result
    except json.JSONDecodeError:
        return {"success": success, "summary": "", "lesson": None, "improvements": []}