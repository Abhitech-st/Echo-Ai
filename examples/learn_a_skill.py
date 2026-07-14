"""
Demo: walk Echo through a task once, watch it become a reusable skill.

Run:
    python examples/learn_a_skill.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from echo.agent.loop import smart_agent
from echo.brain import procedural

print("=" * 60)
print("LEARN A SKILL — Demo")
print("=" * 60)
print()

# First execution — Echo plans from scratch and learns
print("📚 First run — Echo will plan and learn from scratch...")
print("-" * 60)
smart_agent("Take a screenshot of the desktop and describe what's visible")

# Show what was learned
print()
print("=" * 60)
print("📗 Skills now in library:")
print("-" * 60)
for s in procedural.list_all():
    print(f"  📘 {s['name']}")
    print(f"     Runs: {s['executions']} | "
          f"Success: {s['success_rate']:.0%} | "
          f"Avg: {s['avg_duration_sec']:.1f}s")
    print(f"     Triggers: {s['trigger_phrases']}")
    print()

# Second execution — Echo replays the skill
print("=" * 60)
print("♻️  Second run — Echo should replay the saved skill...")
print("-" * 60)
smart_agent("Take a screenshot of the desktop and describe what's visible")

print()
print("=" * 60)
print("✅ Demo complete!")
print(f"📁 Skills saved in: data/skills/")
print("=" * 60)