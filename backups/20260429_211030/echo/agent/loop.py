"""The smart agent loop — plan, execute, reflect, learn."""
import json, time, re
from echo.brain.federation import think
from echo.brain.memory import remember, recall
from echo.brain import procedural
from echo.events import (log_thought, log_action, log_task_start, 
                          log_task_end, log_skill_replay, log_skill_saved, log_error)
from echo.agent.tools import TOOLS, DANGEROUS

def parse_json(text):
    m = re.search(r'\{.*\}', text, re.DOTALL)
    return json.loads(m.group()) if m else {}

def smart_agent(goal, force_replan=False):
    log_task_start(goal)
    start = time.time()
    success = False
    trace = []
    
    try:
        # 1. Try matching skill first
        if not force_replan:
            match = procedural.find_match(goal)
            if match:
                r = match["recipe"]
                log_skill_replay(r["name"], r["executions"])
                # (parameter gathering omitted for brevity — see procedural.py docs)
                trace = _replay(r)
                success = all(t.get("success", True) for t in trace)
                procedural.update_stats(r, success, time.time()-start)
                return trace
        
        # 2. Fresh planning
        past = recall(f"task similar to: {goal}", n=3)
        ctx = "Past lessons:\n" + "\n".join(past) if past else ""
        plan_resp = think(f"{ctx}\n\nGoal: {goal}\n\nReturn JSON {{\"plan\":[...steps]}}", task_type="hard")
        plan = parse_json(plan_resp).get("plan", [])
        
        # 3. Execute step by step
        for step in plan[:15]:
            log_thought(f"Step: {step}")
            decision = parse_json(think(
                f"Step: {step}\nTools: {list(TOOLS.keys())}\n"
                f"Return JSON {{\"tool\":..,\"args\":[..]}}",
                task_type="trivial"
            ))
            tool = decision.get("tool")
            args = decision.get("args", [])
            if tool not in TOOLS:
                continue
            
            try:
                t0 = time.time()
                result = TOOLS[tool](*args)
                log_action(tool, args, result)
                trace.append({"tool": tool, "args": args, "result": str(result)[:300],
                              "duration_sec": time.time()-t0, "success": True})
            except Exception as e:
                log_error(f"tool.{tool}", str(e))
                trace.append({"tool": tool, "args": args, "error": str(e), "success": False})
                break
        
        success = bool(trace) and all(t.get("success") for t in trace)
        
        # 4. Reflect & save as skill
        if success:
            recipe = procedural.trace_to_recipe(goal, trace)
            procedural.save(recipe)
            log_skill_saved(recipe["name"])
            remember(f"Successfully did: {goal}", kind="episode")
        else:
            remember(f"Tried but failed: {goal}", kind="lesson")
    
    finally:
        log_task_end(success, time.time()-start)
    
    return trace

def _replay(recipe, params=None):
    """Replay a recipe — see procedural.py for full version."""
    params = params or {}
    out = []
    for step in recipe["steps"]:
        action = step["action"]
        args = [params.get(a[1:-1], a) if isinstance(a,str) and a.startswith("{") else a
                for a in step["args"]]
        try:
            t0 = time.time()
            r = TOOLS[action](*args)
            log_action(action, args, r)
            out.append({"tool": action, "args": args, "result": str(r)[:300],
                        "duration_sec": time.time()-t0, "success": True})
        except Exception as e:
            log_error(f"replay.{action}", str(e))
            out.append({"tool": action, "args": args, "error": str(e), "success": False})
            break
    return out
