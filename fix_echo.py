"""
fix_echo.py — Apply 3 fixes to make Echo focused & efficient.

Fixes:
  1. Stricter planner prompt (no infinite goal-chaining from memories)
  2. Cache the sentence encoder (kills "Loading weights" spam)
  3. Wrap legacy memories as [PROJECT LORE] (so they're context, not goals)
  4. Wipe + reload memory clean

Backups created in ./backups/<timestamp>/
"""
import shutil
import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
BACKUP_DIR = ROOT / "backups" / datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

# ANSI colors for nicer output
def green(s):  return f"\033[92m{s}\033[0m"
def yellow(s): return f"\033[93m{s}\033[0m"
def red(s):    return f"\033[91m{s}\033[0m"
def cyan(s):   return f"\033[96m{s}\033[0m"
def bold(s):   return f"\033[1m{s}\033[0m"


def backup(path):
    """Backup a file before modifying."""
    src = ROOT / path
    if not src.exists():
        print(yellow(f"  ⚠️  Skip backup (file missing): {path}"))
        return False
    dest = BACKUP_DIR / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    print(green(f"  ✅ Backed up: {path}"))
    return True


def patch_file(path, find, replace, label=""):
    """Replace exact substring in a file."""
    p = ROOT / path
    if not p.exists():
        print(red(f"  ❌ File not found: {path}"))
        return False
    
    content = p.read_text(encoding='utf-8')
    if find not in content:
        print(yellow(f"  ⚠️  Pattern not found in {path} ({label})"))
        print(yellow(f"     This usually means it's already patched, or"))
        print(yellow(f"     your file differs from the expected version."))
        return False
    
    new_content = content.replace(find, replace, 1)
    p.write_text(new_content, encoding='utf-8')
    print(green(f"  ✅ Patched {path} ({label})"))
    return True


# ============================================================
# FIX 1: Stricter planner prompt
# ============================================================
def fix_1_planner():
    print(bold(cyan("\n[Fix 1/3] Strict planner prompt — no infinite chaining")))
    backup("echo/agent/loop.py")
    
    OLD = '''plan_prompt = (
            f"{ctx}Goal: {goal}\\n\\n"
            f"Available tools: {list(TOOLS.keys())}\\n\\n"
            f"Return STRICT JSON: {{\\"plan\\": [\\"step 1\\", \\"step 2\\", ...]}}\\n"
            f"Maximum {max_steps} steps. Each step should map to ONE tool call."
        )'''
    
    NEW = '''plan_prompt = (
            f"{ctx}Goal: {goal}\\n\\n"
            f"Available tools: {list(TOOLS.keys())}\\n\\n"
            f"IMPORTANT RULES:\\n"
            f"- Past memories shown above are CONTEXT only, NEVER new goals to pursue.\\n"
            f"- If the goal asks to remember something, the plan is just ONE step: 'remember(...)'.\\n"
            f"- If the goal asks to recall something, the plan is just ONE step: 'recall(...)'.\\n"
            f"- Don't ask the user follow-up questions unless the goal cannot proceed without it.\\n"
            f"- Aim for the SHORTEST plan that fulfills the goal. 1-2 steps is normal.\\n"
            f"- Never add steps about future projects, integrations, or improvements.\\n\\n"
            f"Return STRICT JSON: {{\\"plan\\": [\\"step 1\\", \\"step 2\\", ...]}}\\n"
            f"Maximum {max_steps} steps. Each step should map to ONE tool call."
        )'''
    
    if not patch_file("echo/agent/loop.py", OLD, NEW, "planner prompt"):
        # Fallback: try simpler match
        print(yellow("     Trying alternate match..."))
        return patch_file(
            "echo/agent/loop.py",
            'f"Maximum {max_steps} steps. Each step should map to ONE tool call."',
            'f"IMPORTANT: Past memories are CONTEXT only, never goals. '
            'For simple recall/remember goals, plan ONE step only. '
            'No follow-up questions. Maximum {max_steps} steps."',
            "planner prompt (fallback)"
        )
    return True


# ============================================================
# FIX 2: Cache sentence encoder
# ============================================================
def fix_2_encoder_cache():
    print(bold(cyan("\n[Fix 2/3] Cache sentence encoder — stop reloading every call")))
    backup("echo/brain/procedural.py")
    
    OLD = '''def find_match(goal, threshold=0.7):
    from sentence_transformers import SentenceTransformer, util
    enc = SentenceTransformer("all-MiniLM-L6-v2")
    recipes = list_all()'''
    
    NEW = '''_encoder = None  # module-level cache so we don't reload the model every call

def _get_encoder():
    global _encoder
    if _encoder is None:
        from sentence_transformers import SentenceTransformer
        _encoder = SentenceTransformer("all-MiniLM-L6-v2")
    return _encoder

def find_match(goal, threshold=0.7):
    from sentence_transformers import util
    enc = _get_encoder()
    recipes = list_all()'''
    
    return patch_file("echo/brain/procedural.py", OLD, NEW, "encoder cache")


# ============================================================
# FIX 3: Tag legacy memories as [PROJECT LORE]
# ============================================================
def fix_3_legacy_phrasing():
    print(bold(cyan("\n[Fix 3/3] Re-tag legacy memories as project lore (not goals)")))
    
    loader_path = ROOT / "data/memory/legacy/loader.py"
    if not loader_path.exists():
        print(yellow(f"  ⚠️  No legacy loader found at {loader_path}"))
        print(yellow(f"     Skipping (you may not have created legacy files yet)"))
        return False
    
    backup("data/memory/legacy/loader.py")
    
    # Find both kinds of chunk-append lines and prefix them
    OLD_1 = 'chunks.append(f"[{prefix}.{k}] {v}")'
    NEW_1 = 'chunks.append(f"[PROJECT LORE — {prefix}.{k}] {v}")'
    
    OLD_2 = 'chunks.append(f"[{prefix}] {item}")'
    NEW_2 = 'chunks.append(f"[PROJECT LORE — {prefix}] {item}")'
    
    OLD_3 = 'chunks.append(f"[{prefix}] {obj}")'
    NEW_3 = 'chunks.append(f"[PROJECT LORE — {prefix}] {obj}")'
    
    p1 = patch_file("data/memory/legacy/loader.py", OLD_1, NEW_1, "legacy phrasing 1")
    p2 = patch_file("data/memory/legacy/loader.py", OLD_2, NEW_2, "legacy phrasing 2")
    p3 = patch_file("data/memory/legacy/loader.py", OLD_3, NEW_3, "legacy phrasing 3")
    
    return p1 or p2 or p3


# ============================================================
# FIX 4: Wipe + reload memory
# ============================================================
def fix_4_wipe_and_reload():
    print(bold(cyan("\n[Fix 4/4] Wipe confused memories and reload cleanly")))
    
    response = input(yellow("  ⚠️  This will DELETE all current memories. Proceed? [y/N]: "))
    if response.lower() != 'y':
        print(yellow("     Skipped."))
        return False
    
    try:
        sys.path.insert(0, str(ROOT))
        from echo.brain.memory import wipe
        wipe()
        print(green("  ✅ Memory wiped"))
    except Exception as e:
        print(red(f"  ❌ Wipe failed: {e}"))
        return False
    
    # Reload legacy if it exists
    loader_path = ROOT / "data/memory/legacy/loader.py"
    if loader_path.exists():
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("legacy_loader", loader_path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.load_legacy_into_memory()
            print(green("  ✅ Legacy memories reloaded with [PROJECT LORE] tags"))
            
            # Reset .loaded flag if it exists, so legacy reloads on next start
            flag = ROOT / "data/memory/legacy/.loaded"
            if flag.exists():
                flag.unlink()
        except Exception as e:
            print(yellow(f"  ⚠️  Legacy reload skipped: {e}"))
    
    return True


# ============================================================
# MAIN
# ============================================================
def main():
    print(bold("=" * 60))
    print(bold(cyan("🔧 Echo Fix Script")))
    print(bold("=" * 60))
    print()
    print(f"Repo root: {ROOT}")
    print(f"Backups:   {BACKUP_DIR}")
    print()
    
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    
    results = {
        "Fix 1: Planner": fix_1_planner(),
        "Fix 2: Encoder cache": fix_2_encoder_cache(),
        "Fix 3: Legacy phrasing": fix_3_legacy_phrasing(),
        "Fix 4: Wipe & reload": fix_4_wipe_and_reload(),
    }
    
    print()
    print(bold("=" * 60))
    print(bold("📋 Summary"))
    print(bold("=" * 60))
    for name, ok in results.items():
        icon = "✅" if ok else "⚠️ "
        print(f"  {icon} {name}: {'applied' if ok else 'skipped/failed'}")
    
    print()
    print(bold(green("🚀 Done!")))
    print()
    print("Next steps:")
    print(f"  1. Stop your running server (Ctrl+C in the terminal)")
    print(f"  2. Restart: python run.py")
    print(f"  3. Try: 'Remember my favorite food is pizza'")
    print(f"  4. Try: 'What's my favorite food?'")
    print()
    print(f"Backups saved at: {BACKUP_DIR}")
    print(f"To undo any fix: copy from backups/ back into the repo.")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(red("\n\n❌ Aborted by user"))
        sys.exit(1)
    except Exception as e:
        print(red(f"\n\n❌ Unexpected error: {e}"))
        import traceback
        traceback.print_exc()
        sys.exit(1)