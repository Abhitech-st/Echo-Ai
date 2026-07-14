# Setup Guide

## 1. Install

```bash
git clone <repo>
cd echo-companion
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium       # for web vision
```

## 2. Get a Gemini API Key (free)

1. Go to https://aistudio.google.com/app/apikey
2. Create key → copy it
3. `cp .env.example .env` and paste it into `GEMINI_API_KEY`

## 3. (Optional) Install Ollama for offline brain

```bash
# https://ollama.com/download
ollama pull llama3.2
```

## 4. (Optional) Set up Telegram for human-in-loop

1. On Telegram, message @BotFather → `/newbot` → get `TELEGRAM_BOT_TOKEN`
2. Message @userinfobot → get your `TELEGRAM_CHAT_ID`
3. Send `/start` to your bot
4. Add both to `.env`

## 5. (Optional) Set up Gmail

1. https://console.cloud.google.com → New Project → Enable Gmail API
2. Create OAuth Credentials → Desktop App → download as `credentials.json`
3. Place in repo root
4. First run prompts browser auth — done.

## 6. Run

```bash
python run.py                     # Dashboard on localhost:8765
python run.py --cli               # Terminal mode
python run.py --task "triage email"
```