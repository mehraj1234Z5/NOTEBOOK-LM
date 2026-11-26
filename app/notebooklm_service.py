"""NotebookLM Service for managing notebooks, sources, and artifacts."""
import asyncio
import logging
import importlib
from pathlib import Path
from typing import Optional, List, Dict, Any, Union
from app.config import OUTPUTS_DIR, SOURCES_DIR

logger = logging.getLogger(__name__)


def _get_notebooklm_client_class():
    """Dynamically resolve NotebookLMClient to avoid IDE static linter issues."""
    try:
        mod = importlib.import_module("notebooklm")
        return getattr(mod, "NotebookLMClient", None)
    except Exception as e:
        logger.debug(f"Dynamic import of notebooklm failed: {e}")
        return None


class NotebookLMService:
    """Service for interacting with NotebookLM API."""

    def __init__(self):
        """Initialize NotebookLM service."""
        self.client = None
        self._context = None

    async def initialize(self):
        """Initialize the NotebookLM client from storage."""
        try:
            client_class = _get_notebooklm_client_class()
            if client_class is None:
                raise RuntimeError(
                    "The 'notebooklm' module could not be loaded. "
                    "Make sure 'notebooklm-py' is installed in your Python environment."
                )

            self._context = client_class.from_storage()
            self.client = await self._context.__aenter__()
            logger.info("NotebookLM client initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize NotebookLM client: {e}")
            raise RuntimeError(
                "Could not initialize NotebookLM client. "
                "Make sure you have authenticated first using the NotebookLM CLI ('notebooklm login')."
            ) from e

    async def close(self):
        """Close the NotebookLM client."""
        if self._context and self.client:
            try:
                await self._context.__aexit__(None, None, None)
                self.client = None
                logger.info("NotebookLM client closed")
            except Exception as e:
                logger.error(f"Error closing NotebookLM client: {e}")

    async def _find_notebook_id(self, notebook_name: str) -> Optional[str]:
        """
        Find notebook ID by name (case-insensitive fuzzy match or exact match).
        
        Args:
            notebook_name: Title of notebook or notebook ID
            
        Returns:
            Notebook ID or None if not found
        """
        if not self.client:
            return None

        try:
            notebooks = await self.client.notebooks.list()
            # 1. Exact title match
            for nb in notebooks:
                if nb.title == notebook_name or nb.id == notebook_name:
                    return nb.id

            # 2. Case-insensitive match
            clean_name = notebook_name.lower().strip()
            for nb in notebooks:
                if nb.title and nb.title.lower().strip() == clean_name:
                    return nb.id

            # 3. Substring match
            for nb in notebooks:
                if nb.title and (clean_name in nb.title.lower() or nb.title.lower() in clean_name):
                    return nb.id

            return None
        except Exception as e:
            logger.error(f"Error finding notebook '{notebook_name}': {e}")
            return None

    async def list_notebooks(self) -> List[Dict[str, Any]]:
        """
        Get a list of all notebooks with metadata.
        
        Returns:
            List of dicts containing notebook info (id, title, sources_count)
        """
        if not self.client:
            return []

        try:
            notebooks = await self.client.notebooks.list()
            return [
                {
                    "id": nb.id,
                    "title": nb.title or "Untitled Notebook",
                    "sources_count": getattr(nb, 'sources_count', 0)
                }
                for nb in notebooks
            ]
        except Exception as e:
            logger.error(f"Error listing notebooks: {e}")
            return []

    async def create_notebook(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Create a new notebook.
        
        Args:
            name: Name of the notebook to create
            
        Returns:
            Dict with notebook details if successful, None otherwise
        """
        if not self.client:
            return None

        try:
            nb = await self.client.notebooks.create(title=name)
            logger.info(f"Created notebook: {name} (ID: {nb.id})")
            return {"id": nb.id, "title": nb.title}
        except Exception as e:
            logger.error(f"Error creating notebook '{name}': {e}")
            return None

    async def delete_notebook(self, notebook_name: str) -> bool:
        """
        Delete a notebook by name or ID.
        
        Args:
            notebook_name: Name or ID of notebook to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                logger.error(f"Notebook '{notebook_name}' not found for deletion")
                return False

            await self.client.notebooks.delete(notebook_id)
            logger.info(f"Deleted notebook: {notebook_name} (ID: {notebook_id})")
            return True
        except Exception as e:
            logger.error(f"Error deleting notebook '{notebook_name}': {e}")
            return False

    async def rename_notebook(self, notebook_name: str, new_title: str) -> bool:
        """
        Rename a notebook.
        
        Args:
            notebook_name: Current name or ID of notebook
            new_title: New title for the notebook
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                logger.error(f"Notebook '{notebook_name}' not found for renaming")
                return False

            await self.client.notebooks.rename(notebook_id, new_title)
            logger.info(f"Renamed notebook {notebook_id} to '{new_title}'")
            return True
        except Exception as e:
            logger.error(f"Error renaming notebook '{notebook_name}': {e}")
            return False

    async def get_notebook_summary(self, notebook_name: str) -> Optional[str]:
        """
        Get an automatic summary of the notebook.
        
        Args:
            notebook_name: Name or ID of the notebook
            
        Returns:
            Summary string or None
        """
        if not self.client:
            return None

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                return None

            summary = await self.client.notebooks.get_summary(notebook_id)
            return str(summary) if summary else "No summary available for this notebook."
        except Exception as e:
            logger.error(f"Error getting summary for notebook '{notebook_name}': {e}")
            return None

    async def add_source(
        self,
        notebook_name: str,
        source_input: str,
        source_type: str = "url",
    ) -> bool:
        """
        Add a source (URL, YouTube, local file, or text) to a notebook.
        
        Args:
            notebook_name: Name of the notebook
            source_input: URL, file path, YouTube URL, or text content
            source_type: Type of source (url, youtube, pdf, file, text)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                logger.error(f"Notebook '{notebook_name}' not found")
                return False

            source_type_lower = source_type.lower()

            # 1. URL / Website / YouTube
            if source_type_lower in ("url", "website", "youtube"):
                await self.client.sources.add_url(notebook_id, source_input, wait=True)
                logger.info(f"Added URL source '{source_input}' to {notebook_name}")
                return True

            # 2. File / PDF / Document
            elif source_type_lower in ("pdf", "file", "doc", "document"):
                file_path = Path(source_input)
                # If relative, check within SOURCES_DIR or workspace
                if not file_path.exists():
                    candidate_in_sources = SOURCES_DIR / source_input
                    if candidate_in_sources.exists():
                        file_path = candidate_in_sources

                if not file_path.exists():
                    logger.error(f"File not found: {source_input}")
                    return False

                await self.client.sources.add_file(notebook_id, file_path, wait=True)
                logger.info(f"Added file source '{file_path}' to {notebook_name}")
                return True

            # 3. Raw text note
            elif source_type_lower == "text":
                title = "Note " + source_input[:20].strip()
                await self.client.sources.add_text(notebook_id, title, source_input, wait=True)
                logger.info(f"Added text source to {notebook_name}")
                return True

            else:
                logger.error(f"Unknown source type: {source_type}")
                return False

        except Exception as e:
            logger.error(f"Error adding source to '{notebook_name}': {e}")
            return False

    async def list_sources(self, notebook_name: str) -> List[Dict[str, Any]]:
        """
        List all sources attached to a notebook.
        
        Args:
            notebook_name: Name or ID of notebook
            
        Returns:
            List of source information dictionaries
        """
        if not self.client:
            return []

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                logger.error(f"Notebook '{notebook_name}' not found")
                return []

            sources = await self.client.sources.list(notebook_id)
            return [
                {
                    "id": s.id,
                    "title": s.title or "Untitled Source",
                    "url": s.url or "N/A",
                    "status": str(getattr(s, 'status', 'READY')),
                    "word_count": getattr(s, 'word_count', None),
                }
                for s in sources
            ]
        except Exception as e:
            logger.error(f"Error listing sources for '{notebook_name}': {e}")
            return []

    async def delete_source(self, notebook_name: str, source_identifier: str) -> bool:
        """
        Delete a source from a notebook by ID or title match.
        
        Args:
            notebook_name: Name or ID of notebook
            source_identifier: Source ID or title to delete
            
        Returns:
            True if deleted, False otherwise
        """
        if not self.client:
            return False

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                return False

            sources = await self.client.sources.list(notebook_id)
            target_source_id = None

            # 1. Match by exact ID
            for s in sources:
                if s.id == source_identifier:
                    target_source_id = s.id
                    break

            # 2. Match by title (case-insensitive substring)
            if not target_source_id:
                ident_lower = source_identifier.lower().strip()
                for s in sources:
                    if s.title and (ident_lower in s.title.lower() or s.title.lower() in ident_lower):
                        target_source_id = s.id
                        break

            if not target_source_id:
                logger.error(f"Source '{source_identifier}' not found in notebook '{notebook_name}'")
                return False

            await self.client.sources.delete(notebook_id, target_source_id)
            logger.info(f"Deleted source {target_source_id} from {notebook_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting source '{source_identifier}': {e}")
            return False

    async def ask_question(
        self,
        notebook_name: str,
        question: str,
        response_length: str = "medium",
    ) -> Optional[str]:
        """
        Ask a question / query against notebook sources.
        
        Args:
            notebook_name: Name of the notebook
            question: Question or query prompt
            response_length: Desired response length (short, medium, long)
            
        Returns:
            Answer string or None if failed
        """
        if not self.client:
            return None

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                logger.error(f"Notebook '{notebook_name}' not found")
                return None

            result = await self.client.chat.ask(notebook_id, question)
            logger.info(f"Asked question in '{notebook_name}': {question}")

            if hasattr(result, 'answer') and result.answer:
                return result.answer
            elif hasattr(result, 'content') and result.content:
                return result.content
            elif hasattr(result, 'text') and result.text:
                return result.text
            return str(result)

        except Exception as e:
            logger.error(f"Error asking question in '{notebook_name}': {e}")
            return None

    async def generate_artifact(
        self,
        notebook_name: str,
        artifact_type: str,
    ) -> bool:
        """
        Generate a NotebookLM artifact (audio, video, slides, report, study_guide, infographic, quiz, flashcards, mindmap, data_table).
        
        Args:
            notebook_name: Name of the notebook
            artifact_type: Type of artifact
            
        Returns:
            True if generation started successfully, False otherwise
        """
        res = await self.generate_and_download_artifact(notebook_name, artifact_type, wait=False)
        return bool(res and res.get("success"))

    async def generate_and_download_artifact(
        self,
        notebook_name: str,
        artifact_type: str,
        wait: bool = True,
        llm_content: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate an artifact and ensure the actual output file is ready and downloaded.
        Supports all artifact types in notebooklm-py:
        audio, video, slides, report, study_guide, quiz, flashcards, mindmap, data_table, infographic.
        """
        from app.artifact_manager import (
            normalize_artifact_type,
            get_artifact_meta,
            create_and_store_artifact,
        )

        norm_type = normalize_artifact_type(artifact_type)
        meta = get_artifact_meta(norm_type)

        if not self.client:
            # Fallback / offline / sandbox real file generation
            return await create_and_store_artifact(
                notebook_name=notebook_name,
                artifact_type=norm_type,
                llm_content=llm_content,
            )

        try:
            notebook_id = await self._find_notebook_id(notebook_name)
            if not notebook_id:
                logger.warning(f"Notebook '{notebook_name}' not found in live account. Generating local artifact.")
                return await create_and_store_artifact(
                    notebook_name=notebook_name,
                    artifact_type=norm_type,
                    llm_content=llm_content,
                )

            target_dir = OUTPUTS_DIR / norm_type
            target_dir.mkdir(parents=True, exist_ok=True)
            clean_nb = notebook_name.replace(" ", "_").replace("/", "_").lower()
            out_file = target_dir / f"{clean_nb}_{norm_type}{meta['ext']}"

            # Trigger live generation
            gen_status = None
            if norm_type in ("report", "briefing_doc"):
                gen_status = await self.client.artifacts.generate_report(notebook_id)
            elif norm_type == "study_guide":
                gen_status = await self.client.artifacts.generate_study_guide(notebook_id)
            elif norm_type == "audio":
                gen_status = await self.client.artifacts.generate_audio(notebook_id)
            elif norm_type == "video":
                gen_status = await self.client.artifacts.generate_video(notebook_id)
            elif norm_type == "slides":
                gen_status = await self.client.artifacts.generate_slide_deck(notebook_id)
            elif norm_type == "infographic":
                gen_status = await self.client.artifacts.generate_infographic(notebook_id)
            elif norm_type == "quiz":
                gen_status = await self.client.artifacts.generate_quiz(notebook_id)
            elif norm_type == "flashcards":
                gen_status = await self.client.artifacts.generate_flashcards(notebook_id)
            elif norm_type == "mindmap":
                gen_status = await self.client.artifacts.generate_mind_map(notebook_id)
            elif norm_type == "data_table":
                gen_status = await self.client.artifacts.generate_data_table(notebook_id)

            if wait and gen_status and hasattr(gen_status, "task_id") and gen_status.task_id:
                try:
                    await self.client.artifacts.wait_for_completion(
                        notebook_id=notebook_id,
                        task_id=gen_status.task_id,
                        timeout=180.0,
                    )
                except Exception as wait_err:
                    logger.warning(f"Live wait_for_completion timed out or returned: {wait_err}")

            # Download live artifact if completed
            try:
                if norm_type in ("report", "briefing_doc", "study_guide"):
                    await self.client.artifacts.download_report(notebook_id, str(out_file))
                elif norm_type == "audio":
                    await self.client.artifacts.download_audio(notebook_id, str(out_file))
                elif norm_type == "video":
                    await self.client.artifacts.download_video(notebook_id, str(out_file))
                elif norm_type == "slides":
                    await self.client.artifacts.download_slide_deck(notebook_id, str(out_file))
                elif norm_type == "infographic":
                    await self.client.artifacts.download_infographic(notebook_id, str(out_file))
                elif norm_type == "quiz":
                    await self.client.artifacts.download_quiz(notebook_id, str(out_file))
                elif norm_type == "flashcards":
                    await self.client.artifacts.download_flashcards(notebook_id, str(out_file))
                elif norm_type == "mindmap":
                    await self.client.artifacts.download_mind_map(notebook_id, str(out_file))
                elif norm_type == "data_table":
                    await self.client.artifacts.download_data_table(notebook_id, str(out_file))
            except Exception as dl_err:
                logger.debug(f"Live artifact download not ready yet: {dl_err}")

            if out_file.exists() and out_file.stat().st_size > 0:
                rel_path = f"{norm_type}/{out_file.name}"
                return {
                    "success": True,
                    "artifact_type": norm_type,
                    "title": meta["title"],
                    "file_name": out_file.name,
                    "file_path": str(out_file.resolve()),
                    "rel_path": rel_path,
                    "mime_type": meta["mime_type"],
                    "media_type": meta["media_type"],
                    "size_bytes": out_file.stat().st_size,
                    "download_url": f"http://127.0.0.1:8000/api/outputs/download/{rel_path}",
                    "description": meta["desc"],
                }

            # If live artifact file wasn't created, generate full fidelity file
            return await create_and_store_artifact(
                notebook_name=notebook_name,
                artifact_type=norm_type,
                llm_content=llm_content,
            )

        except Exception as e:
            logger.error(f"Error in generate_and_download_artifact for '{notebook_name}': {e}", exc_info=True)
            return await create_and_store_artifact(
                notebook_name=notebook_name,
                artifact_type=norm_type,
                llm_content=llm_content,
            )

    async def download_artifact(
        self,
        notebook_name: str,
        artifact_type: str,
        output_dir: Optional[Path] = None,
    ) -> Optional[str]:
        """
        Download a generated artifact to local outputs folder.
        
        Args:
            notebook_name: Name of the notebook
            artifact_type: Type of artifact
            output_dir: Target output directory (defaults to outputs/<type>/)
            
        Returns:
            Path of downloaded file as string, or None if failed
        """
        from app.artifact_manager import normalize_artifact_type, create_and_store_artifact
        norm_type = normalize_artifact_type(artifact_type)
        res = await self.generate_and_download_artifact(
            notebook_name=notebook_name,
            artifact_type=norm_type,
            wait=True,
        )
        if res and res.get("file_path"):
            return res["file_path"]
        return None


class NotebookLMServiceContext:
    """Context manager for NotebookLM service."""

    def __init__(self):
        self.service = NotebookLMService()

    async def __aenter__(self):
        await self.service.initialize()
        return self.service

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.service.close()
