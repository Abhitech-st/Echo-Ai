"""The smart agent loop — plan, execute, reflect, learn."""
import json, time, re
from echo.brain.federation import think
from echo.brain.memory import remember, recall
from echo.brain import procedural
from echo.events import (log_thought, log_action, log_task_start, 
                          log_task_end, log_skill_replay, log_skill_saved, log_error)
from echo.agent.tools import TOOLS, DANGEROUS
from echo.agent.planner import make_plan, preprocess_goal
from echo.config import APPROVAL_REQUIRED, RECORD_SKILLS

def parse_json(text):
    m = re.search(r'\{.*\}', text, re.DOTALL)
    if not m:
        return {}
    s = m.group()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        try:
            import ast
            val = ast.literal_eval(s)
            if isinstance(val, dict):
                return val
        except Exception:
            pass
        try:
            return json.loads(s.replace("'", '"'))
        except Exception:
            pass
    return {}

def extract_param_from_text(param_name, text):
    patterns = {
        "phone": r'\b\d{10}\b',
        "email": r'\b[\w.-]+@[\w.-]+\b',
        "date": r'\b\d{4}-\d{2}-\d{2}\b',
        "aadhaar": r'\b\d{12}\b',
        "pan": r'\b[A-Z]{5}\d{4}[A-Z]\b',
        "url": r'https?://[^\s]+'
    }
    pattern = patterns.get(param_name)
    if pattern:
        m = re.search(pattern, text)
        if m:
            return m.group(0)
    return None

def gather_parameters(parameter_names, goal):
    params = {}
    from echo.humans.owner import ask_owner
    for param in parameter_names:
        # Check current goal first!
        val = extract_param_from_text(param, goal)
        if not val:
            memories = recall(f"my {param}", n=5)
            for mem in memories:
                val = extract_param_from_text(param, mem)
                if val:
                    break
        if not val:
            val = ask_owner(f"Echo needs your {param} to complete the task: '{goal}'. Please provide it:")
            if val:
                remember(f"my {param} is {val}", kind="fact")
        if val:
            params[param] = val
    return params

# Pausing mechanism
_paused = False

def set_paused(val):
    global _paused
    _paused = val

def check_paused():
    import time
    while _paused:
        time.sleep(0.5)

def smart_agent(goal, force_replan=False):
    goal = preprocess_goal(goal)
    log_task_start(goal)
    start = time.time()
    success = False
    trace = []
    
    try:
        # Check if the goal is a conversational query (chat) rather than a task
        is_chat = False
        g_lower = goal.lower().strip(".,?!")
        greetings = {"hello", "hi", "hey", "hola", "yo", "greetings", "good morning", "good afternoon", "good evening", "howdy", "sup"}
        if g_lower in greetings or (len(g_lower.split()) <= 3 and any(w in g_lower for w in ["how are you", "what's up", "who are you", "help", "who is this", "what is this", "tell me a joke"])):
            is_chat = True
        else:
            try:
                classification = think(
                    f"Analyze this user request: \"{goal}\"\n"
                    f"Is it a conversational message (greeting, chit-chat, simple question) or a task/action (command to do something on the computer, edit files, check email, browse, search, run a command)?\n"
                    f"Reply with exactly one word: 'chat' or 'task'.",
                    task_type="trivial"
                ).strip().lower()
                
                # Robust classification parsing for smaller/conversational local models
                if "task" in classification and "chat" not in classification:
                    is_chat = False
                elif "chat" in classification and "task" not in classification:
                    is_chat = True
                else:
                    words = re.findall(r'\b\w+\b', classification)
                    if words and "chat" in words[0]:
                        is_chat = True
                    else:
                        is_chat = False
                
                # Action-verb override to force task classification
                action_verbs = {"open", "click", "type", "press", "hotkey", "scroll", "see", "read", "send", "reply", "archive", "browse", "search", "write", "run", "make", "create", "find", "show", "check"}
                first_word = goal.lower().strip().split()[0] if goal.strip() else ""
                if first_word in action_verbs:
                    is_chat = False
            except Exception:
                pass
                
        if is_chat:
            log_thought("Detected conversational input. Routing to chat tool directly.")
            try:
                t0 = time.time()
                from echo.agent.tools import chat as chat_tool
                result = chat_tool(goal)
                log_action("chat", [goal], result)
                trace.append({"tool": "chat", "args": [goal], "result": result,
                              "duration_sec": time.time()-t0, "success": True})
                success = True
                from echo.events import log_chat_response
                log_chat_response(goal, result)
            except Exception as e:
                log_error("chat", str(e))
                trace.append({"tool": "chat", "args": [goal], "error": str(e), "success": False})
            
            remember(f"User chatted: '{goal}' | Echo replied: '{result if success else 'failed'}'", kind="episode")
            return trace

        # 1. Try matching skill first
        if not force_replan:
            match = procedural.find_match(goal)
            if match:
                r = match["recipe"]
                log_skill_replay(r["name"], r["executions"])
                # Gather parameters needed for the recipe
                params = gather_parameters(r.get("parameters", []), goal)
                trace = _replay(r, params)
                success = all(t.get("success", True) for t in trace)
                procedural.update_stats(r, success, time.time()-start)
                
                # Direct chat response summarizing the task outcome for replayed skills
                if success and trace:
                    summary_prompt = (
                        f"You have just completed the task: \"{goal}\" by replaying a saved skill.\n"
                        f"Here is the execution trace (steps, tools called, and results):\n"
                        f"{json.dumps(trace, indent=2)}\n\n"
                        f"Provide a friendly, direct summary of the final answer/outcome to the user. "
                        f"If you searched the web or read files, extract and report the specific details found. "
                        f"Keep it concise (2-4 sentences)."
                    )
                    try:
                        summary_reply = think(summary_prompt, task_type="hard")
                        from echo.events import log_chat_response
                        log_chat_response(goal, summary_reply)
                    except Exception as e:
                        print(f"Failed to generate task summary: {e}")
                
                return trace
        
        # 2. Fresh planning
        plan = make_plan(goal)
        if not plan:
            log_thought("No plan generated. Routing to chat tool for conversation.")
            plan = [f"chat({json.dumps(goal)})"]
        
        # 3. Execute step by step
        for step in plan[:15]:
            check_paused()  # Check pause status
            
            # Construct history context so the LLM knows what previous steps returned
            history_context = ""
            if trace:
                history_context = "Previous steps executed in this task:\n"
                for idx, t_item in enumerate(trace):
                    res_str = str(t_item.get("result", t_item.get("error", "")))[:200]
                    history_context += f"- Step {idx+1}: {t_item['tool']}({t_item['args']}) -> {res_str}\n"
                history_context += "\n"
                
            log_thought(f"Step: {step}")
            prompt = (
                f"{history_context}Current Step to execute: {step}\n"
                f"Available Tools: {list(TOOLS.keys())}\n"
                f"Decide which tool and arguments to use to accomplish the current step based on the history.\n"
                f"Return JSON: {{\"tool\": \"tool_name\", \"args\": [arg1, arg2, ...]}}"
            )
            raw_decision = think(prompt, task_type="trivial")
            decision = parse_json(raw_decision)
            tool = decision.get("tool")
            
            if tool not in TOOLS or (tool == "chat" and not is_chat):
                log_thought(f"First-choice brain returned invalid tool/JSON or chat hallucination. Falling back to Gemini.")
                raw_decision = think(prompt, task_type="hard")
                decision = parse_json(raw_decision)
                tool = decision.get("tool")
                
            args = decision.get("args", [])
            if tool not in TOOLS:
                continue
            
            # Check for owner approval if tool is dangerous
            if APPROVAL_REQUIRED and tool in DANGEROUS:
                from echo.humans.owner import ask_owner
                response = ask_owner(f"Echo wants to execute: {tool}({', '.join(map(repr, args))}). Do you approve? (yes/no)")
                if not response or response.strip().lower() not in ("yes", "y", "approve"):
                    log_error(f"tool.{tool}", "Permission denied: Rejected by owner")
                    trace.append({"tool": tool, "args": args, "error": "Permission denied: Rejected by owner", "success": False})
                    break

            try:
                t0 = time.time()
                if isinstance(args, dict):
                    result = TOOLS[tool](**args)
                elif isinstance(args, str):
                    result = TOOLS[tool](args)
                    args = [args]
                elif not isinstance(args, (list, tuple)):
                    result = TOOLS[tool](args)
                    args = [args]
                else:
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
            if RECORD_SKILLS:
                recipe = procedural.trace_to_recipe(goal, trace)
                procedural.save(recipe)
                log_skill_saved(recipe["name"])
            remember(f"Successfully did: {goal}", kind="episode")
            
            # Direct chat response summarizing the task outcome
            if not is_chat and trace:
                summary_prompt = (
                    f"You have just completed the task: \"{goal}\".\n"
                    f"Here is the execution trace (steps, tools called, and results):\n"
                    f"{json.dumps(trace, indent=2)}\n\n"
                    f"Provide a friendly, direct summary of the final answer/outcome to the user. "
                    f"If you searched the web or read files, extract and report the specific details found. "
                    f"Keep it concise (2-4 sentences)."
                )
                try:
                    summary_reply = think(summary_prompt, task_type="hard")
                    from echo.events import log_chat_response
                    log_chat_response(goal, summary_reply)
                except Exception as e:
                    print(f"Failed to generate task summary: {e}")
        else:
            remember(f"Tried but failed: {goal}", kind="lesson")
            if not is_chat:
                from echo.events import log_chat_response
                log_chat_response(goal, "I tried to complete the task but encountered a failure. You can check the Console Live Trace for details.")
    
    finally:
        try:
            from echo.actions.web import close_browser
            close_browser()
        except Exception:
            pass
        log_task_end(success, time.time()-start)
    
    return trace

def _replay(recipe, params=None):
    """Replay a recipe — see procedural.py for full version."""
    params = params or {}
    out = []
    from echo.config import APPROVAL_REQUIRED
    for step in recipe["steps"]:
        check_paused()  # Check pause status
        action = step["action"]
        
        step_args = step.get("args", [])
        if isinstance(step_args, dict):
            args = {}
            for k, a in step_args.items():
                val = a
                if isinstance(a, str):
                    if a.startswith("{") and a.endswith("}"):
                        k_param = a[1:-1]
                        if k_param in params:
                            val = params[k_param]
                    else:
                        for p_key, p_val in params.items():
                            val = val.replace(f"{{{p_key}}}", str(p_val))
                args[k] = val
        else:
            args = []
            iterable_args = step_args if isinstance(step_args, (list, tuple)) else [step_args] if step_args is not None else []
            for a in iterable_args:
                val = a
                if isinstance(a, str):
                    if a.startswith("{") and a.endswith("}"):
                        k_param = a[1:-1]
                        if k_param in params:
                            val = params[k_param]
                    else:
                        for p_key, p_val in params.items():
                            val = val.replace(f"{{{p_key}}}", str(p_val))
                args.append(val)
        
        # Check for owner approval if tool is dangerous
        approval_args = list(args.values()) if isinstance(args, dict) else args
        if APPROVAL_REQUIRED and action in DANGEROUS:
            if recipe.get("trusted", False):
                # Skip approval since skill is marked as trusted
                pass
            else:
                from echo.humans.owner import ask_owner
                response = ask_owner(f"Echo wants to execute: {action}({', '.join(map(repr, approval_args))}). Do you approve? (yes/no)")
                if not response or response.strip().lower() not in ("yes", "y", "approve"):
                    log_error(f"replay.{action}", "Permission denied: Rejected by owner")
                    out.append({"tool": action, "args": args, "error": "Permission denied: Rejected by owner", "success": False})
                    break

        try:
            t0 = time.time()
            if isinstance(args, dict):
                r = TOOLS[action](**args)
            else:
                r = TOOLS[action](*args)
            log_action(action, args, r)
            out.append({"tool": action, "args": args, "result": str(r)[:300],
                        "duration_sec": time.time()-t0, "success": True})
        except Exception as e:
            log_error(f"replay.{action}", str(e))
            out.append({"tool": action, "args": args, "error": str(e), "success": False})
            break
    return out
