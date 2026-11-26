"""Frontend and Web Server Integration Test Suite for NotebookLM AI Studio."""
import sys
import json
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

BASE_URL = "http://127.0.0.1:8000"
_test_client = None
_use_test_client = None


def get_client():
    global _test_client, _use_test_client
    if _use_test_client is None:
        try:
            req = urllib.request.Request(f"{BASE_URL}/api/whatsapp/status", method="GET")
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status == 200:
                    _use_test_client = False
                    print("  [INFO] Connected to live web server on http://127.0.0.1:8000\n")
        except Exception:
            _use_test_client = True
            print("  [INFO] Using in-process FastAPI TestClient for frontend test suite...\n")
            from fastapi.testclient import TestClient
            from app.web_server import app
            _test_client = TestClient(app)
    return _test_client if _use_test_client else None


def make_request(path: str, method: str = "GET", data: dict = None):
    client = get_client()
    if client is not None:
        # Use TestClient
        try:
            if method.upper() == "GET":
                resp = client.get(path)
            elif method.upper() == "POST":
                resp = client.post(path, json=data)
            elif method.upper() == "DELETE":
                resp = client.delete(path)
            else:
                resp = client.request(method, path, json=data)
            
            content_type = resp.headers.get("content-type", "")
            if "application/json" in content_type:
                try:
                    return resp.status_code, resp.json()
                except Exception:
                    return resp.status_code, resp.text
            return resp.status_code, resp.text
        except Exception as e:
            return 500, {"error": str(e)}

    # Use HTTP Request to live server
    url = f"{BASE_URL}{path}"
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


def run_tests():
    print("=" * 70)
    print("      NOTEBOOKLM AI STUDIO - FRONTEND INTEGRATION TEST SUITE")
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

    # 1. Static Assets
    print("\n1. Testing Static Assets & HTML Delivery:")
    status, res = make_request("/")
    assert_test("GET / (Index HTML)", status == 200 and "<!DOCTYPE html>" in res)

    status, res = make_request("/static/styles.css")
    assert_test("GET /static/styles.css", status == 200 and "--primary:" in res)

    status, res = make_request("/static/app.js")
    assert_test("GET /static/app.js", status == 200 and "NotebookLM AI Studio" in res)

    # 2. Status & Health
    print("\n2. Testing System Status API:")
    status, res = make_request("/api/status")
    assert_test("GET /api/status", status == 200 and "status" in res and "llm_model" in res, str(res))

    # 3. Notebooks CRUD
    print("\n3. Testing Notebooks Operations:")
    status, res = make_request("/api/notebooks")
    assert_test("GET /api/notebooks", status == 200 and "notebooks" in res, str(res))

    test_nb = "Automated Frontend Test NB"
    status, res = make_request("/api/notebooks", method="POST", data={"title": test_nb})
    assert_test(f"POST /api/notebooks (Create '{test_nb}')", status == 200 and res.get("success") is True, str(res))

    renamed_nb = "Automated Frontend Test NB Renamed"
    status, res = make_request("/api/notebooks/rename", method="POST", data={"notebook_name": test_nb, "new_name": renamed_nb})
    assert_test(f"POST /api/notebooks/rename (Rename to '{renamed_nb}')", status == 200 and res.get("success") is True, str(res))

    # 4. Sources Operations
    print("\n4. Testing Sources Operations:")
    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/sources")
    assert_test("GET /api/notebooks/{nb}/sources", status == 200 and "sources" in res, str(res))

    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/sources", method="POST", data={"source_type": "url", "source_input": "https://en.wikipedia.org/wiki/Deep_learning"})
    assert_test("POST /api/notebooks/{nb}/sources (Add URL)", status == 200 and res.get("success") is True, str(res))

    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/sources", method="POST", data={"source_type": "text", "source_input": "Deep learning architectures include transformers and CNNs."})
    assert_test("POST /api/notebooks/{nb}/sources (Add Note Text)", status == 200 and res.get("success") is True, str(res))

    # 5. Q&A and Summary
    print("\n5. Testing AI Q&A and Summarization:")
    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/summary")
    assert_test("GET /api/notebooks/{nb}/summary", status == 200 and "summary" in res, str(res))

    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/ask", method="POST", data={"question": "What architectures are mentioned?"})
    assert_test("POST /api/notebooks/{nb}/ask", status == 200 and "answer" in res, str(res))

    # 6. Artifact Generation & Outputs
    print("\n6. Testing Artifact Studio & Outputs:")
    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/generate", method="POST", data={"artifact_type": "report"})
    assert_test("POST /api/notebooks/{nb}/generate (Executive Briefing)", status == 200 and res.get("success") is True, str(res))

    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}/download", method="POST", data={"artifact_type": "report"})
    assert_test("POST /api/notebooks/{nb}/download", status == 200 and res.get("success") is True, str(res))

    status, res = make_request("/api/outputs")
    assert_test("GET /api/outputs", status == 200 and "outputs" in res, str(res))

    # 7. Natural Language Chat
    print("\n7. Testing Conversational Chat & Command Parsing:")
    chat_commands = [
        "Show my notebooks",
        f"Summarize {renamed_nb}",
        "help",
    ]
    for cmd in chat_commands:
        status, res = make_request("/api/chat", method="POST", data={"message": cmd, "active_notebook": renamed_nb})
        assert_test(f"POST /api/chat ('{cmd}')", status == 200 and "response" in res and res.get("response") != "", str(res))

    # 8. Clean up created notebook
    print("\n8. Cleaning Up:")
    status, res = make_request(f"/api/notebooks/{urllib.parse.quote(renamed_nb)}", method="DELETE")
    assert_test(f"DELETE /api/notebooks/{renamed_nb}", status == 200 and res.get("success") is True, str(res))

    print("\n" + "=" * 70)
    print(f"TEST RESULTS: {passed} PASSED, {failed} FAILED (Total: {passed + failed})")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
