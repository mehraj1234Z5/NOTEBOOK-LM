# NotebookLM Chatbot - Quick Reference

## Quick Start (Copy & Paste)

```powershell
cd "c:\Users\Mehraj Begum\OneDrive\Desktop\notebook lm\notebooklm-chatbot"
.\venv\Scripts\Activate.ps1
python run.py
```

## First Time Setup

```powershell
# 1. Edit .env with your OpenRouter API key
notepad .env

# 2. Login to NotebookLM
python -m notebooklm login

# 3. Run chatbot
python run.py
```

## Common Commands (In Chatbot)

```
Create: "Create a notebook called MyProject"
Add URL: "Add https://example.com to MyProject"
Add YouTube: "Add https://youtube.com/watch?v=xxx to MyProject"
Add Text: "Add this text: content here to MyProject"
Ask: "Summarize MyProject"
Generate: "Generate report for MyProject"
List: "Show my notebooks"
Help: "Help"
Exit: "exit"
```

## Artifact Types

Generate: "Generate {type} for {notebook}"

- report
- audio
- video
- slides
- infographic
- quiz
- flashcards
- mindmap
- data_table

## Get Outputs

All generated artifacts appear in NotebookLM web UI:
→ https://notebooklm.google.com

## Documentation

- **README.md** - Complete guide
- **SETUP.md** - Setup instructions
- **TESTING.md** - Test scenarios
- **BUILD_SUMMARY.md** - This project summary

## Get API Keys

1. **OpenRouter**: https://openrouter.ai/keys
2. **NotebookLM**: Log in via browser, then run:
   ```powershell
   python -m notebooklm login
   ```

## Logs

```powershell
# View logs
Get-Content .\logs\chatbot.log -Tail 50

# Watch in real-time
Get-Content .\logs\chatbot.log -Tail 50 -Wait
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| API key error | Edit `.env` with correct key |
| NotebookLM auth fails | Run `python -m notebooklm logout` then login again |
| Python not found | Use `.\venv\Scripts\python.exe` full path |
| Virtual env won't activate | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| "Notebook not found" | Check exact spelling, run "Show my notebooks" |
| No response from LLM | Check internet connection, verify API key valid |

## Architecture

```
User Input (Natural Language)
    ↓
LLM (OpenRouter) - Parse command
    ↓
Action Handler - Execute
    ↓
NotebookLM Service - API calls
    ↓
NotebookLM Backend
    ↓
Bot Response
```

## File Structure

```
notebooklm-chatbot/
├── app/              # Main code
├── logs/             # Logs (auto-created)
├── outputs/          # Artifacts (auto-created)
├── sources/          # Input files
├── venv/             # Python environment
├── .env              # Your API keys (KEEP SECRET)
├── run.py            # Run this
├── README.md         # Full docs
└── SETUP.md          # Setup guide
```

## Run Commands

```powershell
# Interactive chatbot
python run.py

# Direct execution
python -m app.main

# With specific Python
.\venv\Scripts\python.exe run.py
```

## API Limits

- OpenRouter: Depends on your plan (check dashboard)
- NotebookLM: Free tier with limits
- Rate limits: Implemented with exponential backoff

## Supported Features

✓ Create/manage notebooks
✓ Add sources (URL, PDF, YouTube, text)
✓ Ask questions
✓ Generate artifacts (all types)
✓ List notebooks
✓ Error handling
✗ Download artifacts directly (use web UI)

## Test Quickly

```powershell
python run.py

# In chatbot:
Create a notebook called Quick Test
Add https://www.wikipedia.org to Quick Test
Summarize Quick Test
exit
```

## Need Help?

1. Read [README.md](README.md)
2. Follow [SETUP.md](SETUP.md)
3. Run tests from [TESTING.md](TESTING.md)
4. Check logs: `.\logs\chatbot.log`
5. Verify API keys are valid

---

Last Updated: 2026-09-01
