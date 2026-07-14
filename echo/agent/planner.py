"""Planner — turns a goal into concrete steps."""
import json, re
from echo.brain.federation import think
from echo.brain.memory import recall

PLANNER_PROMPT = """You are a careful task planner. Given a goal, output 
a numbered plan of CONCRETE steps. Each step should map to ONE tool call.
Be specific (exact text, app names, URLs, etc).

Available tool categories:
- App control: open_app, focus_window, click, click_on, type_text, hotkey
- Vision: screenshot, see, find_element, read_screen
- Email: list_emails, read_email, send_email, reply, archive
- Web: browse, web_search, get_page_text
- Humans: ask_owner, solve_captcha, request_otp, confirm_visually
- Memory: remember, recall
- Chat: chat
- OS / Files: write_file, read_file, run_command

IMPORTANT RULES:
- Past memories/lessons are CONTEXT only, NEVER new goals to pursue.
- If the goal asks to remember something, the plan is just ONE step: 'remember(...)'.
- If the goal asks to recall something, the plan is just ONE step: 'recall(...)'.
- Don't ask the user follow-up questions unless the goal cannot proceed without it.
- Aim for the SHORTEST plan that fulfills the goal. 1-2 steps is normal.
- Never add steps about future projects, integrations, or improvements.

Output STRICT JSON only:
{"plan": ["step 1...", "step 2...", ...]}
"""
COMMON_TYPOS = {
    "whether": "weather",
    "whither": "weather",
    "fav": "favorite",
    "favourite": "favorite",
    "msg": "message",
    "pic": "picture",
    "img": "image",
    "scren": "screen",
    "captch": "captcha",
    "otps": "otp",
    "emils": "emails",
    "eml": "email",
}

TARGET_VOCAB = {
    "weather", "favorite", "message", "picture", "screen", "captcha", 
    "email", "emails", "passport", "whatsapp", "browser", "browse", "dashboard", 
    "google", "gmail", "phone", "date", "search", "hands", "eyes", 
    "owner", "otp", "confirm", "visual", "remember", "recall", "chat", 
    "solve", "scroll", "click", "type", "press", "hotkey", "open", 
    "focus", "window", "read", "screenshot", "which", "what", "mode", 
    "love", "like", "how", "where", "who", "show", "check", "today",
    "write_file", "read_file", "run_command", "write", "command", "run"
}

def levenshtein_distance(s1, s2):
    if len(s1) > len(s2):
        s1, s2 = s2, s1
    distances = range(len(s1) + 1)
    for i2, c2 in enumerate(s2):
        distances_ = [i2+1]
        for i1, c1 in enumerate(s1):
            if c1 == c2:
                distances_.append(distances[i1])
            else:
                distances_.append(1 + min((distances[i1], distances[i1 + 1], distances_[-1])))
        distances = distances_
    return distances[-1]

def preprocess_goal(goal: str) -> str:
    """Preprocess the user's goal by correcting common typos, normalising abbreviations,
    and performing spell checking against Echo's system vocabulary."""
    if not goal:
        return ""
    
    words = goal.strip().split()
    corrected_words = []
    
    for word in words:
        clean_word = word.lower().strip(".,?!;:()\"'")
        if not clean_word:
            corrected_words.append(word)
            continue
            
        if clean_word in COMMON_TYPOS:
            corrected_words.append(COMMON_TYPOS[clean_word])
            continue
            
        best_match = None
        min_dist = 3
        
        if len(clean_word) > 3:
            for vocab in TARGET_VOCAB:
                max_allowed_dist = 2 if len(clean_word) > 5 else 1
                dist = levenshtein_distance(clean_word, vocab)
                if dist <= max_allowed_dist and dist < min_dist:
                    min_dist = dist
                    best_match = vocab
        
        if best_match:
            corrected_words.append(best_match)
        else:
            corrected_words.append(word)
            
    return " ".join(corrected_words)

def make_plan(goal, max_steps=15):
    goal = preprocess_goal(goal)
    past = recall(f"task similar to: {goal}", n=3)
    facts = recall(goal, n=5)
    
    context = ""
    if past:
        context += "Lessons from past similar tasks:\n" + "\n".join(f"- {p}" for p in past) + "\n\n"
    if facts:
        # Filter memories that might contain user facts
        context += "Relevant context/facts about the user:\n" + "\n".join(f"- {f}" for f in facts if "user fact" in f.lower() or "my" in f.lower() or "is" in f.lower()) + "\n\n"
    
    prompt = f"{PLANNER_PROMPT}\n\n{context}Goal: {goal}\nMax steps: {max_steps}"
    raw = think(prompt, task_type="hard")
    
    m = re.search(r'\{.*\}', raw, re.DOTALL)
    if not m: return []
    try:
        return json.loads(m.group()).get("plan", [])[:max_steps]
    except json.JSONDecodeError:
        return []

def replan(goal, original_plan, failed_step, observation):
    goal = preprocess_goal(goal)
    prompt = f"""{PLANNER_PROMPT}

Original goal: {goal}
Original plan: {original_plan}
Failed at step: {failed_step}
What happened: {observation}

Make a NEW plan that works around the failure."""
    raw = think(prompt, task_type="hard")
    m = re.search(r'\{.*\}', raw, re.DOTALL)
    if not m: return original_plan
    try:
        return json.loads(m.group()).get("plan", original_plan)
    except json.JSONDecodeError:
        return original_plan