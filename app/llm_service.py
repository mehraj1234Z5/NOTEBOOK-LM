"""OpenRouter LLM Service for processing natural language commands."""
import json
import logging
import re
import requests
from typing import Optional, List, Dict, Any
from app.config import FALLBACK_MODELS

logger = logging.getLogger(__name__)


class LLMService:
    """Service for interacting with OpenRouter LLM API with fallback capabilities."""

    def __init__(self, api_key: Optional[str] = None, model: str = "minimax/minimax-m3:free"):
        """
        Initialize the LLM service.
        
        Args:
            api_key: OpenRouter API key (optional)
            model: Model ID to use from OpenRouter
        """
        self.api_key = api_key or ""
        self.model = model
        self.models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]
        self.base_url = "https://openrouter.ai/api/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/yourname/notebooklm-chatbot",
            "X-Title": "NotebookLM Chatbot",
        }

    def _extract_json_from_text(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract and parse JSON object from LLM response text."""
        text = text.strip()
        
        # 1. Direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 2. Markdown code block extraction
        if "```" in text:
            blocks = re.findall(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
            for block in blocks:
                try:
                    return json.loads(block.strip())
                except json.JSONDecodeError:
                    continue

        # 3. Find first { ... } block
        brace_match = re.search(r"\{[\s\S]*\}", text)
        if brace_match:
            try:
                return json.loads(brace_match.group(0).strip())
            except json.JSONDecodeError:
                pass

        # 4. Tool call / python function call format: func_name(key='val')
        func_match = re.search(r"(\w+)\s*\((.*?)\)", text)
        if func_match:
            action_name = func_match.group(1)
            args_str = func_match.group(2)
            res = {"action": action_name}
            for k, v in re.findall(r"(\w+)\s*=\s*['\"]([^'\"]*)['\"]", args_str):
                res[k] = v
            if action_name in ("get_summary", "ask_question", "create_notebook", "list_notebooks", "delete_notebook", "rename_notebook", "add_source", "list_sources", "generate_artifact", "download_artifact"):
                return res

        return None

    def parse_command(self, user_input: str) -> dict:
        """
        Parse user input and extract structured action information using OpenRouter LLM.
        
        Args:
            user_input: Natural language command from user
            
        Returns:
            Dictionary with action type and parameters
        """
        system_prompt = """You are an accurate command parser for a NotebookLM AI assistant.
Analyze the user's natural language command and extract the action and parameters.
Return ONLY valid JSON (no extra text, no markdown wrappers, no commentary).

Supported actions and parameters:
1. create_notebook: Create a new notebook
   Parameters: {"action": "create_notebook", "notebook_name": "Name"}

2. list_notebooks: List all notebooks
   Parameters: {"action": "list_notebooks"}

3. delete_notebook: Delete a notebook
   Parameters: {"action": "delete_notebook", "notebook_name": "Name"}

4. rename_notebook: Rename a notebook
   Parameters: {"action": "rename_notebook", "notebook_name": "OldName", "new_name": "NewName"}

5. get_summary: Get summary/overview of a notebook
   Parameters: {"action": "get_summary", "notebook_name": "Name"}

6. add_source: Add URL, document, or text to a notebook
   Parameters: {"action": "add_source", "notebook_name": "Name", "source_url": "URL", "source_type": "url|youtube|pdf|text"}
   (or "source_text": "Text content" or "source_file": "path/to/file")

7. list_sources: List all sources in a notebook
   Parameters: {"action": "list_sources", "notebook_name": "Name"}

8. delete_source: Delete a source from a notebook
   Parameters: {"action": "delete_source", "notebook_name": "Name", "source_identifier": "ID or title"}

9. ask_question: Ask any question, inquiry, or request explanation/synthesis (e.g., "what is...", "tell me about...", "explain...", typos like "mechanic learning")
   Parameters: {"action": "ask_question", "notebook_name": "Name or empty", "question": "Question text"}

10. generate_artifact: Generate reports, study guides, audio, video, slides, infographics, quizzes, flashcards, mind maps, data tables
    Parameters: {"action": "generate_artifact", "notebook_name": "Name", "artifact_type": "report|study_guide|audio|video|slides|infographic|quiz|flashcards|mindmap|data_table"}

11. download_artifact: Download generated artifact
    Parameters: {"action": "download_artifact", "notebook_name": "Name", "artifact_type": "report|study_guide|audio|video|slides|infographic|quiz|flashcards|mindmap|data_table"}

12. help: Show help guide (ONLY for explicit commands like "help", "?", "commands", "menu")
    Parameters: {"action": "help"}

13. exit: Exit chatbot
    Parameters: {"action": "exit"}

CRITICAL RULES:
- If the user asks a question (e.g. "Tell me what is mechanic learning", "What is Mediterranean diet", "Explain AI"), you MUST return action: "ask_question". NEVER return action: "help" for a question!
- If the user does not mention a notebook in a question, leave notebook_name empty "".

Example inputs and outputs:
- "Create a notebook called Health Research" -> {"action": "create_notebook", "notebook_name": "Health Research"}
- "Show my notebooks" -> {"action": "list_notebooks"}
- "Add https://example.com to Health Research" -> {"action": "add_source", "notebook_name": "Health Research", "source_url": "https://example.com", "source_type": "url"}
- "Tell me what is mechanic learning" -> {"action": "ask_question", "notebook_name": "", "question": "Tell me what is machine learning"}
- "What is Mediterranean diet" -> {"action": "ask_question", "notebook_name": "", "question": "What is Mediterranean diet"}
- "Summarize Health Research" -> {"action": "ask_question", "notebook_name": "Health Research", "question": "Summarize the key points in this notebook"}
- "Generate a quiz for Health Research" -> {"action": "generate_artifact", "notebook_name": "Health Research", "artifact_type": "quiz"}
- "Help" -> {"action": "help"}
"""

        last_error = None

        # Try primary model with fast 2.5s timeout to guarantee instant WhatsApp response
        for model_id in self.models_to_try[:1]:
            try:
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json={
                        "model": model_id,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_input},
                        ],
                        "temperature": 0.0,
                        "max_tokens": 400,
                    },
                    timeout=2.5,
                )

                if response.status_code == 200:
                    result = response.json()
                    content = result["choices"][0]["message"]["content"].strip()
                    parsed = self._extract_json_from_text(content)
                    if parsed and "action" in parsed:
                        return parsed
                else:
                    last_error = f"Status {response.status_code}"

            except requests.RequestException as e:
                last_error = str(e)
                continue

        return {"action": "error", "error": last_error or "LLM parse skipped"}

    def chat(self, messages: list, system_prompt: Optional[str] = None) -> str:
        """
        Send a message to the LLM and get a response with multi-model fallback.
        """
        request_messages = messages.copy()
        if system_prompt:
            request_messages.insert(0, {"role": "system", "content": system_prompt})

        last_err = "No response"
        for model_id in self.models_to_try[:1]:
            try:
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json={
                        "model": model_id,
                        "messages": request_messages,
                        "temperature": 0.7,
                        "max_tokens": 1000,
                    },
                    timeout=3.5,
                )
                if response.status_code == 200:
                    result = response.json()
                    choices = result.get("choices", [])
                    if choices:
                        content = choices[0].get("message", {}).get("content", "")
                        if content and content.strip():
                            return content.strip()
                elif response.status_code == 429:
                    logger.warning(f"OpenRouter model {model_id} rate limited (429), switching to local synthesis")
                    break
                else:
                    last_err = f"Status {response.status_code}: {response.text[:100]}"
                    continue
            except requests.RequestException as e:
                last_err = str(e)
                logger.warning(f"OpenRouter model {model_id} request error: {e}")
                continue

        return f"Error: Unable to connect to LLM service ({last_err})"

