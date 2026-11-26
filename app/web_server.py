"""FastAPI Web Server for NotebookLM Chatbot with Live & Sandbox support."""
import os
import sys
import time
import asyncio
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query, Request, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import (
    OPENROUTER_API_KEY,
    NOTEBOOKLM_API_KEY,
    LLM_MODEL,
    FALLBACK_MODELS,
    OUTPUTS_DIR,
    SOURCES_DIR,
    WHATSAPP_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID,
    WHATSAPP_BOT_PHONE_NUMBER,
    WHATSAPP_VERIFY_TOKEN,
    WHATSAPP_API_VERSION,
)
from app.notebooklm_service import NotebookLMService, NotebookLMServiceContext
from app.action_handler import ActionHandler
from app.llm_service import LLMService
from app.fallback_parser import FallbackCommandParser
from app.whatsapp_service import whatsapp_bot_service, whatsapp_session_manager, whatsapp_client

logger = logging.getLogger("web_server")

# Global instances
nlm_service: Optional[NotebookLMService] = None
action_handler: Optional[ActionHandler] = None
llm_service: LLMService = LLMService(OPENROUTER_API_KEY, LLM_MODEL)
fallback_parser: FallbackCommandParser = FallbackCommandParser()

# Connection cache to avoid re-attempting failed connection on every request
_last_connect_time: float = 0.0
_CONNECT_COOLDOWN: float = 30.0  # seconds

# Sandbox In-Memory Store for instant offline & demo testing
SANDBOX_NOTEBOOKS: List[Dict[str, Any]] = [
    {"id": "sb_1", "title": "Machine Learning & AI", "sources_count": 2},
    {"id": "sb_2", "title": "Health & Nutrition Research", "sources_count": 1},
    {"id": "sb_3", "title": "Quantum Computing", "sources_count": 0},
]

SANDBOX_SOURCES: Dict[str, List[Dict[str, Any]]] = {
    "Machine Learning & AI": [
        {"id": "src_1", "title": "Wikipedia - Artificial Intelligence", "status": "READY", "word_count": 2840},
        {"id": "src_2", "title": "Neural Networks Deep Dive (YouTube)", "status": "READY", "word_count": 1450},
    ],
    "Health & Nutrition Research": [
        {"id": "src_3", "title": "Mediterranean Diet Study (PDF)", "status": "READY", "word_count": 3120},
    ],
    "Quantum Computing": [],
}


def find_matching_notebook_title(query_name: str) -> str:
    """Match notebook title allowing for 'and' vs '&', casing, and partial words."""
    import re
    if not query_name:
        return str(SANDBOX_NOTEBOOKS[0].get("title", "General Research")) if SANDBOX_NOTEBOOKS else "General Research"
    
    clean_q = query_name.lower().replace("&", "and").strip()
    q_words = set(re.findall(r'\w+', clean_q))
    
    # 1. Exact match
    for nb in SANDBOX_NOTEBOOKS:
        title = str(nb.get("title", ""))
        clean_t = title.lower().replace("&", "and").strip()
        if clean_q == clean_t:
            return title
            
    # 2. Substring match
    for nb in SANDBOX_NOTEBOOKS:
        title = str(nb.get("title", ""))
        clean_t = title.lower().replace("&", "and").strip()
        if clean_q in clean_t or clean_t in clean_q:
            return title
            
    # 3. Word overlap match (e.g. 'machine learning and ai' matches 'Machine Learning & AI')
    best_match = None
    best_overlap = 0
    for nb in SANDBOX_NOTEBOOKS:
        title = str(nb.get("title", ""))
        t_words = set(re.findall(r'\w+', title.lower().replace("&", "and")))
        overlap = len(q_words.intersection(t_words))
        if overlap > best_overlap:
            best_overlap = overlap
            best_match = title
            
    if best_match and best_overlap >= 1:
        return best_match
        
    return query_name


async def ensure_service(force_check: bool = False):
    """Ensure NotebookLMService and ActionHandler are initialized, with timeout and cooldown."""
    global nlm_service, action_handler, _last_connect_time

    if nlm_service is not None and nlm_service.client is not None:
        return nlm_service, action_handler

    if not force_check and _last_connect_time > 0:
        return None, None

    now = time.time()
    if now - _last_connect_time < _CONNECT_COOLDOWN and not force_check:
        return None, None

    _last_connect_time = now

    try:
        service = NotebookLMService()
        await asyncio.wait_for(service.initialize(), timeout=2.5)
        nlm_service = service
        action_handler = ActionHandler(service)
        logger.info("NotebookLM connection established successfully.")
        return nlm_service, action_handler
    except Exception as e:
        logger.debug(f"NotebookLM live connection not available: {e}")
        return None, None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI."""
    global nlm_service, action_handler, llm_service, fallback_parser
    logger.info("Starting up NotebookLM Web Server...")
    llm_service = LLMService(OPENROUTER_API_KEY, LLM_MODEL)
    fallback_parser = FallbackCommandParser()
    await ensure_service()

    yield

    if nlm_service:
        try:
            await nlm_service.close()
            logger.info("NotebookLM connection closed.")
        except Exception as e:
            logger.error(f"Error closing NotebookLM: {e}")


app = FastAPI(
    title="NotebookLM AI Assistant Web UI",
    description="Modern web interface for managing NotebookLM and chatting with natural language",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/static") or path == "/":
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# Request Models
class ChatRequest(BaseModel):
    message: str
    active_notebook: Optional[str] = None


class CreateNotebookRequest(BaseModel):
    title: str


class RenameNotebookRequest(BaseModel):
    notebook_name: str
    new_name: str


class AddSourceRequest(BaseModel):
    source_type: str = "url"  # url, youtube, pdf, text
    source_input: str


class AskQuestionRequest(BaseModel):
    question: str
    response_length: str = "medium"


class GenerateArtifactRequest(BaseModel):
    artifact_type: str  # report, audio, video, slides, quiz, flashcards, mindmap, data_table, infographic, study_guide


class WhatsAppSimulateRequest(BaseModel):
    message: str
    phone: Optional[str] = "+15551002001"
    name: Optional[str] = "Simulated User"


class DownloadArtifactRequest(BaseModel):
    artifact_type: str


# --- API Routes ---

@app.get("/api/status")
async def get_status():
    """Get system health and connection status."""
    service, _ = await ensure_service()
    connected = False
    notebooks_count = len(SANDBOX_NOTEBOOKS)

    if service is not None and service.client is not None:
        try:
            nbs = await service.list_notebooks()
            notebooks_count = len(nbs)
            connected = True
        except Exception:
            connected = False

    return {
        "status": "online" if connected else "sandbox",
        "mode": "Live NotebookLM" if connected else "Sandbox Mode",
        "notebooklm_connected": connected,
        "llm_model": LLM_MODEL,
        "fallback_models": FALLBACK_MODELS,
        "notebooks_count": notebooks_count,
        "message": "Connected to Google NotebookLM" if connected else "Running in Interactive Sandbox Mode. Run 'notebooklm login' in terminal for Live Google Sync."
    }


async def process_chat_internal(user_input: str, active_nb: Optional[str] = None) -> Dict[str, Any]:
    """Core processor for natural language commands across Web UI, WhatsApp, and API."""
    cleaned_input = user_input.strip()
    if not cleaned_input:
        return {"response": "", "action": "noop", "action_data": {}, "parser_used": "None", "connected": False}

    # Instant check for help / commands
    if cleaned_input.lower() in ("help", "?", "commands", "menu"):
        handler_instance = ActionHandler()
        return {
            "response": handler_instance._handle_help(),
            "action": "help",
            "action_data": {"action": "help"},
            "parser_used": "Built-in",
            "connected": False,
        }

    service, handler = await ensure_service()

    enhanced_input: str = cleaned_input
    action_keywords = (
        "notebook", "create", "list", "show", "delete", "rename",
        "generate", "download", "export", "make", "build", "add",
        "audio", "video", "slide", "report", "study guide", "quiz", "flashcard", "mindmap", "mind map",
        "infographic", "table", "summary", "overview", "help"
    )
    if active_nb and not any(w in cleaned_input.lower() for w in action_keywords):
        nb_words = [w.lower() for w in active_nb.split() if len(w) > 2]
        if not any(nb_part in cleaned_input.lower() for nb_part in nb_words):
            enhanced_input = f"Ask {active_nb}: {cleaned_input}"

    # 1. First check deterministic fast pattern parser for explicit commands (sub-millisecond)
    action_data = None
    parser_used = "Fast Pattern Parser"
    is_explicit_cmd = any(g in cleaned_input.lower() for g in ("generate", "download", "export", "make", "build", "list", "create", "delete", "rename", "switch", "select", "use", "add", "show"))
    if is_explicit_cmd:
        action_data = fallback_parser.parse_command(enhanced_input)
        if not action_data or action_data.get("action") in ("error", "unknown"):
            action_data = None

    # 2. If not an explicit pattern, parse via LLM with fast 2.0s timeout
    if not action_data:
        parser_used = "LLM"
        if llm_service:
            try:
                action_data = await asyncio.wait_for(
                    asyncio.to_thread(llm_service.parse_command, enhanced_input),
                    timeout=2.0
                )
            except Exception:
                action_data = None

    # 3. Fallback to regex if LLM error, failed, or timed out
    if not action_data or action_data.get("action") in ("error", "unknown"):
        parser_used = "Pattern Fallback"
        action_data = fallback_parser.parse_command(enhanced_input)

    # 4. Guard against false positive "help" actions on natural language queries
    if action_data and action_data.get("action") == "help":
        if not any(w in cleaned_input.lower().split() for w in ("help", "commands", "menu", "?", "guide", "h")):
            default_nb = str(SANDBOX_NOTEBOOKS[0]["title"]) if SANDBOX_NOTEBOOKS else "General Research"
            action_data = {
                "action": "ask_question",
                "notebook_name": active_nb or default_nb,
                "question": cleaned_input,
                "response_length": "medium"
            }

    # 5. If action is still error/unknown, treat naturally as a research query
    if not action_data or action_data.get("action") in ("error", "unknown"):
        matched_nb = active_nb
        if not matched_nb:
            for nb in SANDBOX_NOTEBOOKS:
                nb_title = str(nb.get("title", ""))
                nb_words = [w.lower() for w in nb_title.split() if len(w) > 2]
                if any(w in cleaned_input.lower() for w in nb_words):
                    matched_nb = nb_title
                    break
        if not matched_nb and SANDBOX_NOTEBOOKS:
            matched_nb = str(SANDBOX_NOTEBOOKS[0].get("title", "General Research"))

        action_data = {
            "action": "ask_question",
            "notebook_name": matched_nb or "General Research",
            "question": cleaned_input,
            "response_length": "medium"
        }

    # 6. If action is ask_question and notebook_name is missing but active_nb exists
    if action_data.get("action") == "ask_question" and not action_data.get("notebook_name"):
        default_nb = str(SANDBOX_NOTEBOOKS[0]["title"]) if SANDBOX_NOTEBOOKS else "General Research"
        action_data["notebook_name"] = active_nb or default_nb

    # 7. Check if live service is ready or execute sandbox
    if service is not None and handler is not None:
        response = await handler.handle_action(action_data)
        return {
            "response": response,
            "action": action_data.get("action", "unknown"),
            "action_data": action_data,
            "artifact_file": action_data.get("artifact_file"),
            "parser_used": parser_used,
            "connected": True,
        }

    # Execute via Sandbox Handler
    response = await execute_sandbox_action(action_data, enhanced_input)
    return {
        "response": response,
        "action": action_data.get("action", "unknown"),
        "action_data": action_data,
        "artifact_file": action_data.get("artifact_file"),
        "parser_used": parser_used,
        "connected": False,
    }



@app.post("/api/chat")
async def process_chat(req: ChatRequest):
    """Process a natural language user command from Web UI."""
    return await process_chat_internal(req.message, req.active_notebook)


# --- WhatsApp Webhook Endpoints ---

@app.get("/webhook/whatsapp")
@app.get("/api/webhook/whatsapp")
async def verify_whatsapp_webhook(
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token"),
):
    """Meta WhatsApp Cloud API Webhook Verification Endpoint."""
    logger.info(f"Received WhatsApp verification request: mode={hub_mode}, token={hub_verify_token}")
    verified, challenge = whatsapp_bot_service.verify_webhook(hub_mode, hub_verify_token, hub_challenge)
    if verified and challenge:
        return PlainTextResponse(content=challenge, status_code=200)
    raise HTTPException(status_code=403, detail="Verification token mismatch or invalid mode")


@app.post("/webhook/whatsapp")
@app.post("/api/webhook/whatsapp")
async def receive_whatsapp_webhook(request: Request):
    """Receive incoming WhatsApp messages and notifications from Meta Cloud API."""
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Invalid JSON payload in WhatsApp webhook: {e}")
        return JSONResponse(status_code=400, content={"error": "Invalid JSON payload"})

    messages = whatsapp_bot_service.extract_incoming_messages(payload)
    if not messages:
        # Acknowledge status notifications (delivered, read) with 200 OK
        return {"status": "ignored", "detail": "No actionable text messages found"}

    results = []
    for msg in messages:
        res = await whatsapp_bot_service.handle_incoming_message(
            sender_phone=msg["from"],
            message_text=msg["body"],
            user_name=msg.get("name"),
            chat_processor_fn=process_chat_internal,
        )
        results.append(res)

    return {"status": "success", "results": results}


@app.get("/api/whatsapp/status")
async def get_whatsapp_status():
    """Get WhatsApp integration status, active user sessions, and recent deliveries."""
    import json
    bridge_info = {}
    status_file = Path(__file__).resolve().parent.parent / "whatsapp_bridge" / "status.json"
    if status_file.exists():
        try:
            bridge_info = json.loads(status_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    return {
        "status": "online" if (whatsapp_client.is_configured or bridge_info.get("status") == "connected") else "disconnected",
        "cloud_api_configured": whatsapp_client.is_configured,
        "bot_phone_number": WHATSAPP_BOT_PHONE_NUMBER or "Not configured",
        "api_version": WHATSAPP_API_VERSION or "v21.0",
        "active_sessions_count": len(whatsapp_session_manager.list_active_users()),
        "active_sessions": whatsapp_session_manager.list_active_users(),
        "recent_messages_sent": whatsapp_client.sent_messages_log[-10:],
        "bridge_status": bridge_info.get("status", "disconnected"),
        "bridge_user": bridge_info.get("connected_user"),
        "bridge_last_message": bridge_info.get("last_message"),
        "bridge_last_reply": bridge_info.get("last_reply"),
        "pairing_code": bridge_info.get("pairing_code"),
    }


@app.get("/api/whatsapp/bridge-status")
async def get_whatsapp_bridge_status():
    """Get live status of WhatsApp Web Personal Linked Device Bridge."""
    import json
    status_file = Path(__file__).resolve().parent.parent / "whatsapp_bridge" / "status.json"
    if status_file.exists():
        try:
            data = json.loads(status_file.read_text(encoding="utf-8"))
            return {
                "active": data.get("status") == "connected",
                "status": data.get("status", "unknown"),
                "connected_user": data.get("connected_user"),
                "qr_data_url": data.get("qr_data_url"),
                "pairing_code": data.get("pairing_code"),
                "last_message": data.get("last_message"),
                "last_reply": data.get("last_reply"),
            }
        except Exception as e:
            return {"active": False, "status": "error", "error": str(e)}

    return {
        "active": False,
        "status": "not_running",
        "message": "Run 'python run_whatsapp_bridge.py' in a separate terminal to link your personal WhatsApp."
    }


@app.get("/api/whatsapp/qr")
async def get_whatsapp_qr(
    phone: Optional[str] = Query(None, description="Optional phone number override"),
    text: Optional[str] = Query("Hi", description="Prefilled message text"),
    format: Optional[str] = Query("json", description="Output format: 'json' or 'svg'"),
):
    """Generate a WhatsApp Click-to-Chat QR code, or return Linked Device QR if active."""
    import json
    from fastapi.responses import Response
    from app.whatsapp_service import generate_whatsapp_qr

    qr_data = generate_whatsapp_qr(phone_number=phone, prefilled_text=text or "Hi")

    # Check if personal WhatsApp Web bridge is running with a live linked device QR
    status_file = Path(__file__).resolve().parent.parent / "whatsapp_bridge" / "status.json"
    if status_file.exists():
        try:
            bridge_info = json.loads(status_file.read_text(encoding="utf-8"))
            qr_data["bridge_status"] = bridge_info.get("status")
            qr_data["bridge_qr"] = bridge_info.get("qr_data_url")
            qr_data["bridge_user"] = bridge_info.get("connected_user")
        except Exception:
            pass

    if format == "svg":
        return Response(content=qr_data["qr_svg"], media_type="image/svg+xml")
    return qr_data


@app.post("/api/whatsapp/simulate")
async def simulate_whatsapp_message(req: WhatsAppSimulateRequest):
    """Simulate an incoming WhatsApp message and return the exact bot response."""
    phone = req.phone or "+15551002001"
    res = await whatsapp_bot_service.handle_incoming_message(
        sender_phone=phone,
        message_text=req.message,
        user_name=req.name or "Web User",
        chat_processor_fn=process_chat_internal,
    )
    session = whatsapp_session_manager.get_session(phone)
    recent = [m for m in whatsapp_client.sent_messages_log if m.get("recipient_id") == phone]
    latest_reply = res.get("reply") or (recent[-1]["message"] if recent else "Received your message.")
    artifact_file = res.get("artifact_file") or res.get("action_data", {}).get("artifact_file")
    return {
        "success": True,
        "phone": phone,
        "input_message": req.message,
        "reply_text": latest_reply,
        "artifact_file": artifact_file,
        "response_summary": res,
        "session": session,
    }


async def execute_sandbox_action(action_data: Dict[str, Any], raw_query: str) -> str:
    """Execute action in sandbox store with live LLM synthesis for Q&A, summaries, and artifacts."""
    global SANDBOX_NOTEBOOKS
    action: str = str(action_data.get("action", ""))
    raw_nb_name: str = str(action_data.get("notebook_name", "") or "")
    nb_name: str = find_matching_notebook_title(raw_nb_name) if action != "create_notebook" else raw_nb_name

    if action == "help":
        handler_instance = ActionHandler()
        return handler_instance._handle_help()

    elif action == "list_notebooks":
        if not SANDBOX_NOTEBOOKS:
            return "No notebooks found in your account."
        out = "Notebooks in your account:\n"
        for nb in SANDBOX_NOTEBOOKS:
            nb_title_str: str = str(nb.get("title", ""))
            nb_count: int = int(nb.get("sources_count", 0))
            out += f"  • {nb_title_str} ({nb_count} sources)\n"
        return out.rstrip()

    elif action == "create_notebook":
        if not nb_name:
            return "Please specify a notebook name to create."
        if any(str(nb.get("title", "")).lower() == nb_name.lower() for nb in SANDBOX_NOTEBOOKS):
            return f"Notebook '{nb_name}' already exists."
        new_nb: Dict[str, Any] = {"id": f"sb_{len(SANDBOX_NOTEBOOKS) + 1}", "title": nb_name, "sources_count": 0}
        SANDBOX_NOTEBOOKS.append(new_nb)
        SANDBOX_SOURCES[nb_name] = []
        return f"✓ Created notebook: {nb_name}"

    elif action in ("select_notebook", "switch_notebook"):
        matching = [nb for nb in SANDBOX_NOTEBOOKS if nb_name.lower() in str(nb.get("title", "")).lower() or str(nb.get("title", "")).lower() in nb_name.lower()]
        target_name: str = str(matching[0].get("title", nb_name)) if matching else nb_name
        return f"✓ Switched active notebook to: *{target_name}*\n\nYou can now ask questions, add sources, or generate summaries for *{target_name}*."

    elif action == "delete_notebook":
        matching = [nb for nb in SANDBOX_NOTEBOOKS if str(nb.get("title", "")).lower() == nb_name.lower()]
        if not matching:
            return f"✗ Notebook '{nb_name}' not found."
        SANDBOX_NOTEBOOKS = [nb for nb in SANDBOX_NOTEBOOKS if str(nb.get("title", "")).lower() != nb_name.lower()]
        matched_title: str = str(matching[0].get("title", nb_name))
        SANDBOX_SOURCES.pop(matched_title, None)
        return f"✓ Deleted notebook: {nb_name}"

    elif action == "rename_notebook":
        new_name: str = str(action_data.get("new_name", ""))
        for nb in SANDBOX_NOTEBOOKS:
            if str(nb.get("title", "")).lower() == nb_name.lower():
                old: str = str(nb.get("title", ""))
                nb["title"] = new_name
                if old in SANDBOX_SOURCES:
                    SANDBOX_SOURCES[new_name] = SANDBOX_SOURCES.pop(old)
                return f"✓ Renamed notebook '{old}' to '{new_name}'"
        return f"✗ Notebook '{nb_name}' not found."

    elif action == "list_sources":
        sources = SANDBOX_SOURCES.get(nb_name, [])
        if not sources:
            return f"No sources found in '{nb_name}'."
        out = f"Sources in '{nb_name}':\n"
        for s in sources:
            s_title: str = str(s.get("title", ""))
            s_status: str = str(s.get("status", "READY"))
            out += f"  • {s_title} ({s_status})\n"
        return out.rstrip()

    elif action == "add_source":
        src_type: str = str(action_data.get("source_type", "url"))
        src_input: str = str(action_data.get("source_url") or action_data.get("source_text") or action_data.get("file_path", ""))
        title: str = src_input if len(src_input) < 40 else src_input[:37] + "..."
        if nb_name not in SANDBOX_SOURCES:
            SANDBOX_SOURCES[nb_name] = []
        new_src_item: Dict[str, Any] = {
            "id": f"src_{len(SANDBOX_SOURCES[nb_name]) + 1}",
            "title": title,
            "status": "READY",
            "word_count": 1200
        }
        SANDBOX_SOURCES[nb_name].append(new_src_item)
        for nb in SANDBOX_NOTEBOOKS:
            if str(nb.get("title", "")).lower() == nb_name.lower():
                nb["sources_count"] = len(SANDBOX_SOURCES[nb_name])
        return f"✓ Added {src_type} source to {nb_name}"

    elif action == "delete_source":
        src_ident: str = str(action_data.get("source_identifier", ""))
        sources = SANDBOX_SOURCES.get(nb_name, [])
        remaining = [s for s in sources if src_ident.lower() not in str(s.get("title", "")).lower() and src_ident != str(s.get("id", ""))]
        if len(remaining) < len(sources):
            SANDBOX_SOURCES[nb_name] = remaining
            for nb in SANDBOX_NOTEBOOKS:
                if str(nb.get("title", "")).lower() == nb_name.lower():
                    nb["sources_count"] = len(remaining)
            return f"✓ Removed source from {nb_name}"
        return f"✗ Source '{src_ident}' not found in {nb_name}"

    elif action in ("ask_question", "get_summary"):
        question: str = str(action_data.get("question", raw_query))
        sources = SANDBOX_SOURCES.get(nb_name, [])
        source_names_list: List[str] = [str(s.get("title", "")) for s in sources]
        source_names: str = ", ".join(source_names_list) if source_names_list else "Notebook Curated Sources & Notes"

        if llm_service:
            sys_prompt = (
                f"You are the NotebookLM AI Assistant answering a user's question regarding the notebook '{nb_name}'.\n"
                f"Attached notebook sources: {source_names}.\n"
                f"Provide a thorough, highly accurate, and helpful response directly answering the user's specific query.\n"
                f"Guidelines:\n"
                f"- Format clearly with markdown headings, structured bullet points, and bold concepts.\n"
                f"- Add inline citation numbers like [1], [2], [1-3] to simulate notebook source referencing.\n"
                f"- Be specific, practical, and provide detailed scientific / subject-matter facts.\n"
                f"- Include a '💡 Next Steps & Recommendations' section at the end."
            )
            try:
                llm_response = await asyncio.wait_for(
                    asyncio.to_thread(
                        llm_service.chat,
                        [{"role": "user", "content": question}],
                        sys_prompt
                    ),
                    timeout=5.0
                )
                if llm_response and not llm_response.startswith("Error"):
                    return f"**Analysis for `{nb_name}`:**\n\n{llm_response}"
            except Exception:
                pass

        # Fallback domain-aware synthesis
        q_lower = (question + " " + raw_query).lower()

        # 1. Nutrition & Mediterranean Diet
        if any(w in q_lower for w in ["mediterranean", "diet", "nutrition", "food", "healthy", "heart"]):
            if any(w in q_lower for w in ["food", "include", "eat", "what to eat", "list"]):
                return (
                    f"🥗 *Foods Included in the Mediterranean Diet:*\n\n"
                    f"• *Vegetables (Eat Daily):* Tomatoes, spinach, kale, broccoli, cucumbers, bell peppers, eggplant, onions.\n"
                    f"• *Fruits (Daily):* Apples, oranges, bananas, berries, figs, dates, grapes, melons.\n"
                    f"• *Healthy Fats (Primary):* Extra virgin olive oil, whole olives, and avocados.\n"
                    f"• *Whole Grains:* Oats, brown rice, whole-wheat bread & pasta, quinoa, barley.\n"
                    f"• *Nuts & Seeds:* Almonds, walnuts, pistachios, chia seeds, flaxseeds.\n"
                    f"• *Legumes & Beans:* Chickpeas, lentils, black beans, kidney beans, peas.\n"
                    f"• *Fish & Seafood (2-3x / week):* Salmon, sardines, tuna, mackerel, trout (rich in Omega-3).\n"
                    f"• *Poultry & Dairy (Moderate):* Chicken, turkey, eggs, Greek yogurt, feta cheese.\n\n"
                    f"🚫 *Foods to Limit / Avoid:* Red meat, processed meats, refined sugars, sodas, and trans fats.\n\n"
                    f"💡 *Citation [1]:* Evidence-based nutritional guidelines for cardiovascular health & longevity."
                )
            return (
                f"**Analysis for `{nb_name}`: Mediterranean Diet Overview**\n\n"
                f"[1] The *Mediterranean Diet* is an evidence-based nutritional pattern inspired by the traditional eating habits of Mediterranean regions (Greece, Italy, Spain).\n\n"
                f"• *Plant-Forward Base:* High consumption of fresh vegetables, fruits, legumes, whole grains, and nuts.\n"
                f"• *Primary Fat Source:* Extra virgin olive oil rich in monounsaturated fats and polyphenols.\n"
                f"• *Lean Proteins:* Moderate intake of fish and poultry rich in Omega-3 fatty acids.\n"
                f"• *Minimally Processed:* Low intake of red meat, refined sugars, and ultra-processed foods.\n\n"
                f"💡 *Key Benefits [2]:* Strong scientific evidence links this pattern with reduced cardiovascular disease, lower inflammation, and enhanced metabolic longevity."
            )

        # 2. Machine Learning / AI / Mechanics / Engineering (handles typos like 'mechanic learning')
        elif any(w in q_lower for w in [
            "machine learning", "mechanic learning", "mechanics", "neural", "deep learning", "ai",
            "artificial intelligence", "supervised", "algorithm", "reinforcement", "robotics"
        ]):
            return (
                f"**Analysis for `{nb_name}`: Machine Learning & AI Foundations**\n\n"
                f"[1] **Machine Learning (ML)** is a core domain of Artificial Intelligence focused on developing computational algorithms that learn patterns from empirical data and make autonomous predictions without explicit rule-based programming.\n\n"
                f"🔬 **Key Learning Paradigms:**\n"
                f"• **Supervised Learning:** Training models on labeled datasets (e.g., Regression, Classification, Support Vector Machines, Random Forests).\n"
                f"• **Unsupervised Learning:** Discovering hidden structures and clusters in unlabeled data (e.g., K-Means, Principal Component Analysis).\n"
                f"• **Reinforcement Learning & Mechanical Systems:** Agent-based decision making optimizing reward functions in physical robotics and control theory.\n"
                f"• **Deep Learning:** Multi-layered neural network architectures (Transformers, CNNs, RNNs) powering modern vision and Large Language Models.\n\n"
                f"💡 *Key Takeaway [2]:* In modern engineering and mechanics, machine learning is widely deployed for predictive maintenance, robotic locomotion, and generative modeling."
            )

        # 3. Quantum Computing / Physics
        elif any(w in q_lower for w in ["quantum", "qubit", "superposition", "entanglement"]):
            return (
                f"**Analysis for `{nb_name}`: Quantum Computing Overview**\n\n"
                f"[1] **Quantum Computing** leverages the fundamental principles of quantum mechanics—such as *superposition* and *entanglement*—to process complex multidimensional information exponentially faster than classical binary bits.\n\n"
                f"• **Qubits:** Can exist simultaneously in states |0⟩ and |1⟩.\n"
                f"• **Quantum Parallelism:** Solves combinatorial optimization, molecular simulation, and cryptography problems.\n\n"
                f"💡 *Source Reference [2]:* High-performance quantum algorithmic synthesis."
            )

        # 4. General Subject Synthesis
        return (
            f"**Analysis for `{nb_name}`:**\n\n"
            f"[1] Synthesis regarding *\"{question}\"* based on research sources ({source_names}):\n\n"
            f"• **Key Concept:** Analysis indicates verified findings relevant to your query.\n"
            f"• **Detailed Finding:** Core principles, methodology, and contextual insights have been compiled.\n\n"
            f"💡 *Next Steps [2]:* Ingest additional URLs or documents into `{nb_name}` or ask follow-up questions to explore deeper."
        )

    elif action == "generate_artifact":
        atype: str = str(action_data.get("artifact_type", "report"))
        sources = SANDBOX_SOURCES.get(nb_name, [])
        source_names_list = [str(s.get("title", "")) for s in sources]
        source_names = ", ".join(source_names_list) if source_names_list else "Core Ingested Sources"
        
        llm_text: Optional[str] = None
        if llm_service:
            sys_prompt = (
                f"You are NotebookLM Artifact Generator. Generate a high quality {atype} based on the research notebook '{nb_name}' and sources: {source_names}.\n"
                f"Return clean structured text suitable for a {atype} file."
            )
            try:
                content = await asyncio.wait_for(
                    asyncio.to_thread(
                        llm_service.chat,
                        [{"role": "user", "content": f"Generate a detailed {atype} for {nb_name}"}],
                        sys_prompt
                    ),
                    timeout=3.0
                )
                if content and not content.startswith("Error"):
                    llm_text = content
            except Exception:
                pass

        from app.artifact_manager import create_and_store_artifact
        art_info = await create_and_store_artifact(
            notebook_name=nb_name,
            artifact_type=atype,
            llm_content=llm_text,
        )
        action_data["artifact_file"] = art_info
        file_name: str = str(art_info.get("file_name", atype))
        title_str: str = str(art_info.get("title", atype.capitalize()))
        size_kb: float = round(float(art_info.get("size_bytes", 0)) / 1024, 1)
        dl_url: str = str(art_info.get("download_url", ""))
        media_type = str(art_info.get("media_type", "document"))
        if media_type == "video":
            delivery_note = "🎥 *Playable HD Video Overview sent directly below in this chat!*"
        elif media_type == "audio":
            delivery_note = "🎧 *Neural Voice Audio Overview sent directly below in this chat!*"
        elif media_type == "image":
            delivery_note = "🖼️ *Visual Infographic sent directly below in this chat!*"
        else:
            delivery_note = f"📄 *{title_str} file sent directly below in this chat!*"

        return (
            f"✓ *{title_str} Generated Successfully!*\n\n"
            f"📚 *Notebook:* {nb_name}\n"
            f"📁 *File:* `{file_name}` ({size_kb} KB)\n"
            f"{delivery_note}\n\n"
            f"🔗 *Local Download:* {dl_url}"
        )

    elif action == "download_artifact":
        atype = str(action_data.get("artifact_type", "report"))
        from app.artifact_manager import create_and_store_artifact
        art_info = await create_and_store_artifact(notebook_name=nb_name, artifact_type=atype)
        return f"✓ Downloaded {atype} from {nb_name} into {art_info.get('file_path')}"

    # Default fallback: answer the query directly
    return (
        f"**Analysis for `{nb_name}`:**\n\n"
        f"[1] Regarding *\"{raw_query}\"*: Your request has been processed against the active notebook material.\n"
        f"• Verified insights and research synthesis prepared.\n\n"
        f"💡 *Next Steps [2]:* Type 'Show my notebooks' or 'Help' for more actions."
    )


@app.get("/api/notebooks")
async def list_notebooks():
    """List all notebooks in the user's account or sandbox."""
    service, _ = await ensure_service()
    if service and service.client:
        try:
            notebooks = await service.list_notebooks()
            return {"notebooks": notebooks, "mode": "live"}
        except Exception:
            pass

    return {"notebooks": SANDBOX_NOTEBOOKS, "mode": "sandbox"}


@app.post("/api/notebooks")
async def create_notebook(req: CreateNotebookRequest):
    """Create a new notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        result = await service.create_notebook(req.title)
        if result:
            return {"success": True, "notebook": result, "mode": "live"}

    new_nb: Dict[str, Any] = {"id": f"sb_{len(SANDBOX_NOTEBOOKS) + 1}", "title": req.title, "sources_count": 0}
    SANDBOX_NOTEBOOKS.append(new_nb)
    SANDBOX_SOURCES[req.title] = []
    return {"success": True, "notebook": new_nb, "mode": "sandbox"}


@app.delete("/api/notebooks/{notebook_name}")
async def delete_notebook(notebook_name: str):
    """Delete a notebook."""
    global SANDBOX_NOTEBOOKS
    service, _ = await ensure_service()
    if service and service.client:
        success = await service.delete_notebook(notebook_name)
        if success:
            return {"success": True, "deleted": notebook_name, "mode": "live"}

    SANDBOX_NOTEBOOKS = [nb for nb in SANDBOX_NOTEBOOKS if str(nb.get("title", "")).lower() != notebook_name.lower()]
    SANDBOX_SOURCES.pop(notebook_name, None)
    return {"success": True, "deleted": notebook_name, "mode": "sandbox"}


@app.post("/api/notebooks/rename")
async def rename_notebook(req: RenameNotebookRequest):
    """Rename a notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        success = await service.rename_notebook(req.notebook_name, req.new_name)
        if success:
            return {"success": True, "new_name": req.new_name, "mode": "live"}

    for nb in SANDBOX_NOTEBOOKS:
        if str(nb.get("title", "")).lower() == req.notebook_name.lower():
            old: str = str(nb.get("title", ""))
            nb["title"] = req.new_name
            if old in SANDBOX_SOURCES:
                SANDBOX_SOURCES[req.new_name] = SANDBOX_SOURCES.pop(old)
            return {"success": True, "new_name": req.new_name, "mode": "sandbox"}

    raise HTTPException(status_code=404, detail=f"Notebook '{req.notebook_name}' not found")


@app.get("/api/notebooks/{notebook_name}/summary")
async def get_notebook_summary(notebook_name: str):
    """Get overview/summary of a notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        summary = await service.get_notebook_summary(notebook_name)
        if summary:
            return {"notebook_name": notebook_name, "summary": summary, "mode": "live"}

    sources = SANDBOX_SOURCES.get(notebook_name, [])
    source_names_list: List[str] = [str(s.get("title", "")) for s in sources]
    source_names: str = ", ".join(source_names_list) if source_names_list else "Notebook documents"
    if llm_service:
        sys_prompt = f"Provide an executive summary of the research notebook '{notebook_name}' with sources: {source_names}."
        try:
            summary = await asyncio.wait_for(
                asyncio.to_thread(
                    llm_service.chat,
                    [{"role": "user", "content": f"Summarize {notebook_name}"}],
                    sys_prompt
                ),
                timeout=4.0
            )
            if summary and not summary.startswith("Error"):
                return {"notebook_name": notebook_name, "summary": summary, "mode": "sandbox"}
        except Exception:
            pass

    src_text = f"with {len(sources)} attached sources" if sources else "with no sources attached yet"
    summary = f"**{notebook_name}** is an active research notebook {src_text}. It contains curated literature, notes, and synthesized topics ready for deep Q&A."
    return {"notebook_name": notebook_name, "summary": summary, "mode": "sandbox"}


@app.get("/api/notebooks/{notebook_name}/sources")
async def list_sources(notebook_name: str):
    """List sources attached to a notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        sources = await service.list_sources(notebook_name)
        return {"notebook_name": notebook_name, "sources": sources, "mode": "live"}

    sources = SANDBOX_SOURCES.get(notebook_name, [])
    return {"notebook_name": notebook_name, "sources": sources, "mode": "sandbox"}


@app.post("/api/notebooks/{notebook_name}/sources")
async def add_source(notebook_name: str, req: AddSourceRequest):
    """Add a source (URL, YouTube, PDF, or text) to a notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        success = await service.add_source(
            notebook_name=notebook_name,
            source_input=req.source_input,
            source_type=req.source_type,
        )
        if success:
            return {"success": True, "notebook_name": notebook_name, "source_input": req.source_input, "mode": "live"}

    if notebook_name not in SANDBOX_SOURCES:
        SANDBOX_SOURCES[notebook_name] = []

    title: str = req.source_input if len(req.source_input) < 40 else req.source_input[:37] + "..."
    new_src: Dict[str, Any] = {
        "id": f"src_{len(SANDBOX_SOURCES[notebook_name]) + 1}",
        "title": title,
        "status": "READY",
        "word_count": 1650
    }
    SANDBOX_SOURCES[notebook_name].append(new_src)
    for nb in SANDBOX_NOTEBOOKS:
        if str(nb.get("title", "")).lower() == notebook_name.lower():
            nb["sources_count"] = len(SANDBOX_SOURCES[notebook_name])

    return {"success": True, "notebook_name": notebook_name, "source_input": req.source_input, "mode": "sandbox"}


@app.post("/api/notebooks/{notebook_name}/upload-file")
async def upload_file_source(notebook_name: str, file: UploadFile = File(...)):
    """Upload a file to sources/ directory and add it to a notebook."""
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    filename: str = file.filename or "uploaded_file"
    saved_path: Path = SOURCES_DIR / filename

    with open(saved_path, "wb") as f:
        content = await file.read()
        f.write(content)

    service, _ = await ensure_service()
    if service and service.client:
        success = await service.add_source(
            notebook_name=notebook_name,
            source_input=str(saved_path),
            source_type="pdf" if filename.endswith(".pdf") else "file",
        )
        if success:
            return {"success": True, "filename": filename, "path": str(saved_path), "mode": "live"}

    if notebook_name not in SANDBOX_SOURCES:
        SANDBOX_SOURCES[notebook_name] = []

    new_file_src: Dict[str, Any] = {
        "id": f"src_{len(SANDBOX_SOURCES[notebook_name]) + 1}",
        "title": filename,
        "status": "READY",
        "word_count": 2400
    }
    SANDBOX_SOURCES[notebook_name].append(new_file_src)
    for nb in SANDBOX_NOTEBOOKS:
        if str(nb.get("title", "")).lower() == notebook_name.lower():
            nb["sources_count"] = len(SANDBOX_SOURCES[notebook_name])

    return {"success": True, "filename": filename, "path": str(saved_path), "mode": "sandbox"}


@app.delete("/api/notebooks/{notebook_name}/sources/{source_identifier}")
async def delete_source(notebook_name: str, source_identifier: str):
    """Delete a source from a notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        success = await service.delete_source(notebook_name, source_identifier)
        if success:
            return {"success": True, "deleted": source_identifier, "mode": "live"}

    sources = SANDBOX_SOURCES.get(notebook_name, [])
    remaining = [s for s in sources if source_identifier.lower() not in str(s.get("title", "")).lower() and source_identifier != str(s.get("id", ""))]
    SANDBOX_SOURCES[notebook_name] = remaining
    for nb in SANDBOX_NOTEBOOKS:
        if str(nb.get("title", "")).lower() == notebook_name.lower():
            nb["sources_count"] = len(remaining)

    return {"success": True, "deleted": source_identifier, "mode": "sandbox"}


@app.post("/api/notebooks/{notebook_name}/ask")
async def ask_question(notebook_name: str, req: AskQuestionRequest):
    """Ask a direct question to a notebook."""
    service, _ = await ensure_service()
    if service and service.client:
        answer = await service.ask_question(notebook_name, req.question, req.response_length)
        if answer:
            return {"notebook_name": notebook_name, "question": req.question, "answer": answer, "mode": "live"}

    sources = SANDBOX_SOURCES.get(notebook_name, [])
    source_names_list: List[str] = [str(s.get("title", "")) for s in sources]
    source_names: str = ", ".join(source_names_list) if source_names_list else "Curated study documents"
    if llm_service:
        sys_prompt = f"Answer the user's question regarding notebook '{notebook_name}'. Sources: {source_names}. Include markdown formatting and citations [1], [2]."
        try:
            answer = await asyncio.wait_for(
                asyncio.to_thread(
                    llm_service.chat,
                    [{"role": "user", "content": req.question}],
                    sys_prompt
                ),
                timeout=5.0
            )
            if answer and not answer.startswith("Error"):
                return {"notebook_name": notebook_name, "question": req.question, "answer": answer, "mode": "sandbox"}
        except Exception:
            pass

    answer = f"[1] Synthesis for **{notebook_name}** regarding \"{req.question}\" based on {source_names}."
    return {"notebook_name": notebook_name, "question": req.question, "answer": answer, "mode": "sandbox"}


@app.post("/api/notebooks/{notebook_name}/generate")
async def generate_artifact(notebook_name: str, req: GenerateArtifactRequest):
    """Generate a NotebookLM artifact across all supported types."""
    from app.artifact_manager import create_and_store_artifact, normalize_artifact_type
    norm_type = normalize_artifact_type(req.artifact_type)
    service, _ = await ensure_service()
    if service and service.client:
        art_info = await service.generate_and_download_artifact(notebook_name, norm_type)
        if art_info and art_info.get("success"):
            return {"success": True, "notebook_name": notebook_name, "artifact": art_info, "mode": "live"}

    art_info = await create_and_store_artifact(notebook_name, norm_type)
    return {"success": True, "notebook_name": notebook_name, "artifact": art_info, "mode": "sandbox"}


@app.post("/api/notebooks/{notebook_name}/download")
async def download_artifact(notebook_name: str, req: DownloadArtifactRequest):
    """Download a generated artifact to local outputs/ directory."""
    from app.artifact_manager import create_and_store_artifact, normalize_artifact_type
    norm_type = normalize_artifact_type(req.artifact_type)
    service, _ = await ensure_service()
    if service and service.client:
        saved_path = await service.download_artifact(notebook_name, norm_type)
        if saved_path:
            return {"success": True, "notebook_name": notebook_name, "saved_path": saved_path, "mode": "live"}

    art_info = await create_and_store_artifact(notebook_name, norm_type)
    return {"success": True, "notebook_name": notebook_name, "saved_path": art_info.get("file_path"), "mode": "sandbox"}


@app.get("/api/outputs")
async def list_outputs():
    """List all downloaded artifacts in outputs directory."""
    items = []
    if OUTPUTS_DIR.exists():
        for f in OUTPUTS_DIR.rglob("*"):
            if f.is_file():
                rel_path = f.relative_to(OUTPUTS_DIR)
                items.append({
                    "name": f.name,
                    "type": rel_path.parts[0] if len(rel_path.parts) > 1 else "general",
                    "size_bytes": f.stat().st_size,
                    "rel_path": str(rel_path).replace("\\", "/"),
                })
    return {"outputs": items}


@app.get("/api/outputs/download/{file_path:path}")
async def download_output_file(file_path: str):
    """Serve output artifact files directly with proper content-disposition."""
    target_file = OUTPUTS_DIR / file_path
    if not target_file.exists() or not target_file.is_file():
        raise HTTPException(status_code=404, detail=f"File '{file_path}' not found")

    ext = target_file.suffix.lower()
    media_type_map = {
        ".mp3": "audio/mpeg",
        ".mp4": "video/mp4",
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".csv": "text/csv",
        ".json": "application/json",
        ".md": "text/markdown",
        ".txt": "text/plain",
    }
    m_type = media_type_map.get(ext, "application/octet-stream")
    return FileResponse(
        str(target_file),
        media_type=m_type,
        filename=target_file.name,
    )


# --- Static Files & Index ---
STATIC_DIR = PROJECT_ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_index():
    """Serve single-page frontend application."""
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        return JSONResponse({"message": "Frontend static file index.html is being generated..."})
    return FileResponse(index_file)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.web_server:app", host="127.0.0.1", port=8000, reload=True)
