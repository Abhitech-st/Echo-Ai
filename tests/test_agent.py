"""Test the agent loop with mock tools."""
import pytest
from unittest.mock import patch, MagicMock

def test_planner_make_plan_returns_list():
    from echo.agent.planner import make_plan
    
    with patch("echo.agent.planner.think") as mock_think:
        mock_think.return_value = '{"plan": ["step 1", "step 2", "step 3"]}'
        plan = make_plan("test goal")
        assert isinstance(plan, list)
        assert len(plan) == 3

def test_planner_handles_invalid_json():
    from echo.agent.planner import make_plan
    
    with patch("echo.agent.planner.think") as mock_think:
        mock_think.return_value = "not valid json at all"
        plan = make_plan("test goal")
        assert plan == []

def test_executor_decide_action():
    from echo.agent.executor import decide_action
    
    with patch("echo.agent.executor.think") as mock_think:
        mock_think.return_value = '{"thought": "open browser", "tool": "open_app", "args": ["chrome"], "next": "CONTINUE"}'
        decision = decide_action("open chrome", ["open_app", "click"], goal="test")
        assert decision["tool"] == "open_app"
        assert decision["next"] == "CONTINUE"

def test_reflector_returns_structured():
    from echo.agent.reflector import reflect
    
    with patch("echo.agent.reflector.think") as mock_think:
        mock_think.return_value = '{"success": true, "summary": "did it", "lesson": "be patient", "improvements": []}'
        result = reflect("goal", [{"tool":"x"}], success=True)
        assert result["success"] is True
        assert "lesson" in result

def test_tools_registry_not_empty():
    from echo.agent.tools import TOOLS, DANGEROUS
    assert len(TOOLS) > 5, "Tool registry seems empty"
    assert "open_app" in TOOLS or "remember" in TOOLS
    assert isinstance(DANGEROUS, set)

def test_preprocess_goal_normalises_typos():
    from echo.agent.planner import preprocess_goal
    assert preprocess_goal("check the whether") == "check the weather"
    assert preprocess_goal("take a screnshot") == "take a screenshot"
    assert preprocess_goal("what is my fav color?") == "what is my favorite color?"

def test_extract_param_from_text():
    from echo.agent.loop import extract_param_from_text
    assert extract_param_from_text("phone", "my number is 9876543210") == "9876543210"
    assert extract_param_from_text("email", "contact me at alice@example.com") == "alice@example.com"
    assert extract_param_from_text("date", "created on 2026-06-05") == "2026-06-05"
    assert extract_param_from_text("aadhaar", "id is 123456789012") == "123456789012"
    assert extract_param_from_text("pan", "pan card: ABCDE1234F") == "ABCDE1234F"
    assert extract_param_from_text("phone", "no number here") is None

def test_gather_parameters_from_memory():
    from echo.agent.loop import gather_parameters
    with patch("echo.agent.loop.recall") as mock_recall:
        mock_recall.return_value = ["some message", "my phone number is 9876543210"]
        params = gather_parameters(["phone"], "test goal")
        assert params == {"phone": "9876543210"}
        mock_recall.assert_called_once_with("my phone", n=5)

def test_gather_parameters_from_owner():
    from echo.agent.loop import gather_parameters
    with patch("echo.agent.loop.recall") as mock_recall, \
         patch("echo.humans.owner.ask_owner") as mock_ask, \
         patch("echo.agent.loop.remember") as mock_remember:
        mock_recall.return_value = []
        mock_ask.return_value = "alice@example.com"
        
        params = gather_parameters(["email"], "test goal")
        assert params == {"email": "alice@example.com"}
        mock_ask.assert_called_once()
        mock_remember.assert_called_once_with("my email is alice@example.com", kind="fact")

def test_smart_agent_safety_rejected():
    from echo.agent.loop import smart_agent
    from echo.agent.tools import TOOLS
    
    with patch("echo.agent.loop.preprocess_goal", lambda x: x), \
         patch("echo.agent.loop.make_plan") as mock_plan, \
         patch("echo.agent.loop.think") as mock_think, \
         patch("echo.humans.owner.ask_owner") as mock_ask, \
         patch("echo.agent.loop.APPROVAL_REQUIRED", True):
         
         mock_plan.return_value = ["write_file('foo.txt', 'bar')"]
         mock_think.return_value = '{"tool": "write_file", "args": ["foo.txt", "bar"]}'
         mock_ask.return_value = "no" # reject
         
         # Mock TOOLS["write_file"] to spy if called
         mock_tool_fn = MagicMock(return_value="success")
         with patch.dict(TOOLS, {"write_file": mock_tool_fn}):
             trace = smart_agent("write something")
             assert len(trace) == 1
             assert trace[0]["success"] is False
             assert "Permission denied" in trace[0]["error"]
             mock_tool_fn.assert_not_called()

def test_smart_agent_safety_approved():
    from echo.agent.loop import smart_agent
    from echo.agent.tools import TOOLS
    
    with patch("echo.agent.loop.preprocess_goal", lambda x: x), \
         patch("echo.agent.loop.make_plan") as mock_plan, \
         patch("echo.agent.loop.think") as mock_think, \
         patch("echo.humans.owner.ask_owner") as mock_ask, \
         patch("echo.agent.loop.APPROVAL_REQUIRED", True), \
         patch("echo.agent.loop.RECORD_SKILLS", False): # disable recording to avoid disk write
         
         mock_plan.return_value = ["write_file('foo.txt', 'bar')"]
         mock_think.return_value = '{"tool": "write_file", "args": ["foo.txt", "bar"]}'
         mock_ask.return_value = "yes" # approve
         
         mock_tool_fn = MagicMock(return_value="success")
         with patch.dict(TOOLS, {"write_file": mock_tool_fn}):
             trace = smart_agent("write something")
             assert len(trace) == 1
             assert trace[0]["success"] is True
             mock_tool_fn.assert_called_once_with("foo.txt", "bar")

def test_smart_agent_respects_record_skills_toggle():
    from echo.agent.loop import smart_agent
    
    with patch("echo.agent.loop.preprocess_goal", lambda x: x), \
         patch("echo.agent.loop.make_plan") as mock_plan, \
         patch("echo.agent.loop.think") as mock_think, \
         patch("echo.agent.loop.procedural.save") as mock_save, \
         patch("echo.agent.loop.remember"), \
         patch("echo.agent.loop.RECORD_SKILLS", False):
         
         mock_plan.return_value = ["chat('hello')"]
         mock_think.return_value = '{"tool": "chat", "args": ["hello"]}'
         
         trace = smart_agent("say hello")
         assert len(trace) == 1
         assert trace[0]["success"] is True
         mock_save.assert_not_called()

def test_hands_argument_coercion_and_safety():
    from echo.actions import hands
    
    # Verify click coerces string/float coordinates safely
    # Mock pyautogui.click to prevent actual clicking
    with patch("echo.actions.hands.pyautogui.click") as mock_click:
        res = hands.click("100.5", "200")
        assert "Clicked (100,200)" in res
        mock_click.assert_called_once_with(100, 200, button="left")
        
    # Verify drag coerces string coordinates safely
    with patch("echo.actions.hands.pyautogui.moveTo") as mock_move, \
         patch("echo.actions.hands.pyautogui.dragTo") as mock_drag:
        res = hands.drag("10", "20.5", "30", "40")
        assert "Dragged (10,20)→(30,40)" in res
        mock_move.assert_called_once_with(10, 20)
        mock_drag.assert_called_once_with(30, 40, duration=0.6, button='left')

def test_gather_parameters_goal_first():
    from echo.agent.loop import gather_parameters
    
    # Parameter is in goal: should extract directly without query or prompt
    with patch("echo.agent.loop.recall") as mock_recall, \
         patch("echo.humans.owner.ask_owner") as mock_ask:
         
        params = gather_parameters(["email"], "send email to bob@example.com")
        assert params == {"email": "bob@example.com"}
        mock_recall.assert_not_called()
        mock_ask.assert_not_called()

def test_url_parameter_detection_and_extraction():
    from echo.brain.procedural import detect_param
    from echo.agent.loop import extract_param_from_text
    
    # detect_param URL check
    assert detect_param("https://google.com") == "url"
    assert detect_param("http://news.ycombinator.com/item?id=1") == "url"
    assert detect_param("not a url") is None
    
    # extract_param_from_text URL check
    assert extract_param_from_text("url", "please browse https://google.com/search?q=test") == "https://google.com/search?q=test"

def test_dict_args_and_substring_replacement_in_replay():
    from echo.agent.loop import _replay
    from echo.agent.tools import TOOLS
    
    # Mock a tool
    mock_tool = MagicMock(return_value="success")
    
    recipe = {
        "id": "test_recipe_v1",
        "name": "test recipe",
        "trigger_phrases": ["test"],
        "parameters": ["email", "phone"],
        "steps": [
            # Step with list args (including substring replace)
            {
                "action": "mock_tool",
                "args": ["Please send code to {email}", "{phone}"]
            },
            # Step with dict args (including exact match)
            {
                "action": "mock_tool_dict",
                "args": {
                    "recipient": "{email}",
                    "message": "Call {phone}"
                }
            }
        ]
    }
    
    params = {
        "email": "test@example.com",
        "phone": "9876543210"
    }
    
    mock_tool_dict = MagicMock(return_value="dict success")
    
    with patch.dict(TOOLS, {"mock_tool": mock_tool, "mock_tool_dict": mock_tool_dict}), \
         patch("echo.agent.loop.APPROVAL_REQUIRED", False):
         
        out = _replay(recipe, params)
        assert len(out) == 2
        assert out[0]["success"] is True
        assert out[1]["success"] is True
        
        # Verify positional call got substituted
        mock_tool.assert_called_once_with("Please send code to test@example.com", "9876543210")
        
        # Verify keyword call got substituted
        mock_tool_dict.assert_called_once_with(recipient="test@example.com", message="Call 9876543210")