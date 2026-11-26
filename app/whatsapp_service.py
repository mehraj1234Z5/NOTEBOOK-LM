import os
import re
import time
import logging
import asyncio
import base64
import urllib.parse
from typing import Optional, Dict, Any, List, Tuple
from collections import OrderedDict
import requests
import qrcode  # type: ignore
import qrcode.image.svg  # type: ignore

from app.config import (
    WHATSAPP_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID,
    WHATSAPP_BOT_PHONE_NUMBER,
    WHATSAPP_VERIFY_TOKEN,
    WHATSAPP_API_VERSION,
)

logger = logging.getLogger("whatsapp_service")


def generate_whatsapp_qr(phone_number: Optional[str] = None, prefilled_text: str = "Hi") -> Dict[str, Any]:
    """
    Generate a WhatsApp 'Click-to-Chat' direct URL and SVG/Base64 QR code.
    
    Args:
        phone_number: Optional international phone number (e.g. +15551234567 or 15551234567).
        prefilled_text: Starting message text pre-populated when user opens chat.
        
    Returns:
        Dictionary with 'whatsapp_url', 'phone_number', 'prefilled_text', 'qr_svg', and 'qr_data_url'.
    """
    raw_phone = phone_number or WHATSAPP_BOT_PHONE_NUMBER or ""
    clean_phone = re.sub(r"[^\d]", "", raw_phone)
    encoded_text = urllib.parse.quote(prefilled_text or "Hi")

    if clean_phone:
        whatsapp_url = f"https://wa.me/{clean_phone}?text={encoded_text}"
    else:
        whatsapp_url = f"https://wa.me/?text={encoded_text}"

    # Generate vector SVG QR code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
        image_factory=qrcode.image.svg.SvgPathImage,
    )
    qr.add_data(whatsapp_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#128C7E", back_color="#FFFFFF")
    
    svg_bytes = img.to_string()
    svg_str = svg_bytes.decode("utf-8") if isinstance(svg_bytes, bytes) else str(svg_bytes)
    b64_svg = base64.b64encode(svg_str.encode("utf-8")).decode("utf-8")
    data_url = f"data:image/svg+xml;base64,{b64_svg}"

    return {
        "whatsapp_url": whatsapp_url,
        "phone_number": clean_phone or "Not configured",
        "prefilled_text": prefilled_text,
        "qr_svg": svg_str,
        "qr_data_url": data_url,
    }



def format_for_whatsapp(text: str) -> str:
    """
    Format standard Markdown/HTML text for WhatsApp formatting.
    
    WhatsApp supported formatting:
      *bold*
      _italic_
      ~strikethrough~
      ```monospace block```
      `inline code`
    """
    if not text:
        return ""

    out = text

    # Strip HTML tags
    out = re.sub(r"<[^>]+>", "", out)

    # Convert ***bold-italic*** to *_bold-italic_*
    out = re.sub(r"\*\*\*(.*?)\*\*\*", r"*_\1_*", out)

    # Convert **bold** or __bold__ to *bold*
    out = re.sub(r"\*\*(.*?)\*\*", r"*\1*", out)
    out = re.sub(r"__(.*?)__", r"*\1*", out)

    # Headings #, ##, ### to *HEADING*
    out = re.sub(r"^#{1,6}\s*(.*?)$", r"*\1*", out, flags=re.MULTILINE)

    # Convert bullet points * or - to unicode bullet •
    out = re.sub(r"^\s*[\*\-]\s+", r"• ", out, flags=re.MULTILINE)

    # Normalize excessive blank lines
    out = re.sub(r"\n{3,}", "\n\n", out)

    return out.strip()


def chunk_message(text: str, max_length: int = 3900) -> List[str]:
    """
    Split text into chunks smaller than max_length, preserving paragraph boundaries.
    WhatsApp max message length is 4096 characters.
    """
    if len(text) <= max_length:
        return [text]

    chunks = []
    paragraphs = text.split("\n\n")
    current_chunk = ""

    for p in paragraphs:
        if len(current_chunk) + len(p) + 2 <= max_length:
            current_chunk = f"{current_chunk}\n\n{p}" if current_chunk else p
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            # If a single paragraph is larger than max_length, split by line or hard cut
            if len(p) > max_length:
                lines = p.split("\n")
                sub_chunk = ""
                for line in lines:
                    if len(sub_chunk) + len(line) + 1 <= max_length:
                        sub_chunk = f"{sub_chunk}\n{line}" if sub_chunk else line
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk.strip())
                        sub_chunk = line
                if sub_chunk:
                    chunks.append(sub_chunk.strip())
                current_chunk = ""
            else:
                current_chunk = p

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks if chunks else [text]


class WhatsAppClient:
    """Client for interacting with the Meta WhatsApp Business Cloud API."""

    def __init__(
        self,
        token: Optional[str] = None,
        phone_number_id: Optional[str] = None,
        api_version: Optional[str] = None,
    ):
        self.token = token or WHATSAPP_TOKEN
        self.phone_number_id = phone_number_id or WHATSAPP_PHONE_NUMBER_ID
        self.api_version = api_version or WHATSAPP_API_VERSION or "v21.0"
        self.base_url = f"https://graph.facebook.com/{self.api_version}"
        self.sent_messages_log: List[Dict[str, Any]] = []

    @property
    def is_configured(self) -> bool:
        """Check if live credentials are configured."""
        return bool(self.token and self.phone_number_id and not self.token.startswith("your_"))

    async def send_text_message(self, recipient_id: str, message: str) -> Dict[str, Any]:
        """
        Send a text message to a WhatsApp user (runs in background thread).
        Automatically formats markdown and chunks messages > 4000 chars.
        """
        formatted_text = format_for_whatsapp(message)
        chunks = chunk_message(formatted_text)

        results = []
        for i, chunk in enumerate(chunks):
            res = await asyncio.to_thread(self._send_single_chunk, recipient_id, chunk)
            results.append(res)
            # Brief delay between multi-part chunks
            if len(chunks) > 1 and i < len(chunks) - 1:
                await asyncio.sleep(0.5)

        return {
            "success": all(r.get("success", False) for r in results),
            "recipient_id": recipient_id,
            "chunks_count": len(chunks),
            "results": results,
        }

    def _send_single_chunk(self, recipient_id: str, text_body: str) -> Dict[str, Any]:
        """Synchronously send a single text payload to Meta WhatsApp Cloud API."""
        record: Dict[str, Any] = {
            "to": recipient_id,
            "text": text_body,
            "timestamp": time.time(),
        }

        if not self.is_configured:
            # Mock / Dry-run mode for local development and tests
            logger.info(f"[WHATSAPP DRY-RUN] Message to {recipient_id}:\n{text_body}")
            record["status"] = "dry_run"
            record["success"] = True
            self.sent_messages_log.append(record)
            return {"success": True, "mode": "dry_run", "to": recipient_id, "text": text_body}

        url = f"{self.base_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient_id,
            "type": "text",
            "text": {
                "preview_url": False,
                "body": text_body,
            },
        }

        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=12)
            data = resp.json() if resp.text else {}
            if resp.status_code in (200, 201):
                logger.info(f"WhatsApp message successfully sent to {recipient_id}: {data}")
                record["status"] = "delivered"
                record["success"] = True
                record["response"] = data
                self.sent_messages_log.append(record)
                return {"success": True, "data": data}
            else:
                logger.error(f"WhatsApp API Error ({resp.status_code}): {resp.text}")
                record["status"] = "error"
                record["success"] = False
                record["error"] = data
                self.sent_messages_log.append(record)
                return {"success": False, "status_code": resp.status_code, "error": data}
        except Exception as e:
            logger.error(f"Failed to connect to WhatsApp API: {e}", exc_info=True)
            record["status"] = "exception"
            record["success"] = False
            record["error"] = str(e)
            self.sent_messages_log.append(record)
            return {"success": False, "error": str(e)}

    async def send_media_file(
        self,
        recipient_id: str,
        artifact_info: Dict[str, Any],
        caption: str = "",
    ) -> Dict[str, Any]:
        """
        Send a real artifact file (audio, video, document, image) to a WhatsApp recipient.
        """
        media_type = artifact_info.get("media_type", "document")
        file_path = artifact_info.get("file_path", "")
        file_name = artifact_info.get("file_name", "artifact")
        download_url = artifact_info.get("download_url", "")
        mime_type = artifact_info.get("mime_type", "application/octet-stream")

        return await asyncio.to_thread(
            self._send_media_payload,
            recipient_id,
            media_type,
            file_path,
            file_name,
            download_url,
            mime_type,
            caption,
        )

    def _send_media_payload(
        self,
        recipient_id: str,
        media_type: str,
        file_path: str,
        file_name: str,
        download_url: str,
        mime_type: str,
        caption: str = "",
    ) -> Dict[str, Any]:
        """Synchronously send a media payload to WhatsApp Cloud API."""
        record: Dict[str, Any] = {
            "to": recipient_id,
            "media_type": media_type,
            "file_name": file_name,
            "file_path": file_path,
            "timestamp": time.time(),
        }

        if not self.is_configured:
            logger.info(f"[WHATSAPP DRY-RUN] Media {media_type.upper()} '{file_name}' to {recipient_id} (Path: {file_path})")
            record["status"] = "dry_run"
            record["success"] = True
            self.sent_messages_log.append(record)
            return {
                "success": True,
                "mode": "dry_run",
                "to": recipient_id,
                "media_type": media_type,
                "file_name": file_name,
                "file_path": file_path,
            }

        url = f"{self.base_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

        # Build WhatsApp Cloud API media payload
        # When hosted, link is used; if local only, caption provides direct link
        media_obj: Dict[str, Any] = {"link": download_url}
        if media_type == "document":
            media_obj["filename"] = file_name
            if caption:
                media_obj["caption"] = caption
        elif media_type in ("video", "image") and caption:
            media_obj["caption"] = caption

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient_id,
            "type": media_type,
            media_type: media_obj,
        }

        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=20)
            data = resp.json() if resp.text else {}
            if resp.status_code in (200, 201):
                logger.info(f"WhatsApp {media_type} successfully sent to {recipient_id}: {data}")
                record["status"] = "delivered"
                record["success"] = True
                record["response"] = data
                self.sent_messages_log.append(record)
                return {"success": True, "data": data}
            else:
                logger.error(f"WhatsApp Media API Error ({resp.status_code}): {resp.text}")
                record["status"] = "error"
                record["success"] = False
                record["error"] = data
                self.sent_messages_log.append(record)
                return {"success": False, "status_code": resp.status_code, "error": data}
        except Exception as e:
            logger.error(f"Failed to send media to WhatsApp API: {e}", exc_info=True)
            record["status"] = "exception"
            record["success"] = False
            record["error"] = str(e)
            self.sent_messages_log.append(record)
            return {"success": False, "error": str(e)}


class WhatsAppSessionManager:
    """Manages multi-user conversational state and active notebook selection per WhatsApp phone number."""

    def __init__(self, ttl_seconds: int = 86400):
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self.ttl_seconds = ttl_seconds

    def get_session(self, user_phone: str) -> Dict[str, Any]:
        """Get or initialize user session state."""
        now = time.time()
        if user_phone not in self._sessions:
            self._sessions[user_phone] = {
                "user_phone": user_phone,
                "active_notebook": None,
                "user_name": None,
                "history": [],
                "created_at": now,
                "last_active": now,
            }
        else:
            self._sessions[user_phone]["last_active"] = now

        return self._sessions[user_phone]

    def set_active_notebook(self, user_phone: str, notebook_name: str) -> None:
        """Update active notebook for a specific WhatsApp user."""
        session = self.get_session(user_phone)
        session["active_notebook"] = notebook_name
        logger.info(f"User {user_phone} active notebook set to '{notebook_name}'")

    def get_active_notebook(self, user_phone: str) -> Optional[str]:
        """Get the currently selected notebook for a user."""
        return self.get_session(user_phone).get("active_notebook")

    def set_user_name(self, user_phone: str, name: str) -> None:
        """Store user's WhatsApp profile name."""
        session = self.get_session(user_phone)
        session["user_name"] = name

    def add_history(self, user_phone: str, role: str, text: str) -> None:
        """Append message to user's conversation history."""
        session = self.get_session(user_phone)
        session["history"].append({
            "role": role,
            "text": text,
            "timestamp": time.time(),
        })
        # Keep last 20 messages
        if len(session["history"]) > 20:
            session["history"] = session["history"][-20:]

    def list_active_users(self) -> List[Dict[str, Any]]:
        """List summary of active user sessions."""
        return [
            {
                "user_phone": phone,
                "active_notebook": s.get("active_notebook"),
                "user_name": s.get("user_name"),
                "messages_count": len(s.get("history", [])),
                "last_active": s.get("last_active"),
            }
            for phone, s in self._sessions.items()
        ]

    def clear(self) -> None:
        """Reset all sessions (useful for tests)."""
        self._sessions.clear()


class WhatsAppBotService:
    """Coordinates parsing Meta webhooks, session handling, NotebookLM execution, and replies."""

    def __init__(
        self,
        client: Optional[WhatsAppClient] = None,
        session_manager: Optional[WhatsAppSessionManager] = None,
    ):
        self.client = client or WhatsAppClient()
        self.session_manager = session_manager or WhatsAppSessionManager()
        self._processed_msg_ids: OrderedDict[str, float] = OrderedDict()
        self._max_cached_ids = 1000

    def verify_webhook(self, mode: Optional[str], token: Optional[str], challenge: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Verify incoming GET challenge from Meta Developer Portal.
        """
        expected_token = WHATSAPP_VERIFY_TOKEN
        if mode == "subscribe" and token == expected_token:
            logger.info("WhatsApp webhook verification successful.")
            return True, challenge
        logger.warning(f"WhatsApp webhook verification failed. Token mismatch or bad mode: mode={mode}")
        return False, None

    def extract_incoming_messages(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract valid user text messages from Meta Cloud API incoming webhook payload.
        Filters out status notifications (delivered, read, sent).
        """
        extracted = []
        try:
            entry_list = payload.get("entry", [])
            for entry in entry_list:
                changes = entry.get("changes", [])
                for change in changes:
                    value = change.get("value", {})
                    contacts = value.get("contacts", [])
                    contact_map = {c.get("wa_id"): c.get("profile", {}).get("name") for c in contacts if "wa_id" in c}
                    
                    messages = value.get("messages", [])
                    for msg in messages:
                        msg_type = msg.get("type")
                        msg_id = msg.get("id")
                        sender_phone = msg.get("from")

                        # Deduplication check
                        if msg_id and msg_id in self._processed_msg_ids:
                            logger.debug(f"Skipping duplicate message {msg_id}")
                            continue

                        if msg_id:
                            self._processed_msg_ids[msg_id] = time.time()
                            if len(self._processed_msg_ids) > self._max_cached_ids:
                                self._processed_msg_ids.popitem(last=False)

                        if msg_type == "text":
                            text_body = msg.get("text", {}).get("body", "").strip()
                            if text_body and sender_phone:
                                extracted.append({
                                    "id": msg_id,
                                    "from": sender_phone,
                                    "name": contact_map.get(sender_phone, "User"),
                                    "body": text_body,
                                    "timestamp": msg.get("timestamp"),
                                })
                        elif msg_type in ("image", "document", "audio", "video"):
                            extracted.append({
                                "id": msg_id,
                                "from": sender_phone,
                                "name": contact_map.get(sender_phone, "User"),
                                "body": f"[{msg_type.upper()} Attachment received - text commands are supported]",
                                "timestamp": msg.get("timestamp"),
                                "is_media": True,
                            })
        except Exception as e:
            logger.error(f"Error extracting messages from WhatsApp webhook: {e}", exc_info=True)

        return extracted

    async def handle_incoming_message(
        self,
        sender_phone: str,
        message_text: str,
        user_name: Optional[str] = None,
        chat_processor_fn: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Process incoming text from a WhatsApp user, query NotebookLM/ActionHandler, and send reply.
        """
        session = self.session_manager.get_session(sender_phone)
        if user_name:
            self.session_manager.set_user_name(sender_phone, user_name)

        self.session_manager.add_history(sender_phone, "user", message_text)
        cleaned = message_text.strip()
        lower = cleaned.lower()

        # 1. Handle Greetings (Hi / Hello / Hey / Start / Good Morning)
        greetings_list = ("hi", "hello", "hey", "start", "hola", "salam", "assalamualikum", "assalamualaikum", "good morning", "good evening", "how are you")
        if lower in greetings_list or any(lower.startswith(g) and len(lower.split()) <= 3 for g in ("hi", "hello", "hey", "good morning")):
            greeting_name = user_name or "there"
            active_nb = session.get("active_notebook") or "General Research (Type 'Show my notebooks')"
            welcome_msg = (
                f"👋 *Hello {greeting_name}! How may I assist you today?*\n\n"
                f"I am your *NotebookLM AI Assistant*. I can answer questions across your research, create notebooks, add web URLs, or generate study summaries.\n\n"
                f"📚 *Active Notebook:* {active_nb}\n\n"
                f"💡 *You can ask or command:*\n"
                f"• *\"What is Mediterranean diet?\"* — Ask any question\n"
                f"• *\"Show my notebooks\"* — List your workspaces\n"
                f"• *\"Create notebook Health & Nutrition\"* — New notebook\n"
                f"• *\"Add https://... to {active_nb}\"* — Add source\n"
                f"• *\"Summarize {active_nb}\"* — Get key insights\n"
                f"• *\"Help\"* — Full command guide\n\n"
                f"How can I help you right now?"
            )
            # Realistic 1-second typing delay
            await asyncio.sleep(1.0)
            self.session_manager.add_history(sender_phone, "bot", welcome_msg)
            await self.client.send_text_message(sender_phone, welcome_msg)
            return {"status": "replied", "type": "greeting", "reply": welcome_msg}

        # 2. Handle Help Command
        if lower in ("help", "?", "commands", "menu"):
            help_msg = (
                f"📖 *NotebookLM WhatsApp Command Guide*\n\n"
                f"*1. Ask Any Question:* (Automated Q&A)\n"
                f"• `What is Mediterranean diet?`\n"
                f"• `Explain how transformers work`\n"
                f"• `Ask Health Research about heart health`\n\n"
                f"*2. Notebook Management:*\n"
                f"• `Show my notebooks`\n"
                f"• `Create notebook AI Research`\n"
                f"• `Rename notebook OldName to NewName`\n"
                f"• `Delete notebook AI Research`\n\n"
                f"*3. Adding Sources & Ingestion:*\n"
                f"• `Add https://example.com/article to AI Research`\n"
                f"• `Add https://youtube.com/watch?v=... to AI Research`\n"
                f"• `List sources in AI Research`\n\n"
                f"*4. Synthesis & Study Artifacts:*\n"
                f"• `Summarize AI Research`\n"
                f"• `Generate report for AI Research`\n"
                f"• `Generate quiz for AI Research`\n\n"
                f"💡 *Tip:* Ask any question directly — the assistant will synthesize answers from your research sources!"
            )
            # Realistic 1-second typing delay
            await asyncio.sleep(1.0)
            self.session_manager.add_history(sender_phone, "bot", help_msg)
            await self.client.send_text_message(sender_phone, help_msg)
            return {"status": "replied", "type": "help", "reply": help_msg}

        # 3. Route Query to Chat / NotebookLM Engine
        bot_response = ""
        action_data: Dict[str, Any] = {}
        result: Optional[Dict[str, Any]] = None
        try:
            if chat_processor_fn:
                # Use provided backend chat handler with user's active notebook
                active_nb = session.get("active_notebook")
                result = await chat_processor_fn(cleaned, active_nb)
                bot_response = result.get("response", "") if result else ""
                action_data = result.get("action_data", {}) if result else {}
                
                # Context updates based on action
                if result:
                    action = result.get("action")
                    nb_name = action_data.get("notebook_name") or action_data.get("title")
                    if action in ("create_notebook", "select_notebook", "switch_notebook", "ask_question", "get_summary", "add_source", "list_sources", "generate_artifact") and nb_name:
                        self.session_manager.set_active_notebook(sender_phone, nb_name)
            else:
                bot_response = f"Received your query: '{cleaned}'."
        except Exception as e:
            logger.error(f"Error processing WhatsApp query: {e}", exc_info=True)
            bot_response = f"⚠️ *Error processing your query:* {str(e)}\nPlease try again or type *help*."

        if not bot_response:
            bot_response = "I couldn't process that command. Type *help* to see available commands."

        # Realistic 1-second typing delay before replying
        await asyncio.sleep(1.0)
        self.session_manager.add_history(sender_phone, "bot", bot_response)
        send_result = await self.client.send_text_message(sender_phone, bot_response)

        # If an artifact file was generated, transmit the media file directly
        media_send_result = None
        artifact_info = action_data.get("artifact_file") or (result.get("artifact_file") if result else None)
        if artifact_info:
            caption = f"📚 *{action_data.get('notebook_name', 'NotebookLM')}* • {artifact_info.get('title', 'Generated Artifact')}"
            media_send_result = await self.client.send_media_file(
                recipient_id=sender_phone,
                artifact_info=artifact_info,
                caption=caption,
            )

        return {
            "status": "replied",
            "reply": bot_response,
            "action_data": action_data,
            "artifact_file": artifact_info,
            "send_result": send_result,
            "media_send_result": media_send_result,
        }


# Global Singleton Instances
whatsapp_client = WhatsAppClient()
whatsapp_session_manager = WhatsAppSessionManager()
whatsapp_bot_service = WhatsAppBotService(whatsapp_client, whatsapp_session_manager)
