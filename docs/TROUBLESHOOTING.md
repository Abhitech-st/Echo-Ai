# Troubleshooting

## Echo won't start

### "No brains available"
Set at least one of:
- `GEMINI_API_KEY` in `.env` (free, recommended)
- Install Ollama and pull a model: `ollama pull llama3.2`
- `GROQ_API_KEY` in `.env`

### "ModuleNotFoundError"
```bash
pip install -r requirements.txt
playwright install chromium