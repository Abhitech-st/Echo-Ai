"""Quickly diagnose import errors across all echo modules."""
import sys
import traceback

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

modules_to_test = [
    "echo",
    "echo.config",
    "echo.events",
    "echo.brain.federation",
    "echo.brain.memory",
    "echo.brain.procedural",
    "echo.brain",
    "echo.senses.eyes",
    "echo.senses.reader",
    "echo.senses",
    "echo.actions.hands",
    "echo.actions.mail",
    "echo.actions.web",
    "echo.actions",
    "echo.humans.owner",
    "echo.humans.visual_help",
    "echo.humans.crowd",
    "echo.humans",
    "echo.agent.tools",
    "echo.agent.planner",
    "echo.agent.executor",
    "echo.agent.reflector",
    "echo.agent.loop",
    "echo.agent",
    "echo.server.app",
    "echo.server",
]

print("=" * 60)
print("Echo Import Diagnostic")
print("=" * 60)
print()

failed = []
for mod in modules_to_test:
    try:
        __import__(mod)
        print(f"✅ {mod}")
    except Exception as e:
        print(f"❌ {mod}")
        print(f"   {type(e).__name__}: {e}")
        failed.append((mod, e))
        print()

print()
print("=" * 60)
if failed:
    print(f"❌ {len(failed)} module(s) failed to import")
    print()
    print("First failure details:")
    print("-" * 60)
    mod, err = failed[0]
    print(f"Module: {mod}")
    traceback.print_exception(type(err), err, err.__traceback__)
else:
    print("✅ All modules imported successfully!")
print("=" * 60)