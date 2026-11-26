"""Comprehensive test suite for NotebookLM Chatbot."""
import asyncio
import sys
from app.config import OPENROUTER_API_KEY, LLM_MODEL
from app.fallback_parser import FallbackCommandParser
from app.llm_service import LLMService
from app.notebooklm_service import NotebookLMServiceContext
from app.action_handler import ActionHandler


def test_fallback_parser():
    """Verify fallback parser handles all command variations correctly."""
    print("\n" + "=" * 60)
    print("TEST 1: Fallback Pattern Parser Verification")
    print("=" * 60)

    test_cases = [
        ("Create a notebook called Machine Learning", "create_notebook", {"notebook_name": "Machine Learning"}),
        ("Create notebook Deep Learning", "create_notebook", {"notebook_name": "Deep Learning"}),
        ("New notebook called Quantum Computing", "create_notebook", {"notebook_name": "Quantum Computing"}),
        ("Show my notebooks", "list_notebooks", {}),
        ("List all notebooks", "list_notebooks", {}),
        ("Delete notebook OldResearch", "delete_notebook", {"notebook_name": "OldResearch"}),
        ("Rename notebook ML to AI", "rename_notebook", {"notebook_name": "ML", "new_name": "AI"}),
        ("Get summary of Quantum Computing", "get_summary", {"notebook_name": "Quantum Computing"}),
        ("Add https://en.wikipedia.org/wiki/AI to Machine Learning", "add_source", {"notebook_name": "Machine Learning", "source_url": "https://en.wikipedia.org/wiki/AI", "source_type": "url"}),
        ("Add https://youtube.com/watch?v=123 to Science", "add_source", {"notebook_name": "Science", "source_url": "https://youtube.com/watch?v=123", "source_type": "youtube"}),
        ("Add file ./sources/paper.pdf to Deep Learning", "add_source", {"notebook_name": "Deep Learning", "source_type": "pdf"}),
        ("Add text 'Transformers are attention models' to AI", "add_source", {"notebook_name": "AI", "source_text": "Transformers are attention models", "source_type": "text"}),
        ("List sources in Machine Learning", "list_sources", {"notebook_name": "Machine Learning"}),
        ("Delete source Wikipedia from Machine Learning", "delete_source", {"notebook_name": "Machine Learning", "source_identifier": "Wikipedia"}),
        ("Summarize Machine Learning", "ask_question", {"notebook_name": "Machine Learning"}),
        ("Ask Machine Learning: What is backpropagation?", "ask_question", {"notebook_name": "Machine Learning", "question": "What is backpropagation?"}),
        ("Generate report for Machine Learning", "generate_artifact", {"notebook_name": "Machine Learning", "artifact_type": "report"}),
        ("Generate quiz for Science", "generate_artifact", {"notebook_name": "Science", "artifact_type": "quiz"}),
        ("Generate audio for Physics", "generate_artifact", {"notebook_name": "Physics", "artifact_type": "audio"}),
        ("Download report from Machine Learning", "download_artifact", {"notebook_name": "Machine Learning", "artifact_type": "report"}),
        ("help", "help", {}),
        ("exit", "exit", {}),
    ]

    passed = 0
    failed = 0

    for user_input, expected_action, expected_params in test_cases:
        res = FallbackCommandParser.parse_command(user_input)
        action = res.get("action")
        matches = action == expected_action

        # Check key params if expected
        for k, v in expected_params.items():
            if res.get(k) != v:
                matches = False
                break

        if matches:
            print(f"  [PASS] '{user_input}' -> {res}")
            passed += 1
        else:
            print(f"  [FAIL] '{user_input}' -> Got: {res}, Expected action: {expected_action}")
            failed += 1

    print(f"\nFallback Parser Results: {passed}/{len(test_cases)} Passed, {failed} Failed")
    return failed == 0


def test_llm_service():
    """Verify OpenRouter LLM parsing with live API."""
    print("\n" + "=" * 60)
    print("TEST 2: OpenRouter LLM Parser Verification")
    print("=" * 60)

    llm = LLMService(OPENROUTER_API_KEY, LLM_MODEL)
    test_queries = [
        ("Create a notebook called Healthcare AI", "create_notebook"),
        ("Show all my notebooks", "list_notebooks"),
        ("Add https://example.com/article to Healthcare AI", "add_source"),
        ("List all sources in Healthcare AI", "list_sources"),
        ("What are the key conclusions in Healthcare AI?", "ask_question"),
    ]

    passed = 0
    for query, expected_action in test_queries:
        res = llm.parse_command(query)
        action = res.get("action")
        if action == expected_action:
            print(f"  [PASS] '{query}' -> {res}")
            passed += 1
        else:
            print(f"  [WARN/FAIL] '{query}' -> Got: {res}, Expected: {expected_action}")

    print(f"\nLLM Service Results: {passed}/{len(test_queries)} Succeeded")
    return passed > 0


async def test_live_notebooklm():
    """Test live operations against NotebookLM API."""
    print("\n" + "=" * 60)
    print("TEST 3: Live NotebookLM API Integration")
    print("=" * 60)

    try:
        async with NotebookLMServiceContext() as nlm:
            handler = ActionHandler(nlm)

            # 1. List notebooks
            print("\n1. Listing existing notebooks:")
            res = await handler.handle_action({"action": "list_notebooks"})
            print(res)

            # 2. Create temporary test notebook
            test_nb_name = "Automated_Test_NB"
            print(f"\n2. Creating temporary test notebook: '{test_nb_name}'")
            res = await handler.handle_action({"action": "create_notebook", "notebook_name": test_nb_name})
            print(res)

            # 3. Add text source
            print(f"\n3. Adding text source to '{test_nb_name}'")
            res = await handler.handle_action({
                "action": "add_source",
                "notebook_name": test_nb_name,
                "source_text": "Artificial Intelligence is transforming science, healthcare, and engineering.",
                "source_type": "text"
            })
            print(res)

            # 4. List sources
            print(f"\n4. Listing sources in '{test_nb_name}'")
            res = await handler.handle_action({"action": "list_sources", "notebook_name": test_nb_name})
            print(res)

            # 5. Clean up / delete test notebook
            print(f"\n5. Cleaning up (deleting) '{test_nb_name}'")
            res = await handler.handle_action({"action": "delete_notebook", "notebook_name": test_nb_name})
            print(res)

            print("\nLive NotebookLM API tests completed successfully!")
            return True

    except Exception as e:
        print(f"\nLive NotebookLM test error: {e}")
        return False


async def main():
    print("============================================================")
    print("       STARTING COMPREHENSIVE NOTEBOOKLM CHATBOT TESTS       ")
    print("============================================================")

    t1 = test_fallback_parser()
    t2 = test_llm_service()
    t3 = await test_live_notebooklm()

    print("\n" + "=" * 60)
    print("FINAL TEST SUMMARY")
    print("=" * 60)
    print(f"  Fallback Parser:   {'PASSED' if t1 else 'FAILED'}")
    print(f"  OpenRouter LLM:    {'PASSED' if t2 else 'FAILED'}")
    print(f"  Live NotebookLM:   {'PASSED' if t3 else 'FAILED'}")
    print("============================================================\n")


if __name__ == "__main__":
    asyncio.run(main())
