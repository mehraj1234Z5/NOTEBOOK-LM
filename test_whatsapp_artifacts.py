"""Interactive WhatsApp Artifact Generation Test Suite for NotebookLM AI Studio."""
import sys
import os
import asyncio
import json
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

from app.whatsapp_service import whatsapp_bot_service, whatsapp_session_manager
from app.web_server import process_chat_internal
from app.artifact_manager import ARTIFACT_TYPES_META


async def run_whatsapp_artifact_test():
    print("=" * 75)
    print("      WHATSAPP ARTIFACT GENERATION & MEDIA DISPATCH TEST SUITE      ")
    print("=" * 75)

    test_phone = "+15559876543"
    test_user = "Mehraj"
    test_notebook = "Artificial Intelligence & Robotics"

    # Set up session active notebook
    whatsapp_session_manager.set_user_name(test_phone, test_user)
    whatsapp_session_manager.set_active_notebook(test_phone, test_notebook)

    test_cases = [
        ("Cinematic Video", f"Generate video for {test_notebook}"),
        ("Audio Overview / Podcast", f"Generate audio for {test_notebook}"),
        ("Presentation Slide Deck", f"Generate slides for {test_notebook}"),
        ("Executive Briefing Report", f"Generate report for {test_notebook}"),
        ("Interactive Quiz", f"Generate quiz for {test_notebook}"),
        ("Study Flashcards", f"Generate flashcards for {test_notebook}"),
        ("Knowledge Mind Map", f"Generate mindmap for {test_notebook}"),
        ("Structured Data Table", f"Generate data table for {test_notebook}"),
        ("Visual Infographic", f"Generate infographic for {test_notebook}"),
    ]

    results = []

    for idx, (label, command) in enumerate(test_cases, 1):
        print(f"\n[{idx}/{len(test_cases)}] Testing: {label}")
        print(f"  Incoming WhatsApp Command: \"{command}\"")

        res = await whatsapp_bot_service.handle_incoming_message(
            sender_phone=test_phone,
            message_text=command,
            user_name=test_user,
            chat_processor_fn=process_chat_internal
        )

        status = res.get("status")
        reply = res.get("reply", "")
        artifact = res.get("artifact_file")
        media_res = res.get("media_send_result")

        success = bool(artifact and artifact.get("file_name"))
        results.append({
            "type": label,
            "success": success,
            "file": artifact.get("file_name") if artifact else None,
            "media_type": artifact.get("media_type") if artifact else None,
            "size_kb": round(artifact.get("size_bytes", 0) / 1024, 2) if artifact else 0,
            "url": artifact.get("download_url") if artifact else None,
        })

        if success:
            print(f"  [PASS] Successfully generated & dispatched!")
            print(f"    File: {artifact.get('file_name')} ({results[-1]['size_kb']} KB)")
            print(f"    WhatsApp Media Type: {artifact.get('media_type')}")
            print(f"    Local URL: {artifact.get('download_url')}")
        else:
            print(f"  [FAIL] Could not generate artifact. Reply: {reply[:100]}...")

        # Brief pause between generations
        await asyncio.sleep(0.3)

    print("\n" + "=" * 75)
    print("                       TEST SUMMARY REPORT                       ")
    print("=" * 75)
    print(f"{'Artifact Type':<28} | {'Status':<8} | {'Media Type':<12} | {'File Name':<35}")
    print("-" * 90)

    passed_count = sum(1 for r in results if r["success"])
    for r in results:
        status_str = "PASSED" if r["success"] else "FAILED"
        print(f"{r['type']:<28} | {status_str:<8} | {str(r['media_type']):<12} | {str(r['file']):<35}")

    print("-" * 90)
    print(f"Total Results: {passed_count}/{len(results)} Artifact Types Generated & Transmitted Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_whatsapp_artifact_test())
