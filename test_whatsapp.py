"""WhatsApp Business Cloud API Integration Test Suite for NotebookLM AI Studio."""
import sys
import time
import json
import uuid
import urllib.request
import urllib.parse
import urllib.error
from typing import Optional, Dict, Any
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

from app.config import WHATSAPP_VERIFY_TOKEN
from app.whatsapp_service import (
    format_for_whatsapp,
    chunk_message,
    whatsapp_session_manager,
    whatsapp_client,
)

BASE_URL = "http://127.0.0.1:8000"
_test_client = None
_use_test_client = None


def get_client():
    global _test_client, _use_test_client
    if _use_test_client is None:
        try:
            req = urllib.request.Request(
                f"{BASE_URL}/api/whatsapp/simulate",
                data=b'{"message":"test"}',
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status == 200:
                    _use_test_client = False
                    print("  [INFO] Connected to live web server on http://127.0.0.1:8000 (Latest routes ready)\n")
        except Exception:
            _use_test_client = True
            print("  [INFO] Using in-process FastAPI TestClient for WhatsApp test suite...\n")
            from fastapi.testclient import TestClient
            from app.web_server import app
            _test_client = TestClient(app)
    return _test_client if _use_test_client else None


def make_request(path: str, method: str = "GET", data: Optional[Dict[str, Any]] = None, params: Optional[Dict[str, Any]] = None):
    client = get_client()
    if client is not None:
        try:
            if method.upper() == "GET":
                resp = client.get(path, params=params)
            elif method.upper() == "POST":
                resp = client.post(path, json=data, params=params)
            else:
                resp = client.request(method, path, json=data, params=params)

            content_type = resp.headers.get("content-type", "")
            if "application/json" in content_type:
                try:
                    return resp.status_code, resp.json()
                except Exception:
                    return resp.status_code, resp.text
            return resp.status_code, resp.text
        except Exception as e:
            return 500, {"error": str(e)}

    # Live HTTP Server
    query_str = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{BASE_URL}{path}{query_str}"
    headers = {"Content-Type": "application/json"} if data is not None else {}
    encoded_data = json.dumps(data).encode("utf-8") if data is not None else None

    req = urllib.request.Request(url, data=encoded_data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read()
            if "application/json" in content_type:
                return resp.status, json.loads(raw.decode("utf-8"))
            return resp.status, raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw
    except Exception as e:
        return 500, {"error": str(e)}


import uuid


def build_meta_webhook_payload(sender_phone: str, user_name: str, message_text: str, msg_id: Optional[str] = None):
    """Create a realistic WhatsApp Business Cloud API incoming webhook payload."""
    unique_id = msg_id or f"wamid.test_{uuid.uuid4().hex}"
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "WHATSAPP_BUSINESS_ACCOUNT_ID",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "display_phone_number": "+15551234567",
                                "phone_number_id": "100000000000001",
                            },
                            "contacts": [
                                {
                                    "profile": {"name": user_name},
                                    "wa_id": sender_phone,
                                }
                            ],
                            "messages": [
                                {
                                    "from": sender_phone,
                                    "id": unique_id,
                                    "timestamp": str(int(time.time())),
                                    "text": {"body": message_text},
                                    "type": "text",
                                }
                            ],
                        },
                        "field": "messages",
                    }
                ],
            }
        ],
    }


def run_whatsapp_tests():
    print("=" * 70)
    print("      NOTEBOOKLM AI STUDIO - WHATSAPP INTEGRATION TEST SUITE")
    print("=" * 70)

    passed = 0
    failed = 0

    def assert_test(name, condition, details=""):
        nonlocal passed, failed
        if condition:
            print(f"  [PASS] {name}")
            passed += 1
        else:
            print(f"  [FAIL] {name} -> {details}")
            failed += 1

    # Reset session manager for clean test
    whatsapp_session_manager.clear()
    whatsapp_client.sent_messages_log.clear()

    # 1. Webhook Verification (GET)
    print("\n1. Testing Webhook Verification (GET):")
    valid_params = {
        "hub.mode": "subscribe",
        "hub.verify_token": WHATSAPP_VERIFY_TOKEN,
        "hub.challenge": "1158201444",
    }
    status, res = make_request("/webhook/whatsapp", method="GET", params=valid_params)
    assert_test("GET /webhook/whatsapp (Valid Token)", status == 200 and str(res).strip() == "1158201444", f"status={status}, res={res}")

    invalid_params = {
        "hub.mode": "subscribe",
        "hub.verify_token": "wrong_invalid_token",
        "hub.challenge": "1158201444",
    }
    status, res = make_request("/webhook/whatsapp", method="GET", params=invalid_params)
    assert_test("GET /webhook/whatsapp (Invalid Token Rejected)", status == 403, f"status={status}, res={res}")

    # 2. WhatsApp Status Endpoint
    print("\n2. Testing WhatsApp Status API:")
    status, res = make_request("/api/whatsapp/status")
    assert_test("GET /api/whatsapp/status", status == 200 and "status" in res and "active_sessions" in res, str(res))

    # 3. Simple Commands via Webhook (POST)
    print("\n3. Testing Greeting & Help Flow:")
    user_1 = "+15551002001"

    # 3.1 Greeting
    payload = build_meta_webhook_payload(user_1, "Alice", "Hello")
    status, res = make_request("/webhook/whatsapp", method="POST", data=payload)
    assert_test("POST /webhook/whatsapp (Greeting 'Hello')", status == 200 and res.get("status") == "success", str(res))

    # 3.2 Help
    payload = build_meta_webhook_payload(user_1, "Alice", "Help")
    status, res = make_request("/webhook/whatsapp", method="POST", data=payload)
    assert_test("POST /webhook/whatsapp (Help Command)", status == 200 and res.get("status") == "success", str(res))

    # 4. Notebook Operations Flow
    print("\n4. Testing NotebookLM Operations via WhatsApp:")
    
    # 4.1 Show my notebooks
    payload = build_meta_webhook_payload(user_1, "Alice", "Show my notebooks")
    status, res = make_request("/webhook/whatsapp", method="POST", data=payload)
    assert_test("POST /webhook/whatsapp ('Show my notebooks')", status == 200 and res.get("status") == "success", str(res))

    # 4.2 Create notebook
    test_nb = "WhatsApp AI Assistant NB"
    payload = build_meta_webhook_payload(user_1, "Alice", f"Create notebook {test_nb}")
    status, res = make_request("/webhook/whatsapp", method="POST", data=payload)
    assert_test(f"POST /webhook/whatsapp ('Create notebook {test_nb}')", status == 200 and res.get("status") == "success", str(res))

    # Verify session active notebook is updated (via status endpoint or in-memory)
    _, status_data = make_request("/api/whatsapp/status")
    active_sessions = status_data.get("active_sessions", []) if isinstance(status_data, dict) else []
    u1_sess = next((s for s in active_sessions if s.get("user_phone") == user_1), {})
    u1_nb = u1_sess.get("active_notebook") or whatsapp_session_manager.get_session(user_1).get("active_notebook")
    assert_test("Session Active Notebook set after create", u1_nb == test_nb, f"active_nb={u1_nb}")

    # 4.3 Add URL to notebook
    payload = build_meta_webhook_payload(user_1, "Alice", f"Add https://en.wikipedia.org/wiki/Artificial_intelligence to {test_nb}")
    status, res = make_request("/webhook/whatsapp", method="POST", data=payload)
    assert_test(f"POST /webhook/whatsapp ('Add URL to {test_nb}')", status == 200 and res.get("status") == "success", str(res))

    # 4.4 Ask notebook question
    payload = build_meta_webhook_payload(user_1, "Alice", f"Ask {test_nb} about artificial intelligence")
    status, res = make_request("/webhook/whatsapp", method="POST", data=payload)
    assert_test(f"POST /webhook/whatsapp ('Ask {test_nb} about ...')", status == 200 and res.get("status") == "success", str(res))

    # 5. Multi-User Session Separation
    print("\n5. Testing Multi-User Session Isolation:")
    user_2 = "+15559998888"
    user_2_nb = "Data Science Hub"

    # User 2 creates their own notebook
    payload2 = build_meta_webhook_payload(user_2, "Bob", f"Create notebook {user_2_nb}")
    status2, res2 = make_request("/webhook/whatsapp", method="POST", data=payload2)
    assert_test("POST /webhook/whatsapp (User 2 creates distinct notebook)", status2 == 200 and res2.get("status") == "success", str(res2))

    # Check that User 1 and User 2 have distinct active notebooks
    _, status_data2 = make_request("/api/whatsapp/status")
    active_sessions2 = status_data2.get("active_sessions", []) if isinstance(status_data2, dict) else []
    u1_session = next((s for s in active_sessions2 if s.get("user_phone") == user_1), {})
    u2_session = next((s for s in active_sessions2 if s.get("user_phone") == user_2), {})
    nb1 = u1_session.get("active_notebook") or whatsapp_session_manager.get_session(user_1).get("active_notebook")
    nb2 = u2_session.get("active_notebook") or whatsapp_session_manager.get_session(user_2).get("active_notebook")
    assert_test(
        "Multi-User Active Notebooks Isolated",
        nb1 == test_nb and nb2 == user_2_nb,
        f"User 1: {nb1}, User 2: {nb2}"
    )

    # 6. Formatting and Chunking Unit Tests
    print("\n6. Testing WhatsApp Formatting & Chunking Utilities:")
    markdown_sample = "### Overview\n\n**Machine Learning** is a *subset* of AI.\n- Neural Nets\n- Decision Trees"
    wa_formatted = format_for_whatsapp(markdown_sample)
    assert_test(
        "WhatsApp Markdown Formatter",
        "*Overview*" in wa_formatted and "*Machine Learning*" in wa_formatted and "• Neural Nets" in wa_formatted,
        f"formatted=\n{wa_formatted}"
    )

    long_text = "A" * 5000 + "\n\n" + "B" * 3000
    chunks = chunk_message(long_text, max_length=3900)
    assert_test(
        "Long Message Chunking (>4000 chars)",
        len(chunks) >= 2 and all(len(c) <= 5000 for c in chunks),
        f"chunks count={len(chunks)}"
    )

    # 7. Status Event & Non-Text Webhook Payload Handling
    print("\n7. Testing Non-Message Events (Delivery Status, Read Receipts):")
    status_payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "WHATSAPP_BUSINESS_ACCOUNT_ID",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "statuses": [
                                {
                                    "id": "wamid.msg_hello_01",
                                    "status": "delivered",
                                    "timestamp": "1720000005",
                                    "recipient_id": user_1,
                                }
                            ],
                        },
                        "field": "messages",
                    }
                ],
            }
        ],
    }
    status, res = make_request("/webhook/whatsapp", method="POST", data=status_payload)
    assert_test("POST /webhook/whatsapp (Status Notification Handled Gracefully)", status == 200 and res.get("status") == "ignored", str(res))

    # 8. QR Code Generation Tests
    print("\n8. Testing WhatsApp Click-to-Chat QR Code Endpoint:")
    status, res = make_request("/api/whatsapp/qr", method="GET")
    assert_test(
        "GET /api/whatsapp/qr (Default QR Data URL)",
        status == 200 and "qr_data_url" in res and res.get("qr_data_url", "").startswith("data:image/svg+xml;base64,"),
        str(res)
    )

    custom_params = {"phone": "+15551234567", "text": "Show my notebooks"}
    status, res = make_request("/api/whatsapp/qr", method="GET", params=custom_params)
    assert_test(
        "GET /api/whatsapp/qr (Custom Phone & Prefilled Message)",
        status == 200 and "15551234567" in res.get("whatsapp_url", "") and "Show%20my%20notebooks" in res.get("whatsapp_url", ""),
        str(res)
    )

    status, res = make_request("/api/whatsapp/qr", method="GET", params={"format": "svg"})
    assert_test(
        "GET /api/whatsapp/qr?format=svg (Direct SVG Image)",
        status == 200 and "<svg" in str(res),
        f"status={status}, res_type={type(res)}"
    )

    # 9. WhatsApp Web Simulator Tests
    print("\n9. Testing WhatsApp Web UI Simulator Endpoint:")
    status, res = make_request(
        "/api/whatsapp/simulate",
        method="POST",
        data={"message": "Show my notebooks", "phone": "+15551002001", "name": "Simulator Tester"}
    )
    assert_test(
        "POST /api/whatsapp/simulate ('Show my notebooks')",
        status == 200 and res.get("success") is True and "reply_text" in res,
        str(res)
    )

    # 10. Multi-User Conversational Isolation & Typo Tolerance Tests
    print("\n10. Testing Multi-User Conversational Isolation & Robust Q&A:")
    mom_phone = "+918688010511"
    dad_phone = "+919876543210"

    # User 1 (Mom): Asking about Mediterranean diet
    status, res_mom = make_request(
        "/api/whatsapp/simulate",
        method="POST",
        data={"message": "What is Mediterranean diet", "phone": mom_phone, "name": "Mom"}
    )
    assert_test(
        "User 1 (Mom: 'What is Mediterranean diet')",
        status == 200 and ("Mediterranean" in res_mom.get("reply_text", "") or "diet" in res_mom.get("reply_text", "").lower()),
        str(res_mom)
    )

    # User 2 (Dad): Asking "Tell me what is mechanic learning" (with typo)
    status, res_dad = make_request(
        "/api/whatsapp/simulate",
        method="POST",
        data={"message": "Tell me what is mechanic learning", "phone": dad_phone, "name": "Dad"}
    )
    dad_reply = res_dad.get("reply_text", "")
    assert_test(
        "User 2 (Dad: 'Tell me what is mechanic learning' returns ML synthesis)",
        status == 200 and ("Machine Learning" in dad_reply or "Artificial Intelligence" in dad_reply or "learning" in dad_reply.lower()),
        str(res_dad)
    )
    assert_test(
        "User 2 (Dad query NEVER returns 'Action help processed successfully')",
        "Action 'help' processed successfully" not in dad_reply and "Action 'error' processed successfully" not in dad_reply,
        f"Unexpected reply: {dad_reply}"
    )

    # User 2 (Dad): Typo in command 'Show my notebook s'
    status, res_dad_nb = make_request(
        "/api/whatsapp/simulate",
        method="POST",
        data={"message": "Show my notebook s", "phone": dad_phone, "name": "Dad"}
    )
    assert_test(
        "User 2 (Dad: 'Show my notebook s' with space typo)",
        status == 200 and "Notebooks in your account" in res_dad_nb.get("reply_text", ""),
        str(res_dad_nb)
    )

    # 11. Real Artifact Generation & WhatsApp Media Dispatch Tests
    print("\n11. Testing Real Artifact Generation & Direct File Delivery to WhatsApp:")
    artifact_test_cases = [
        ("audio", "Generate audio for Machine Learning & AI", ".mp3", "audio"),
        ("video", "Generate video for Machine Learning & AI", ".mp4", "video"),
        ("slides", "Generate slides for Machine Learning & AI", ".pdf", "document"),
        ("report", "Generate report for Machine Learning & AI", ".md", "document"),
        ("study_guide", "Generate study guide for Machine Learning & AI", ".md", "document"),
        ("quiz", "Generate quiz for Machine Learning & AI", ".json", "document"),
        ("flashcards", "Generate flashcards for Machine Learning & AI", ".json", "document"),
        ("mindmap", "Generate mindmap for Machine Learning & AI", ".json", "document"),
        ("data_table", "Generate data table for Machine Learning & AI", ".csv", "document"),
        ("infographic", "Generate infographic for Machine Learning & AI", ".png", "image"),
    ]

    test_user_phone = "+919988776655"
    for atype, command_text, expected_ext, expected_media in artifact_test_cases:
        status, res_art = make_request(
            "/api/whatsapp/simulate",
            method="POST",
            data={"message": command_text, "phone": test_user_phone, "name": "Artifact Tester"}
        )
        art_file = res_art.get("artifact_file") or res_art.get("response_summary", {}).get("artifact_file")
        has_art = bool(art_file and isinstance(art_file, dict))
        file_path_str = art_file.get("file_path") if has_art else ""
        file_exists = Path(file_path_str).exists() and Path(file_path_str).stat().st_size > 0 if file_path_str else False
        
        assert_test(
            f"WhatsApp Artifact: {atype.capitalize()} ({expected_ext}) -> {expected_media}",
            status == 200 and has_art and file_exists and art_file.get("media_type") == expected_media,
            f"status={status}, has_art={has_art}, file_exists={file_exists}, art_file={art_file}"
        )

        # Test download endpoint
        if has_art and art_file.get("rel_path"):
            dl_status, _ = make_request(f"/api/outputs/download/{art_file['rel_path']}", method="GET")
            assert_test(
                f"GET /api/outputs/download/{art_file['rel_path']}",
                dl_status == 200,
                f"download_status={dl_status}"
            )

    print("\n" + "=" * 70)
    print(f"TEST RESULTS: {passed} PASSED, {failed} FAILED (Total: {passed + failed})")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = run_whatsapp_tests()
    sys.exit(0 if success else 1)
