#!/usr/bin/env python3
"""Entry point for the NotebookLM Chatbot."""
import sys
import asyncio

if __name__ == "__main__":
    from app.main import main
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
