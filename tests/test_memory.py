"""Test semantic and procedural memory."""
import pytest, tempfile, shutil
from pathlib import Path

def test_remember_and_recall():
    from echo.brain.memory import remember, recall, collection
    
    initial_count = collection.count()
    remember("Test fact: the sky is blue", kind="test")
    assert collection.count() == initial_count + 1
    
    results = recall("color of the sky", n=3)
    assert len(results) > 0
    assert any("sky" in r.lower() for r in results)

def test_recall_empty_query_handles_gracefully():
    from echo.brain.memory import recall
    results = recall("xyzabc123nonexistent", n=3)
    assert isinstance(results, list)

def test_procedural_save_and_load():
    from echo.brain import procedural
    
    fake_recipe = {
        "id": "test_recipe_pytest_v1",
        "name": "test recipe",
        "trigger_phrases": ["test"],
        "parameters": [],
        "steps": [{"action": "noop", "args": []}],
        "executions": 1,
        "success_rate": 1.0,
        "avg_duration_sec": 1,
        "last_run": "2026-01-01",
        "version": 1,
        "history": []
    }
    procedural.save(fake_recipe)
    loaded = procedural.load("test_recipe_pytest_v1")
    assert loaded is not None
    assert loaded["name"] == "test recipe"
    
    # Cleanup
    from echo.config import SKILLS_DIR
    (SKILLS_DIR / "test_recipe_pytest_v1.json").unlink(missing_ok=True)

def test_detect_param():
    from echo.brain.procedural import detect_param
    assert detect_param("9876543210") == "phone"
    assert detect_param("user@example.com") == "email"
    assert detect_param("1990-05-15") == "date"
    assert detect_param("hello world") is None

def test_trace_to_recipe_extracts_params():
    from echo.brain.procedural import trace_to_recipe
    
    trace = [
        {"tool": "type_text", "args": ["John Doe"], "duration_sec": 1},
        {"tool": "type_text", "args": ["john@example.com"], "duration_sec": 1},
    ]
    recipe = trace_to_recipe("test goal", trace)
    
    assert "email" in recipe["parameters"]
    # Check the email got abstracted
    assert any("{email}" in str(s["args"]) for s in recipe["steps"])