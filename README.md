# NotebookLM Chatbot & Web AI Studio

A full-featured Python chatbot and modern Web Application interface for controlling Google NotebookLM through natural language commands and an interactive visual dashboard.

## 🌟 Modern Web UI & CLI Architecture

```
User Input (Browser Web UI / CLI Chatbot)
  → FastAPI Web Server / CLI Interface
    → OpenRouter LLM (NLP Command Parser with Multi-Model Fallback)
      → Structured Action JSON
        → Action Handler & NotebookLM Service
          → Google NotebookLM API (Notebooks, Sources, Chat, Artifacts)
```

### 🚀 Running the Web Application Frontend

```powershell
# Navigate to project directory
cd "c:\Users\Mehraj Begum\OneDrive\Desktop\notebook lm\notebooklm-chatbot"

# Start the Web UI Server
.\venv\Scripts\python.exe serve.py
```

Then open your browser at **[http://localhost:8000](http://localhost:8000)**!

## Features

### Implemented & Working

1. **Notebook Management**
   - Create notebooks: "Create a notebook called Diabetes Research"
   - List all notebooks: "Show my notebooks"
   - Rename notebooks (via API)
   - Delete notebooks (via API)

2. **Source Management** (All supported by notebooklm-py v0.8.1)
   - Add URLs/Websites: "Add https://example.com to Research notebook"
   - Add YouTube URLs: "Add https://youtube.com/watch?v=xxx to Science notebook"
   - Add PDF files: "Add /path/to/file.pdf to Health notebook"
   - Add text content: "Add this text: ... to Notes notebook"
   - List sources
   - Delete sources

3. **Question & Answer** (via Chat API)
   - Ask questions about notebook sources
   - Example: "Summarize the Health notebook"
   - Get responses based on notebook content

4. **Artifact Generation** (Status depends on API support)
   - Report: `generate_report()`
   - Audio Overview: `generate_audio()`
   - Video Overview: `generate_video()`
   - Slide Deck: `generate_slide_deck()`
   - Infographic: `generate_infographic()`
   - Quiz: `generate_quiz()`
   - Flashcards: `generate_flashcards()`
   - Mind Map: `generate_mind_map()`
   - Data Table: `generate_data_table()`

### Not Implemented

- Artifact downloading/storage (requires NotebookLM UI access for outputs)
- Research task management (Research API available but not integrated)
- User notes integration (Notes API available but not integrated)
- Notebook sharing & labels (Sharing & Labels APIs available but not integrated)
- Collections management (Collections API available but not integrated)

## Technology Stack

- **Python**: 3.12
- **LLM**: OpenRouter API (mistral/mistral-7b-instruct or configurable)
- **NotebookLM**: notebooklm-py (v0.8.1)
- **CLI**: Simple interactive chatbot
- **Configuration**: python-dotenv for API keys

## Project Structure

```
notebooklm-chatbot/
├── app/
│   ├── __init__.py
│   ├── main.py              # CLI entry point and chatbot logic
│   ├── config.py            # Configuration and paths
│   ├── llm_service.py       # OpenRouter LLM integration
│   ├── notebooklm_service.py# NotebookLM API wrapper
│   └── action_handler.py    # Parse LLM output and execute actions
├── sources/                 # User-provided source files (PDFs, etc.)
├── outputs/                 # Generated artifacts (organized by type)
│   ├── report/
│   ├── audio/
│   ├── video/
│   ├── slides/
│   ├── infographic/
│   ├── quiz/
│   ├── flashcards/
│   ├── mindmap/
│   └── data-table/
├── venv/                    # Python virtual environment
├── .env                     # API keys (DO NOT COMMIT)
├── .env.example             # Example environment file
├── .gitignore              # Git ignore file
├── requirements.txt        # Python dependencies
├── run.py                  # Simple entry point
└── README.md               # This file
```

## Setup Instructions

### 1. Create Virtual Environment

```powershell
cd "c:\Users\Mehraj Begum\OneDrive\Desktop\notebook lm\notebooklm-chatbot"
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure API Keys

**Copy `.env.example` to `.env`:**
```powershell
Copy-Item .env.example .env
```

**Get OpenRouter API Key:**
1. Visit https://openrouter.ai/keys
2. Create an API key
3. Add to `.env`:
   ```
   OPENROUTER_API_KEY=your_key_here
   ```

**Get NotebookLM Authentication:**

NotebookLM authentication requires browser cookies and session tokens. Use one of these methods:

#### Option A: Using NotebookLM CLI (Recommended)
```bash
pip install notebooklm-py
notebooklm login
```
This saves credentials to `~/.notebooklm/auth/`

#### Option B: Manual Browser Authentication
1. Open NotebookLM in your browser (https://notebooklm.google.com)
2. Log in with your Google account
3. The library will extract cookies on first use

#### Verify NotebookLM Access
```python
# Create a test script to verify access
from notebooklm import NotebookLMClient
import asyncio

async def test_auth():
    async with NotebookLMClient.from_storage() as client:
        notebooks = await client.notebooks.list()
        print(f"Found {len(notebooks)} notebooks")

asyncio.run(test_auth())
```

## Usage

### Run Interactive Chatbot

```powershell
.\venv\Scripts\python.exe run.py
```

Or directly:
```powershell
.\venv\Scripts\python.exe -m app.main
```

### Available Commands

```
1. Create Notebook
   "Create a notebook called Diabetes Research"
   
2. Add Sources
   "Add https://example.com to Diabetes Research"
   "Add https://youtube.com/watch?v=xxx to Science notebook"
   "Add /path/to/file.pdf to Research notebook"
   
3. Ask Questions
   "Summarize the sources in Health notebook"
   "Compare the viewpoints in Research notebook"
   "What are the key findings in Diabetes Research?"
   
4. Generate Artifacts
   "Generate report for Diabetes Research"
   "Generate audio overview for Science notebook"
   "Generate slides for Health notebook"
   
5. List Notebooks
   "Show my notebooks"
   "List all notebooks"
   
6. Help
   "Help" or "?" - Show available commands
   
7. Exit
   "exit" or "quit"
```

### Example Session

```
You: Create a notebook called Health Research
Bot: ✓ Created notebook: Health Research

You: Add https://www.wikipedia.org/wiki/Diabetes to Health Research
Bot: ✓ Added url source to Health Research

You: Summarize the Health Research notebook
Bot: Response:
Wikipedia provides comprehensive information about diabetes...

You: Generate report for Health Research
Bot: ✓ Generated report for Health Research

You: List my notebooks
Bot: Notebooks:
  • Health Research
  • Existing Notebook 1
  • Existing Notebook 2
```

## API Details

### OpenRouter Integration

- **Base URL**: https://openrouter.ai/api/v1
- **Default Model**: mistral/mistral-7b-instruct
- **Purpose**: Parse natural language commands into structured JSON actions

#### Supported Action Types:

```json
{
  "action": "create_notebook",
  "notebook_name": "string"
}

{
  "action": "add_source",
  "notebook_name": "string",
  "source_url": "string (optional)",
  "source_text": "string (optional)",
  "source_file": "string (optional)",
  "source_type": "url|youtube|pdf|text"
}

{
  "action": "ask_question",
  "notebook_name": "string",
  "question": "string",
  "response_length": "short|medium|long (optional)"
}

{
  "action": "generate_artifact",
  "notebook_name": "string",
  "artifact_type": "report|audio|video|slides|infographic|quiz|flashcards|mindmap|data_table"
}

{
  "action": "list_notebooks"
}
```

### NotebookLM API Status

All operations use the official `notebooklm-py` client (v0.8.1) with these APIs:

| API | Status | Methods Used |
|-----|--------|--------------|
| Notebooks | ✓ Full | create, list, get, delete, rename |
| Sources | ✓ Full | add_url, add_file, add_text, list, delete |
| Chat | ✓ Full | ask, get_history |
| Artifacts | ✓ Full | generate_*, list_* |
| Research | ⚠ Available | Not integrated in this POC |
| Notes | ⚠ Available | Not integrated in this POC |
| Sharing | ⚠ Available | Not integrated in this POC |
| Labels | ⚠ Available | Not integrated in this POC |
| Collections | ⚠ Available | Not integrated in this POC |

## Known Limitations

1. **Artifact Downloads**: Generated artifacts (reports, videos, etc.) must be accessed through the NotebookLM web UI. The library supports generation but NotebookLM stores outputs server-side.

2. **Async Only**: NotebookLM client is async. All operations use async/await.

3. **Single Conversation**: Each notebook uses a separate chat session. Conversation history is not explicitly managed.

4. **LLM Limitations**: 
   - Command parsing depends on LLM quality
   - Complex instructions may be misinterpreted
   - No retry mechanism for failed LLM parses

5. **Authentication**: 
   - Requires valid NotebookLM account
   - Uses browser cookies (browser automation may fail in some environments)
   - Token refresh is automatic but may require periodic re-authentication

6. **Source Processing**: 
   - Files must be locally accessible
   - No progress indication during file uploads
   - Source processing time depends on file size/complexity

## Troubleshooting

### "Could not initialize NotebookLM client"

**Solution**: Run NotebookLM CLI login first:
```powershell
.\venv\Scripts\python.exe -m notebooklm login
```

### "OpenRouter API Key not found"

**Solution**: Add your API key to `.env`:
```
OPENROUTER_API_KEY=sk-...
```

### "Notebook not found"

**Solution**: Make sure the notebook name matches exactly (case-sensitive). Use "Show my notebooks" to list all.

### "LLM parsing failed"

**Solution**: Try rephrasing your command more clearly. Examples:
- ✓ "Create a notebook called Research" 
- ✗ "Make me a new notebook for research"

### Authentication Timeout

**Solution**: The library may need to refresh auth. Try:
1. Close the chatbot
2. Run: `notebooklm refresh`
3. Restart the chatbot

## Security

- **API Keys**: Stored in `.env` file (added to `.gitignore`)
- **No Key Logging**: Secrets never printed to console
- **LLM Execution**: LLM can only parse commands, cannot execute Python
- **File Access**: Only reads files provided by user

## Logs

Logs are written to: `./logs/chatbot.log`

To view live logs:
```powershell
Get-Content .\logs\chatbot.log -Tail 50 -Wait
```

## Development

### Adding New Commands

1. Update the LLM prompt in `llm_service.py` (parse_command method)
2. Add handling in `action_handler.py`
3. Implement the API call in `notebooklm_service.py`

### Testing

```powershell
# Quick API test
.\venv\Scripts\python.exe inspect_full_api.py

# Manual testing
.\venv\Scripts\python.exe
>>> from app.llm_service import LLMService
>>> llm = LLMService("your_key")
>>> action = llm.parse_command("Create notebook called Test")
>>> print(action)
```

## Future Enhancements

1. **Web UI**: Flask/FastAPI web interface
2. **Artifact Download**: Auto-download and organize generated outputs
3. **Conversation Memory**: Persistent multi-turn conversations
4. **Scheduled Tasks**: Generate reports on a schedule
5. **Batch Operations**: Process multiple commands from file
6. **Advanced Parsing**: Fine-tuned models for better command understanding
7. **Integration**: Slack, Discord, email interfaces

## References

- [NotebookLM Python Docs](https://github.com/Nutlope/notebooklm-py)
- [OpenRouter API Docs](https://openrouter.ai/docs)
- [NotebookLM Official](https://notebooklm.google.com)

## License

MIT License - Feel free to use for educational and internship purposes.

## Support

For issues with:
- **notebooklm-py**: https://github.com/Nutlope/notebooklm-py
- **OpenRouter**: https://openrouter.ai/support
- **This POC**: Check troubleshooting section above
