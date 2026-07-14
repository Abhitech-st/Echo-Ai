# 🌌 Echo

> An autonomous AI companion that sees, acts, learns workflows, and asks
> for help when stuck — instead of giving up.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)]()

Echo isn't just a chatbot. It's an apprentice that:

- 🧠 **Federates 4+ LLMs** so it's never rate-limited or blocked
- ✋ **Controls your computer** (clicks, types, opens apps)
- 👁️ **Sees the screen** via vision models
- ✉️ **Reads & sends email** through Gmail
- 🤝 **Asks you on Telegram** when stuck (captchas, OTPs, choices)
- 📗 **Remembers HOW to do things** as reusable skills that improve
- 🎨 **Live dashboard** to watch everything in real time

```
┌─────────────────────────────────────────────────────┐
│   You: "Renew my passport"                          │
│                                                     │
│   Echo:                                             │
│   ♻️  Replaying skill (run #4, avg 4 min)           │
│   🔧  Filling form... ✓                             │
│   📱  Telegram → "Solve this captcha:" [image]      │
│   ✉️  You reply: "X7K2NM"                           │
│   🔧  Continuing... ✅ Submitted in 3m 18s          │
│   📚  Skill stats updated                           │
└─────────────────────────────────────────────────────┘
```

## ⚡ Quickstart

```bash
git clone https://github.com/YOUR_USERNAME/echo-companion.git
cd echo-companion
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your API keys (Gemini is free, others optional)

python run.py
```

Open **http://localhost:8765** for the dashboard.

## 🔑 API Keys Needed

| Service | Free? | Required? | Get From |
|---------|-------|-----------|----------|
| Gemini | ✅ Yes | Recommended | https://aistudio.google.com/app/apikey |
| Groq | ✅ Yes | Optional (faster) | https://console.groq.com |
| Ollama | ✅ Yes | Optional (offline) | https://ollama.com |
| Telegram Bot | ✅ Yes | For human-in-loop | @BotFather on Telegram |
| Gmail API | ✅ Yes | For email features | https://console.cloud.google.com |

## 📚 Documentation

- [Setup Guide](docs/SETUP.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Building Skills](docs/SKILLS.md)
- [Safety & Sandboxing](docs/SAFETY.md)

## ⚠️ Safety

Echo can control your computer. **Always run with approval mode ON for the
first few weeks** — every action waits for your click in the dashboard.
Disable only after you trust your skills.

## 📜 License

MIT — do whatever you want, just don't blame me if Echo orders 100 pizzas.