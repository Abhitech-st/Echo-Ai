"""Procedural memory — Echo learns workflows."""
import json, time, datetime, re
from pathlib import Path
from echo.config import SKILLS_DIR

def _slug(t):
    return re.sub(r'[^a-z0-9_]', '', t.lower().replace(' ', '_'))[:40]

def detect_param(v):
    s = str(v)
    if re.fullmatch(r'\d{10}', s):           return "phone"
    if re.fullmatch(r'[\w.-]+@[\w.-]+', s):  return "email"
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):return "date"
    if re.fullmatch(r'\d{12}', s):           return "aadhaar"
    if re.fullmatch(r'[A-Z]{5}\d{4}[A-Z]', s): return "pan"
    if re.match(r'https?://[^\s]+', s):      return "url"
    return None

def trace_to_recipe(goal, trace):
    """Convert successful trace to reusable recipe."""
    steps, params = [], set()
    for e in trace:
        args_data = e.get("args", [])
        if isinstance(args_data, dict):
            new_args = {}
            for k, v in args_data.items():
                p = detect_param(v)
                if p:
                    params.add(p)
                    new_args[k] = f"{{{p}}}"
                else:
                    new_args[k] = v
        else:
            new_args = []
            iterable_args = args_data if isinstance(args_data, (list, tuple)) else [args_data] if args_data is not None else []
            for a in iterable_args:
                p = detect_param(a)
                if p:
                    params.add(p)
                    new_args.append(f"{{{p}}}")
                else:
                    new_args.append(a)
        steps.append({
            "action": e["tool"], "args": new_args,
            "asks_owner": e["tool"] in {"solve_captcha","request_otp","confirm_visually","ask_owner_to_choose"}
        })
    return {
        "id": _slug(goal) + "_v1",
        "name": goal,
        "trigger_phrases": [goal.lower()],
        "parameters": sorted(params),
        "steps": steps,
        "executions": 1, "success_rate": 1.0,
        "avg_duration_sec": sum(e.get("duration_sec",1) for e in trace),
        "last_run": datetime.datetime.now().isoformat(),
        "version": 1,
        "history": [{"ran": datetime.datetime.now().isoformat(),
                     "success": True,
                     "duration": sum(e.get("duration_sec",1) for e in trace)}]
    }

def save(recipe):
    p = SKILLS_DIR / f"{recipe['id']}.json"
    p.write_text(json.dumps(recipe, indent=2))
    return p

def load(recipe_id):
    p = SKILLS_DIR / f"{recipe_id}.json"
    return json.loads(p.read_text()) if p.exists() else None

def list_all():
    return [json.loads(p.read_text()) for p in SKILLS_DIR.glob("*.json")]
_encoder = None  # module-level cache
def _get_encoder():
    global _encoder
    if _encoder is None:
        try:
            import torch
            torch.set_num_threads(1)
            try:
                torch.set_num_interop_threads(1)
            except RuntimeError:
                pass
        except Exception:
            pass
        from sentence_transformers import SentenceTransformer
        _encoder = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    return _encoder

def find_match(goal, threshold=0.7):
    from sentence_transformers import SentenceTransformer, util
    enc = _get_encoder()
    recipes = list_all()
    if not recipes: return None
    g = enc.encode(goal, convert_to_tensor=True)
    best, score = None, 0
    for r in recipes:
        for trig in r["trigger_phrases"]:
            s = util.cos_sim(g, enc.encode(trig, convert_to_tensor=True)).item()
            if s > score: best, score = r, s
    return {"recipe": best, "confidence": score} if score >= threshold else None

def update_stats(recipe, success, duration):
    recipe["executions"] += 1
    recipe["history"].append({
        "ran": datetime.datetime.now().isoformat(),
        "success": success, "duration": duration
    })
    succ = sum(1 for h in recipe["history"] if h["success"])
    recipe["success_rate"]    = succ / len(recipe["history"])
    recipe["avg_duration_sec"]= sum(h["duration"] for h in recipe["history"]) / len(recipe["history"])
    recipe["last_run"]        = datetime.datetime.now().isoformat()
    save(recipe)