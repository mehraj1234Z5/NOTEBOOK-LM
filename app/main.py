"""Main chatbot CLI interface for NotebookLM."""
import sys
import asyncio
import logging
from pathlib import Path
from typing import Optional

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import OPENROUTER_API_KEY, LLM_MODEL, LOG_FILE
from app.llm_service import LLMService
from app.notebooklm_service import NotebookLMServiceContext
from app.action_handler import ActionHandler
from app.fallback_parser import FallbackCommandParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
    ],
)

logger = logging.getLogger(__name__)


class NotebookLMChatbot:
    """Main chatbot interface for controlling NotebookLM."""

    def __init__(self):
        """Initialize the chatbot."""
        self.llm_service = LLMService(OPENROUTER_API_KEY, LLM_MODEL)
        self.nlm_service = None
        self.action_handler = None
        self.fallback_parser = FallbackCommandParser()

    async def initialize(self):
        """Initialize the chatbot and connect to NotebookLM."""
        try:
            logger.info("Initializing NotebookLM Chatbot...")
            self.nlm_service = await NotebookLMServiceContext().__aenter__()
            self.action_handler = ActionHandler(self.nlm_service)
            logger.info("Chatbot initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize chatbot: {e}")
            return False

    async def close(self):
        """Close the chatbot and cleanup resources."""
        if self.nlm_service:
            try:
                await self.nlm_service.close()
                logger.info("Chatbot closed")
            except Exception as e:
                logger.error(f"Error closing chatbot: {e}")

    async def process_user_input(self, user_input: str) -> Optional[str]:
        """
        Process user input and return response.
        
        Args:
            user_input: Natural language command from user
            
        Returns:
            Response message, or None to signal exit
        """
        raw = user_input.strip()
        if not raw:
            return ""

        # Direct exit check
        if raw.lower() in ("quit", "exit", "bye", "q"):
            return None

        # Direct help check
        if raw.lower() in ("help", "?", "commands"):
            return self.action_handler._handle_help()

        logger.info(f"Processing input: {raw}")

        # 1. Try parsing via LLM
        parser_used = "LLM"
        action_data = self.llm_service.parse_command(raw)

        # 2. If LLM failed to return a valid action or returned error, try fallback parser
        if not action_data or action_data.get("action") == "error":
            logger.info("LLM parsing unavailable or failed; using pattern fallback parser")
            parser_used = "Pattern Fallback"
            action_data = self.fallback_parser.parse_command(raw)

        # Check for exit action from parser
        if action_data.get("action") == "exit":
            return None

        logger.info(f"Parsed action ({parser_used}): {action_data}")

        # 3. Execute action
        response = await self.action_handler.handle_action(action_data)
        logger.info(f"Response: {response}")

        return response

    async def run_interactive(self):
        """Run the chatbot in interactive mode."""
        print("Connecting to NotebookLM...")
        if not await self.initialize():
            print("\n[ERROR] Failed to initialize NotebookLM connection.")
            print("Please ensure you have run 'notebooklm login' in your terminal.\n")
            return

        print("\n" + "=" * 65)
        print("         NotebookLM Natural Language Assistant (POC)")
        print("=" * 65)
        print(" - Type any command in plain English (e.g. 'Show my notebooks')")
        print(" - Type 'help' for command examples")
        print(" - Type 'exit' to quit")
        print("=" * 65 + "\n")

        try:
            while True:
                try:
                    user_input = input("You: ").strip()
                except EOFError:
                    break

                if not user_input:
                    continue

                response = await self.process_user_input(user_input)

                if response is None:
                    print("\nGoodbye! Have a great day.\n")
                    break

                if response:
                    print(f"\nBot: {response}\n")

        except KeyboardInterrupt:
            print("\n\nSession ended by user.")
        except Exception as e:
            logger.error(f"Error in interactive loop: {e}", exc_info=True)
            print(f"\nError: {e}")
        finally:
            await self.close()

    async def run_demo(self):
        """Run an automated demo covering key actions."""
        print("\nInitializing demo...")
        if not await self.initialize():
            print("Failed to initialize NotebookLM connection.")
            return

        demo_commands = [
            "Show my notebooks",
            "Create a notebook called Demo AI Project",
            "Add https://en.wikipedia.org/wiki/Artificial_intelligence to Demo AI Project",
            "List sources in Demo AI Project",
            "Summarize Demo AI Project",
            "Delete notebook Demo AI Project",
        ]

        print("\n" + "=" * 65)
        print("            NotebookLM Chatbot - Demo Execution")
        print("=" * 65 + "\n")

        for cmd in demo_commands:
            print(f"You: {cmd}")
            response = await self.process_user_input(cmd)
            if response:
                print(f"Bot:\n{response}\n")
            print("-" * 65)
            await asyncio.sleep(1.5)

        await self.close()


async def main():
    """Main entry point."""
    demo_mode = "--demo" in sys.argv

    chatbot = NotebookLMChatbot()
    if demo_mode:
        await chatbot.run_demo()
    else:
        await chatbot.run_interactive()


if __name__ == "__main__":
    asyncio.run(main())
