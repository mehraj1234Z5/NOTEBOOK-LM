"""Configuration module for NotebookLM Chatbot."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
APP_DIR = PROJECT_ROOT / "app"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
SOURCES_DIR = PROJECT_ROOT / "sources"

# Create directories if they don't exist
OUTPUTS_DIR.mkdir(exist_ok=True)
SOURCES_DIR.mkdir(exist_ok=True)

# Create output subdirectories
OUTPUT_SUBDIRS = [
    "report", "audio", "video", "slides", 
    "infographic", "quiz", "flashcards", "mindmap", "data-table"
]
for subdir in OUTPUT_SUBDIRS:
    (OUTPUTS_DIR / subdir).mkdir(exist_ok=True)

# API Configuration
OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
NOTEBOOKLM_API_KEY: str = os.getenv("NOTEBOOKLM_API_KEY", "")

# WhatsApp Business Cloud API Configuration
WHATSAPP_TOKEN: str = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_BOT_PHONE_NUMBER: str = os.getenv("WHATSAPP_BOT_PHONE_NUMBER", "")
WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "notebooklm_verify_token")
WHATSAPP_API_VERSION: str = os.getenv("WHATSAPP_API_VERSION", "v21.0")

# LLM Model Configuration
LLM_MODEL = os.getenv("LLM_MODEL", "openrouter/free")
FALLBACK_MODELS = [
    LLM_MODEL,
    "openrouter/free",
    "minimax/minimax-m3:free",
    "google/gemma-2-9b-it:free",
    "meta-llama/llama-3.2-3b-instruct:free",
]
# Remove duplicates while preserving order
FALLBACK_MODELS = list(dict.fromkeys(FALLBACK_MODELS))

# Validation
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not found in .env file")

if not NOTEBOOKLM_API_KEY:
    raise ValueError("NOTEBOOKLM_API_KEY not found in .env file")

# Logging
LOG_FILE = PROJECT_ROOT / "logs" / "chatbot.log"
LOG_FILE.parent.mkdir(exist_ok=True)
