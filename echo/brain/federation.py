"""Multi-LLM router — never rate-limited, never blocked."""
import time, hashlib, os
from diskcache import Cache
from echo.config import (GEMINI_API_KEY, GROQ_API_KEY, OLLAMA_HOST, CACHE_DIR)
from echo.events import log_brain, log_error

cache = Cache(str(CACHE_DIR))

class Brain:
    def __init__(self, name, fn, smart=1):
        self.name = name; self.fn = fn; self.smart = smart
        self.failures = 0; self.calls = 0

# ===== local (Ollama or HuggingFace fallback) =====
LOCAL = None

def _ollama(prompt, model="llama3.2"):
    import ollama
    r = ollama.chat(model=model, messages=[{"role":"user","content":prompt}])
    return r['message']['content']

_local_pipe = None

def _get_local_pipe():
    global _local_pipe
    if _local_pipe is None:
        try:
            import torch
            torch.set_num_threads(4)
            try:
                torch.set_num_interop_threads(1)
            except RuntimeError:
                pass
        except Exception:
            pass
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
            from transformers.utils import logging as hf_logging
            hf_logging.set_verbosity_error()
            import os
            token = os.getenv("HF_TOKEN")
            model_name = "Qwen/Qwen2.5-0.5B-Instruct"
            tokenizer = AutoTokenizer.from_pretrained(model_name, token=token)
            model = AutoModelForCausalLM.from_pretrained(model_name, token=token)
            # Clear default max_length from model config to avoid conflict warning with max_new_tokens
            if hasattr(model, "generation_config"):
                model.generation_config.max_length = None
            _local_pipe = pipeline("text-generation", model=model, tokenizer=tokenizer)
        except Exception as e:
            print(f"⚠️  Failed to load local Qwen model: {e}")
    return _local_pipe

def _local_hf(prompt):
    pipe = _get_local_pipe()
    if pipe:
        # Dynamic token limit: only generate 10 tokens for simple classification prompts
        is_classification = "reply with exactly one word" in prompt.lower()
        max_tokens = 10 if is_classification else 256
        
        messages = [{"role": "user", "content": prompt}]
        out = pipe(messages, max_new_tokens=max_tokens, max_length=None, clean_up_tokenization_spaces=False)
        try:
            return out[0]['generated_text'][-1]['content']
        except Exception:
            return str(out)
    return "Local model unavailable."

try:
    import urllib.request
    ollama_running = False
    try:
        with urllib.request.urlopen(OLLAMA_HOST, timeout=0.3) as response:
            ollama_running = True
    except Exception:
        pass

    if ollama_running:
        LOCAL = Brain("local", _ollama, smart=1)
    else:
        LOCAL = Brain("local", _local_hf, smart=1)
except Exception:
    LOCAL = Brain("local", _local_hf, smart=1)

# ===== Groq (insanely fast) =====
GROQ = None
if GROQ_API_KEY:
    from groq import Groq
    _gc = Groq(api_key=GROQ_API_KEY)
    def _groq(prompt):
        r = _gc.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role":"user","content":prompt}], temperature=0.3)
        return r.choices[0].message.content
    GROQ = Brain("groq", _groq, smart=2)

# ===== Gemini (multimodal) =====
# ===== Gemini (multimodal) =====
GEMINI = None
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")  # configurable

if GEMINI_API_KEY:
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        
        def _gemini(prompt, images=None):
            m = genai.GenerativeModel(GEMINI_MODEL)
            return m.generate_content([prompt] + (images or [])).text
        
        GEMINI = Brain("gemini", _gemini, smart=2)
    except Exception as e:
        print(f"⚠️  Gemini setup failed: {e}")

BRAINS = {b.name: b for b in [LOCAL, GROQ, GEMINI] if b}

ROUTING = {
    "trivial": ["local", "groq", "gemini"],
    "normal":  ["groq", "local", "gemini"],
    "hard":    ["groq", "gemini", "local"],
    "vision":  ["gemini"],
}

def classify(prompt):
    p = prompt.lower()
    if any(k in p for k in ["image","screenshot","picture"]):
        return "vision"
    if any(k in p for k in ["plan","reason","analyze","strategy","decide"]):
        return "hard"
    if len(p) < 40:
        return "trivial"
    return "normal"

def is_refusal(text):
    return any(s in text.lower()[:200] for s in
        ["i cannot","i can't help","i'm not able to","as an ai","i'm sorry, but i can't"])

def think(prompt, images=None, task_type=None):
    """The unified call."""
    key = hashlib.md5((prompt + str(images) + str(task_type)).encode()).hexdigest()
    if key in cache and not images:
        log_brain("cache", 0, cached=True)
        return cache[key]
    
    candidates = ROUTING.get(task_type or classify(prompt), ["local"])
    
    for name in candidates:
        b = BRAINS.get(name)
        if not b or b.failures > 5: continue
        try:
            t0 = time.time()
            result = b.fn(prompt, images=images) if (name=="gemini" and images) else b.fn(prompt)
            elapsed = int((time.time()-t0)*1000)
            log_brain(name, elapsed)
            
            if is_refusal(result):
                continue  # try next
            
            b.calls += 1
            b.failures = max(0, b.failures - 1)
            if not images: cache[key] = result
            return result
        except Exception as e:
            b.failures += 1
            log_error(f"brain.{name}", str(e))
    
    return "[All brains unavailable]"