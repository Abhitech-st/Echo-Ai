# Safety Guidelines

⚠️ Echo has REAL ABILITIES on your computer. Treat it like a junior intern:
clear instructions, supervised at first, expanding trust over time.

## Defaults

- `ECHO_APPROVAL_REQUIRED=true` in `.env` → every dangerous action waits
  for a 👍 click in the dashboard.
- After ~50 successful runs of a skill, you can mark it "trusted" to skip
  approvals for that specific workflow.

## Dangerous Tool List (require approval)

- `send_email`, `reply` — could send wrong info to wrong person
- `click`, `click_on`, `type_text` — could click "Confirm Purchase"
- `run_code`, `write_file` — could touch the wrong file
- `call_api` — could spend money

## Hard Limits (never bypassed)

- Echo will never run with `sudo`/admin privileges
- Echo can't disable approval mode by itself
- Echo can't modify its own DANGEROUS_TOOLS list
- Payment/financial flows ALWAYS require visual confirmation via Telegram

## What Echo CAN'T Do (by design)

- Send money without your explicit Telegram approval per transaction
- Delete files outside the data/ folder
- Disable safety features
- Share memory with another Echo instance unless you opt-in

## If Things Go Wrong

- 🛑 Mouse to top-left corner = `pyautogui.FAILSAFE` triggers, halts everything
- ⏸ Click "Pause" in dashboard = freezes mid-task
- 💀 Kill the Python process anytime