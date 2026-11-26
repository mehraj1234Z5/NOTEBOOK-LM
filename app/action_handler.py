"""Action handler for executing NotebookLM operations based on parsed commands."""
import logging
from typing import Dict, Any, Optional
from app.notebooklm_service import NotebookLMService

logger = logging.getLogger(__name__)


class ActionHandler:
    """Handles execution of commands parsed from LLM or fallback parsers."""

    def __init__(self, nlm_service: Optional[NotebookLMService] = None):
        """
        Initialize action handler.
        
        Args:
            nlm_service: NotebookLM service instance (optional)
        """
        self.nlm_service = nlm_service

    async def handle_action(self, action_data: dict) -> str:
        """
        Execute an action based on parsed command data.
        
        Args:
            action_data: Dictionary with 'action' and action parameters
            
        Returns:
            Response message for the user
        """
        action = action_data.get("action", "unknown")

        if not self.nlm_service and action not in ("help", "error"):
            return "Error: NotebookLM service is not initialized."

        try:
            if action == "create_notebook":
                return await self._handle_create_notebook(action_data)
            elif action == "list_notebooks":
                return await self._handle_list_notebooks()
            elif action == "delete_notebook":
                return await self._handle_delete_notebook(action_data)
            elif action == "rename_notebook":
                return await self._handle_rename_notebook(action_data)
            elif action == "get_summary":
                return await self._handle_get_summary(action_data)
            elif action == "add_source":
                return await self._handle_add_source(action_data)
            elif action == "list_sources":
                return await self._handle_list_sources(action_data)
            elif action == "delete_source":
                return await self._handle_delete_source(action_data)
            elif action == "ask_question":
                return await self._handle_ask_question(action_data)
            elif action == "generate_artifact":
                return await self._handle_generate_artifact(action_data)
            elif action == "download_artifact":
                return await self._handle_download_artifact(action_data)
            elif action == "help":
                return self._handle_help()
            elif action == "error":
                return f"Error: {action_data.get('error', 'Unknown error')}"
            else:
                return f"Unknown action: '{action}'. Type 'help' to see available commands."

        except Exception as e:
            logger.error(f"Error handling action '{action}': {e}", exc_info=True)
            return f"Error executing {action}: {str(e)}"

    async def _handle_create_notebook(self, action_data: dict) -> str:
        """Handle notebook creation."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        if not notebook_name:
            return "Error: Please provide a notebook name."

        result = await self.nlm_service.create_notebook(notebook_name)
        if result:
            return f"Created notebook: {result['title']} (ID: {result['id']})"
        else:
            return f"Failed to create notebook '{notebook_name}'."

    async def _handle_list_notebooks(self) -> str:
        """Handle listing all notebooks."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebooks = await self.nlm_service.list_notebooks()
        if not notebooks:
            return "No notebooks found in your NotebookLM account."

        lines = ["Your Notebooks:"]
        for nb in notebooks:
            count = nb.get('sources_count', 0)
            lines.append(f"  * {nb['title']} (ID: {nb['id']}, Sources: {count})")
        return "\n".join(lines)

    async def _handle_delete_notebook(self, action_data: dict) -> str:
        """Handle deleting a notebook."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        if not notebook_name:
            return "Error: Please specify the name of the notebook to delete."

        success = await self.nlm_service.delete_notebook(notebook_name)
        if success:
            return f"Deleted notebook '{notebook_name}'."
        else:
            return f"Could not delete notebook '{notebook_name}'. Make sure it exists."

    async def _handle_rename_notebook(self, action_data: dict) -> str:
        """Handle renaming a notebook."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        new_name = action_data.get("new_name")
        if not notebook_name or not new_name:
            return "Error: Both current notebook name and new name are required."

        success = await self.nlm_service.rename_notebook(notebook_name, new_name)
        if success:
            return f"Renamed notebook '{notebook_name}' to '{new_name}'."
        else:
            return f"Failed to rename notebook '{notebook_name}'."

    async def _handle_get_summary(self, action_data: dict) -> str:
        """Handle notebook overview/summary request."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        if not notebook_name:
            return "Error: Please specify a notebook name."

        summary = await self.nlm_service.get_notebook_summary(notebook_name)
        if summary:
            return f"Summary for '{notebook_name}':\n{summary}"
        else:
            return f"Could not generate summary for '{notebook_name}'. Ensure the notebook exists and has sources."

    async def _handle_add_source(self, action_data: dict) -> str:
        """Handle adding a source (URL, YouTube, PDF, or text) to a notebook."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        if not notebook_name:
            return "Error: Notebook name is required to add a source."

        source_type = action_data.get("source_type", "url")
        source_input = None

        if action_data.get("source_url"):
            source_input = action_data["source_url"]
            if not action_data.get("source_type"):
                source_type = "youtube" if ("youtube.com" in source_input or "youtu.be" in source_input) else "url"
        elif action_data.get("source_file"):
            source_input = action_data["source_file"]
            source_type = "pdf"
        elif action_data.get("source_text"):
            source_input = action_data["source_text"]
            source_type = "text"

        if not source_input:
            return "Error: Please provide a source URL, file path, or text snippet."

        success = await self.nlm_service.add_source(notebook_name, source_input, source_type)
        if success:
            return f"Added {source_type} source '{source_input}' to '{notebook_name}'."
        else:
            return f"Failed to add source to '{notebook_name}'. Please verify the notebook name and source link/file."

    async def _handle_list_sources(self, action_data: dict) -> str:
        """Handle listing sources in a notebook."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        if not notebook_name:
            return "Error: Please specify a notebook name to view its sources."

        sources = await self.nlm_service.list_sources(notebook_name)
        if not sources:
            return f"No sources found in notebook '{notebook_name}'."

        lines = [f"Sources in '{notebook_name}':"]
        for s in sources:
            lines.append(f"  * {s['title']} (Status: {s['status']}, ID: {s['id']})")
        return "\n".join(lines)

    async def _handle_delete_source(self, action_data: dict) -> str:
        """Handle deleting a source from a notebook."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        source_ident = action_data.get("source_identifier")
        if not notebook_name or not source_ident:
            return "Error: Both notebook name and source identifier/title are required."

        success = await self.nlm_service.delete_source(notebook_name, source_ident)
        if success:
            return f"Removed source '{source_ident}' from notebook '{notebook_name}'."
        else:
            return f"Failed to remove source '{source_ident}' from notebook '{notebook_name}'."

    async def _handle_ask_question(self, action_data: dict) -> str:
        """Handle asking questions / querying notebook sources."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        question = action_data.get("question")

        if not notebook_name or not question:
            return "Error: Notebook name and question are required."

        response_length = action_data.get("response_length", "medium")
        response = await self.nlm_service.ask_question(notebook_name, question, response_length)

        if response:
            return f"NotebookLM Response:\n{response}"
        else:
            return f"Could not retrieve response from notebook '{notebook_name}'. Check that the notebook has valid sources."

    async def _handle_generate_artifact(self, action_data: dict) -> str:
        """Handle artifact generation with direct file download and metadata return."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        artifact_type = action_data.get("artifact_type")

        if not notebook_name or not artifact_type:
            return "Error: Notebook name and artifact type are required."

        artifact_info = await self.nlm_service.generate_and_download_artifact(notebook_name, artifact_type)
        if artifact_info and artifact_info.get("success"):
            action_data["artifact_file"] = artifact_info
            file_name = artifact_info.get("file_name", f"{artifact_type}")
            title = artifact_info.get("title", artifact_type.capitalize())
            size_kb = round(artifact_info.get("size_bytes", 0) / 1024, 1)
            desc = artifact_info.get("description", "")
            download_url = artifact_info.get("download_url", "")
            return (
                f"✓ *{title} Generated Successfully!*\n\n"
                f"📚 *Notebook:* {notebook_name}\n"
                f"📁 *File:* `{file_name}` ({size_kb} KB)\n"
                f"📝 *Description:* {desc}\n"
                f"🔗 *Local URL:* {download_url}\n\n"
                f"Sending file to your chat now..."
            )
        else:
            return f"Failed to generate {artifact_type} for '{notebook_name}'."

    async def _handle_download_artifact(self, action_data: dict) -> str:
        """Handle artifact download to local outputs/ directory."""
        if not self.nlm_service:
            return "Error: NotebookLM service is not initialized."
        notebook_name = action_data.get("notebook_name")
        artifact_type = action_data.get("artifact_type")

        if not notebook_name or not artifact_type:
            return "Error: Notebook name and artifact type are required."

        saved_path = await self.nlm_service.download_artifact(notebook_name, artifact_type)
        if saved_path:
            return f"Downloaded {artifact_type} to: {saved_path}"
        else:
            return f"Could not download {artifact_type} for '{notebook_name}'. Make sure it has finished generating first."

    def _handle_help(self) -> str:
        """Handle help request with rich command explanations."""
        return """
========================================================================
                     NotebookLM Chatbot - Command Guide
========================================================================

1. Notebook Management:
   - "Show my notebooks" / "List notebooks"
   - "Create a notebook called Machine Learning"
   - "Rename notebook ML to Deep Learning"
   - "Get summary of Machine Learning"
   - "Delete notebook OldNotes"

2. Source Management:
   - "Add https://en.wikipedia.org/wiki/AI to Machine Learning"
   - "Add YouTube URL https://youtube.com/watch?v=xxx to Science"
   - "Add file ./sources/paper.pdf to Machine Learning"
   - "Add this text: 'Key takeaway notes...' to Machine Learning"
   - "List sources in Machine Learning"
   - "Delete source Wikipedia from Machine Learning"

3. Question & Answer:
   - "Summarize Machine Learning"
   - "Ask Machine Learning: What are the main transformer architectures?"
   - "What are the limitations of LLMs from Machine Learning?"

4. Artifact Generation & Download:
   - "Generate report for Machine Learning"
   - "Generate audio overview for Machine Learning"
   - "Generate slides for Machine Learning"
   - "Generate quiz for Machine Learning"
   - "Generate flashcards for Machine Learning"
   - "Generate mindmap for Machine Learning"
   - "Generate data table for Machine Learning"
   - "Download report from Machine Learning"

5. System Commands:
   - "help" / "?" (Show this menu)
   - "exit" / "quit" / "bye" (Exit chatbot)
========================================================================
"""
