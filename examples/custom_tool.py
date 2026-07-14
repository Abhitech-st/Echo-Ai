"""
Demo: extending Echo with your own tool.
"""
from echo.agent.tools import TOOLS
from echo.agent.loop import smart_agent

# 1. Define a custom tool
def get_weather(city):
    """Pretend weather tool — replace with real API call."""
    import random
    temps = random.randint(10, 35)
    return f"Weather in {city}: {temps}°C, partly cloudy"

def calculate_tip(bill_amount, tip_percent=15):
    """Practical tool: tip calculator."""
    bill = float(bill_amount)
    tip = bill * (tip_percent / 100)
    return f"Bill: ${bill:.2f}, Tip ({tip_percent}%): ${tip:.2f}, Total: ${bill+tip:.2f}"

# 2. Register it with Echo
TOOLS["get_weather"] = get_weather
TOOLS["calculate_tip"] = calculate_tip

# 3. Use it via natural language
smart_agent("What's the weather in Tokyo?")
smart_agent("My bill is \$87.50, calculate a 20% tip")