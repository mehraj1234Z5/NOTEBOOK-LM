"""Test the LLM service command parsing."""
import sys
import asyncio
from app.config import OPENROUTER_API_KEY, LLM_MODEL
from app.llm_service import LLMService

def test_llm_parsing():
    """Test LLM command parsing."""
    llm = LLMService(OPENROUTER_API_KEY, LLM_MODEL)
    
    test_commands = [
        "Create a notebook called Diabetes Research",
        "Add https://www.wikipedia.org to Diabetes Research",
        "Summarize the sources in Diabetes Research",
        "Generate report for Diabetes Research",
        "List my notebooks",
    ]
    
    print("Testing LLM Command Parsing:")
    print("=" * 60)
    
    for command in test_commands:
        print(f"\nInput: {command}")
        try:
            action = llm.parse_command(command)
            print(f"Parsed: {action}")
        except Exception as e:
            print(f"Error: {e}")
    
    print("\n" + "=" * 60)
    print("LLM parsing test completed!")

if __name__ == "__main__":
    test_llm_parsing()
