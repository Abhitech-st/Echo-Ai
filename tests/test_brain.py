"""Test the brain federation."""
"""Test the brain federation."""
import pytest
from echo.brain.federation import classify, is_refusal, BRAINS

def test_classify_vision():
    assert classify("look at this screenshot") == "vision"
    assert classify("describe the picture") == "vision"

def test_classify_hard():
    assert classify("plan my whole day step by step in detail to optimize productivity") == "hard"

def test_classify_trivial():
    assert classify("yes or no?") == "trivial"

def test_classify_normal():
    result = classify("Tell me about the history of jazz music in America during the 1920s and 30s")
    assert result in ("normal", "hard")

def test_is_refusal_detects():
    assert is_refusal("I cannot help with that request.")
    assert is_refusal("I'm sorry, but I can't assist with this.")
    assert is_refusal("As an AI, I'm not able to do that.")

def test_is_refusal_negative():
    assert not is_refusal("Sure! Here's the answer you wanted.")
    assert not is_refusal("Let me think about that...")

def test_at_least_one_brain_available():
    """Echo needs at least one working brain."""
    assert len(BRAINS) >= 1, "No brains available — set GEMINI_API_KEY or install Ollama"

@pytest.mark.skipif(not BRAINS, reason="No brains configured")
def test_think_returns_string():
    from echo.brain.federation import think
    result = think("Reply with the single word 'pong'", task_type="trivial")
    assert isinstance(result, str)
    assert len(result) > 0