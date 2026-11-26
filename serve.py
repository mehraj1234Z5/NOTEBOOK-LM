#!/usr/bin/env python3
"""Run the NotebookLM AI Studio Web Application."""
import sys
from pathlib import Path

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

def main():
    print("=" * 65)
    print("        NotebookLM AI Assistant Web UI Server")
    print("=" * 65)
    print("  * Local Web App: http://127.0.0.1:8000")
    print("  * Interactive API Docs: http://127.0.0.1:8000/docs")
    print("=" * 65)
    print("Press Ctrl+C to stop the server.\n")

    import uvicorn
    # Start Uvicorn with auto-reload
    uvicorn.run("app.web_server:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    main()
