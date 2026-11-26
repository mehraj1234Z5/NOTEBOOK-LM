"""Fallback pattern-based command parser for NotebookLM Chatbot."""
import re
from typing import Dict, Any, Optional


class FallbackCommandParser:
    """Pattern-based command parser that works offline without any LLM."""

    @staticmethod
    def _clean_name(name: str) -> str:
        """Strip enclosing quotes, excess whitespace, and artifact words."""
        if not name:
            return ""
        name = name.strip()
        # Remove surrounding quotes
        if (name.startswith('"') and name.endswith('"')) or (name.startswith("'") and name.endswith("'")):
            name = name[1:-1].strip()
        # Remove leading "called" or "named" if still caught
        name = re.sub(r'^(?:called|named)\s+', '', name, flags=re.IGNORECASE).strip()
        # Remove trailing "notebook" if caught
        name = re.sub(r'\s+notebook$', '', name, flags=re.IGNORECASE).strip()
        return name

    @classmethod
    def parse_command(cls, user_input: str) -> Dict[str, Any]:
        """
        Parse user input using regex and pattern matching.
        
        Args:
            user_input: Natural language command from user
            
        Returns:
            Dictionary with action type and parameters
        """
        if not user_input:
            return {"action": "error", "error": "Empty input"}

        # Remove "You: " prefix if present
        if user_input.startswith("You: "):
            user_input = user_input[5:]

        raw_text = user_input.strip()
        text = raw_text.lower()

        # 1. Exit commands
        if text in ("exit", "quit", "bye", "q"):
            return {"action": "exit"}

        # 2. Help commands
        if text in ("help", "?", "commands", "h") or text.startswith("help ") or "what can you do" in text:
            return {"action": "help"}

        # 3. List Notebooks
        if (
            re.search(r'^(?:list|show|display|get|view)\s+(?:all\s+)?(?:my\s+)?notebook\s*s?\b', text)
            or text in ("list notebooks", "show notebooks", "notebooks", "my notebooks", "show my notebooks", "show my notebook s", "list notebook s")
            or "what notebooks" in text
        ):
            return {"action": "list_notebooks"}

        # 4. Create Notebook
        if re.search(r'\b(?:create|new|make)\s+(?:a\s+)?notebook\b', text):
            # Try: "Create a notebook called/named <name>"
            match = re.search(r'(?:create|new|make)\s+(?:a\s+)?notebook\s+(?:called|named)\s+["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
            if match:
                return {"action": "create_notebook", "notebook_name": cls._clean_name(match.group(1))}
            # Try: "Create notebook <name>"
            match = re.search(r'(?:create|new|make)\s+(?:a\s+)?notebook\s+["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
            if match:
                return {"action": "create_notebook", "notebook_name": cls._clean_name(match.group(1))}

        # 5. Delete Notebook
        if re.search(r'\b(?:delete|remove|destroy|drop)\s+(?:the\s+)?notebook\b', text):
            match = re.search(r'(?:delete|remove|destroy|drop)\s+(?:the\s+)?(?:notebook\s+)?(?:called|named\s+)?["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
            if match:
                return {"action": "delete_notebook", "notebook_name": cls._clean_name(match.group(1))}

        # 6. Rename Notebook
        if re.search(r'\b(?:rename)\s+(?:notebook\s+)?', text):
            match = re.search(r'rename\s+(?:notebook\s+)?["\']?([^"\']+?)["\']?\s+to\s+["\']?([^"\']+?)["\']?$', raw_text, re.IGNORECASE)
            if match:
                return {
                    "action": "rename_notebook",
                    "notebook_name": cls._clean_name(match.group(1)),
                    "new_name": cls._clean_name(match.group(2))
                }

        # 6.5 Switch / Select Active Notebook (e.g., "Switch to Health & Nutrition", "Use notebook Machine Learning")
        if re.search(r'\b(?:switch|select|use|change|set)\s+(?:to\s+)?(?:active\s+)?(?:notebook\s+)?', text) and not any(w in text for w in ["source", "delete", "create", "make", "generate"]):
            match = re.search(r'(?:switch|select|use|change|set)\s+(?:to\s+)?(?:active\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?$', raw_text, re.IGNORECASE)
            if match:
                nb = cls._clean_name(match.group(1))
                if nb and len(nb.split()) <= 6:
                    return {
                        "action": "select_notebook",
                        "notebook_name": nb
                    }

        # 7. List Sources in a notebook
        if re.search(r'\b(?:list|show|display|get)\s+(?:all\s+)?sources\b', text) or re.search(r'\bwhat sources\b', text):
            match = re.search(r'(?:in|for|of|from)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
            if match:
                return {"action": "list_sources", "notebook_name": cls._clean_name(match.group(1))}

        # 8. Delete Source from a notebook
        if re.search(r'\b(?:delete|remove)\s+source\b', text):
            match = re.search(r'(?:delete|remove)\s+source\s+["\']?([^"\']+?)["\']?\s+(?:from|in)\s+(?:notebook\s+)?["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
            if match:
                return {
                    "action": "delete_source",
                    "source_identifier": match.group(1).strip(),
                    "notebook_name": cls._clean_name(match.group(2))
                }

        # 9. Add Source (URL, YouTube, PDF file, Text)
        if re.search(r'\badd\b', text):
            # Check for URL
            url_match = re.search(r'https?://[^\s"\']+', raw_text)
            if url_match:
                url = url_match.group(0)
                # Find target notebook: "to <notebook>" or "in <notebook>"
                target_match = re.search(r'(?:to|in|into)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?$', raw_text, re.IGNORECASE)
                if target_match:
                    nb_name = cls._clean_name(target_match.group(1))
                    source_type = "youtube" if ("youtube.com" in url or "youtu.be" in url) else "url"
                    return {
                        "action": "add_source",
                        "notebook_name": nb_name,
                        "source_url": url,
                        "source_type": source_type
                    }

            # Check for local file path (.pdf, .txt, .md, .docx)
            file_match = re.search(r'(?:file\s+)?([A-Za-z0-9_./\\-]+\.(?:pdf|txt|md|docx|csv))\b', raw_text, re.IGNORECASE)
            if file_match and (" to " in text or " in " in text):
                file_path = file_match.group(1)
                target_match = re.search(r'(?:to|in|into)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?$', raw_text, re.IGNORECASE)
                if target_match:
                    return {
                        "action": "add_source",
                        "notebook_name": cls._clean_name(target_match.group(1)),
                        "source_file": file_path,
                        "source_type": "pdf" if file_path.endswith(".pdf") else "file"
                    }

            # Check for text snippet: "Add this text: ... to <notebook>"
            if "text" in text and (" to " in text or " into " in text):
                text_match = re.search(r'(?:text[:\s]+)(.+?)\s+(?:to|into)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?$', raw_text, re.IGNORECASE)
                if text_match:
                    return {
                        "action": "add_source",
                        "notebook_name": cls._clean_name(text_match.group(2)),
                        "source_text": text_match.group(1).strip('"\' '),
                        "source_type": "text"
                    }

        # 10. Artifact Download / Export
        if any(w in text for w in ["download", "export", "save"]):
            artifact_types = ["report", "audio", "video", "slides", "slide deck", "infographic", "quiz", "flashcards", "mindmap", "mind map", "data table", "data_table", "table"]
            for at in artifact_types:
                if at in text:
                    nb_match = re.search(r'(?:from|for|in|of)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
                    if nb_match:
                        clean_type = at.replace(" ", "_").replace("slide_deck", "slides").replace("mind_map", "mindmap")
                        return {
                            "action": "download_artifact",
                            "notebook_name": cls._clean_name(nb_match.group(1)),
                            "artifact_type": clean_type
                        }

        # 11. Artifact Generation
        if any(w in text for w in ["generate", "create", "make", "build", "produce", "export", "download"]):
            artifact_types = {
                "study guide": "study_guide",
                "study notes": "study_guide",
                "study_guide": "study_guide",
                "revision guide": "study_guide",
                "guide": "study_guide",
                "report": "report",
                "briefing doc": "report",
                "briefing": "report",
                "executive summary": "report",
                "audio overview": "audio",
                "audio": "audio",
                "podcast": "audio",
                "cinematic video": "video",
                "video overview": "video",
                "video": "video",
                "presentation": "slides",
                "slide deck": "slides",
                "slides": "slides",
                "infographic": "infographic",
                "visual chart": "infographic",
                "flash cards": "flashcards",
                "flashcards": "flashcards",
                "study cards": "flashcards",
                "practice test": "quiz",
                "quiz": "quiz",
                "concept map": "mindmap",
                "mind map": "mindmap",
                "mindmap": "mindmap",
                "data table": "data_table",
                "data_table": "data_table",
                "spreadsheet": "data_table",
                "table": "data_table",
            }
            for pattern, normalized_type in artifact_types.items():
                if pattern in text:
                    nb_match = re.search(r'(?:for|in|of|from|on|to)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
                    if nb_match:
                        return {
                            "action": "generate_artifact",
                            "notebook_name": cls._clean_name(nb_match.group(1)),
                            "artifact_type": normalized_type
                        }
                    # If no notebook specified in command, return action with empty notebook_name
                    return {
                        "action": "generate_artifact",
                        "notebook_name": "",
                        "artifact_type": normalized_type
                    }

        # 12. Notebook Summary / Overview
        if re.search(r'^(?:get\s+)?(?:summary|overview)\s+(?:of|for|in)\s+', text):
            nb_match = re.search(r'(?:summary|overview)\s+(?:of|for|in)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?', raw_text, re.IGNORECASE)
            if nb_match:
                return {
                    "action": "get_summary",
                    "notebook_name": cls._clean_name(nb_match.group(1))
                }

        # 13. Ask Question / Summarization / Conversational Inquiries
        if any(w in text for w in [
            "ask", "summarize", "explain", "what", "how", "why", "who", "where", "when",
            "tell me", "question", "can you", "describe", "define", "give me", "overview",
            "meaning", "is", "are", "difference", "learn", "study", "analysis"
        ]) or len(text.split()) >= 3:
            # "Summarize [the] <notebook> [notebook]"
            sum_match = re.search(r'^summarize\s+(?:the\s+)?(?:sources\s+in\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?$', raw_text, re.IGNORECASE)
            if sum_match:
                nb_name = cls._clean_name(sum_match.group(1))
                return {
                    "action": "ask_question",
                    "notebook_name": nb_name,
                    "question": "Please provide a comprehensive summary of all sources in this notebook.",
                    "response_length": "medium"
                }

            # "Ask <notebook> [about|to|:] <question>"
            ask_match = re.search(r'ask\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\':]+?)["\']?\s*(?::|about|to)\s+(.+)$', raw_text, re.IGNORECASE)
            if ask_match:
                return {
                    "action": "ask_question",
                    "notebook_name": cls._clean_name(ask_match.group(1)),
                    "question": ask_match.group(2).strip(),
                    "response_length": "medium"
                }

            # "What/How/Why ... in/from <notebook>"
            query_match = re.search(r'(.+?)\s+(?:in|from|about)\s+(?:the\s+)?(?:notebook\s+)?["\']?([^"\']+)["\']?$', raw_text, re.IGNORECASE)
            if query_match:
                return {
                    "action": "ask_question",
                    "notebook_name": cls._clean_name(query_match.group(2)),
                    "question": query_match.group(1).strip(),
                    "response_length": "medium"
                }

            # General question / research query without explicit notebook specified
            return {
                "action": "ask_question",
                "notebook_name": "",
                "question": raw_text,
                "response_length": "medium"
            }

        # Default fallback: Treat any remaining text as a research query
        return {
            "action": "ask_question",
            "notebook_name": "",
            "question": raw_text,
            "response_length": "medium"
        }
