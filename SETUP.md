# Setup Guide - NotebookLM Chatbot POC

This guide walks you through setting up and running the NotebookLM Chatbot.

## Prerequisites

- Python 3.12 or higher
- Windows PowerShell or Command Prompt
- Google Account for NotebookLM
- Internet connection (for OpenRouter and NotebookLM APIs)

## Step 1: Get OpenRouter API Key

1. Visit https://openrouter.ai/
2. Sign up or log in
3. Go to https://openrouter.ai/keys
4. Create a new API key
5. Copy the key (starts with `sk-`)

**Important**: Keep this key confidential. Don't share or commit to git.

## Step 2: Navigate to Project Directory

```powershell
cd "c:\Users\Mehraj Begum\OneDrive\Desktop\notebook lm\notebooklm-chatbot"
```

## Step 3: Activate Virtual Environment

```powershell
.\venv\Scripts\Activate.ps1
```

You should see `(venv)` at the start of your PowerShell prompt.

## Step 4: Configure API Keys

Edit the `.env` file:

```powershell
notepad .env
```

Replace the placeholder with your actual OpenRouter API key:

```
OPENROUTER_API_KEY=sk-your-actual-key-here
NOTEBOOKLM_API_KEY=test_key_replace_with_real_key
LLM_MODEL=mistral/mistral-7b-instruct
```

Save and close the file.

## Step 5: Authenticate with NotebookLM

NotebookLM requires browser authentication. Run the login command:

```powershell
.\venv\Scripts\python.exe -m notebooklm login
```

This will:
1. Open your browser
2. Ask you to log in with your Google account
3. Save authentication tokens locally at `~/.notebooklm/auth/`

**If the automatic browser opening doesn't work:**
1. Visit https://notebooklm.google.com
2. Log in with your Google account
3. The library will extract session cookies

## Step 6: Verify Installation

Test that everything is set up correctly:

```powershell
.\venv\Scripts\python.exe -c "from app import config; from app.llm_service import LLMService; from app.notebooklm_service import NotebookLMService; print('✓ All imports successful!')"
```

## Step 7: Run the Chatbot

Start the interactive chatbot:

```powershell
.\venv\Scripts\python.exe run.py
```

You should see:
```
============================================================
NotebookLM Chatbot
============================================================
Type 'help' for available commands
Type 'exit' or 'quit' to exit
============================================================

You: 
```

Type "help" to see available commands.

## Troubleshooting During Setup

### Virtual Environment Won't Activate

```powershell
# Try using full path
c:\Users\Mehraj Begum\OneDrive\Desktop\notebook lm\notebooklm-chatbot\venv\Scripts\Activate.ps1
```

If you get an execution policy error:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try again:
```powershell
.\venv\Scripts\Activate.ps1
```

### Python Version Issue

Check your Python version:
```powershell
python --version
```

Must be 3.10 or higher. Update Python if needed.

### OpenRouter API Key Invalid

1. Visit https://openrouter.ai/keys again
2. Make sure you copied the entire key
3. Check that it starts with `sk-`
4. Don't add extra spaces
5. Update `.env` and save

### NotebookLM Authentication Fails

```powershell
# Clear old credentials and re-login
.\venv\Scripts\python.exe -m notebooklm logout
.\venv\Scripts\python.exe -m notebooklm login
```

Or manually clear:
```powershell
Remove-Item -Recurse $env:USERPROFILE\.notebooklm -Force
.\venv\Scripts\python.exe -m notebooklm login
```

### "NotebookLM not installed" Error

Make sure dependencies are installed:
```powershell
pip install -r requirements.txt
```

## Next Steps

1. **Run the chatbot**: `python run.py`
2. **Try test commands**: See `TESTING.md`
3. **Read documentation**: See `README.md`
4. **Check logs**: `Get-Content .\logs\chatbot.log -Tail 50`

## Common Commands to Get Started

```
You: Create a notebook called Test
Bot: ✓ Created notebook: Test

You: Add https://www.wikipedia.org to Test
Bot: ✓ Added url source to Test

You: Summarize Test
Bot: Response: Wikipedia is a free online encyclopedia...

You: Show my notebooks
Bot: Notebooks:
  • Test
```

## Getting Help

If you encounter issues:

1. **Check the logs**: `.\logs\chatbot.log`
2. **Re-read README.md**: Especially the Troubleshooting section
3. **Verify API keys are valid**
4. **Make sure you're connected to the internet**
5. **Check NotebookLM website works**: Visit https://notebooklm.google.com

## File Locations

- **Project**: `c:\Users\Mehraj Begum\OneDrive\Desktop\notebook lm\notebooklm-chatbot\`
- **Python**: `.\venv\Scripts\python.exe`
- **Logs**: `.\logs\chatbot.log`
- **Config**: `.env` (in project root)
- **Source files**: `.\sources\` (create this folder if you want to add local files)
- **Generated outputs**: `.\outputs\` (will be created automatically)

## Next: Testing

Once setup is complete, see `TESTING.md` for test scenarios and examples.
