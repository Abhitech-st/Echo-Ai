"""Executor — picks the right tool for each step."""
import json, re
from echo.brain.federation import think

EXECUTOR_PROMPT = """You are a precise tool executor. Given a step and the
list of available tools, choose ONE tool and its exact arguments.


Decide also what to do AFTER observing the result:
- CONTINUE: success, move to next step
- RETRY: failed, try same step with different args
- REPLAN: this approach won't work, need new plan
- DONE: goal is achieved, stop now
- ASK: I'm uncertain, ask the owner

Output STRICT JSON only:
{"thought": "...", "tool": "tool_name", "args": [...], "next": "CONTINUE|RETRY|REPLAN|DONE|ASK"}
"""

def decide_action(step, available_tools, recent_trace=None, goal=""):
    trace_str = json.dumps(recent_trace[-3:], indent=2) if recent_trace else "(none)"
    prompt = f"""{EXECUTOR_PROMPT}

Goal: {goal}
Current step: {step}
Available tools: {available_tools}
Recent trace: {trace_str}
"""
    raw = think(prompt, task_type="trivial")
    m = re.search(r'\{.*\}', raw, re.DOTALL)
    if not m: return {"tool": None, "next": "ASK"}
    try:
        return json.loads(m.group())
    except json.JSONDecodeError:
        return {"tool": None, "next": "ASK"}
        
