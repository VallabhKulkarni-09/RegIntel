import os
import json
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from ..models.schemas import DocumentTree, TreeNode, IndexingStatus
from ..services.filesystem_service import FilesystemService


class PageIndexService:
    def __init__(self, fs: FilesystemService):
        self.fs = fs
        # LLM_MODEL supports any LiteLLM provider string, e.g.:
        #   openai/gpt-4o-mini, gemini/gemini-1.5-pro, groq/llama-3.1-70b-versatile, ollama/llama3
        self.model = os.environ.get("LLM_MODEL") or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    def build_index(self, doc_id: str) -> DocumentTree:
        """
        Run PageIndex on the uploaded PDF and save the resulting tree.
        Updates meta.json with indexing status at each stage.
        """
        meta = self.fs.load_meta(doc_id)
        if not meta:
            raise ValueError(f"Document {doc_id} not found")

        pdf_path = self.fs.get_pdf_path(doc_id, meta.filename)

        # Update status to INDEXING
        meta.indexing_status = IndexingStatus.INDEXING
        self.fs.save_meta(doc_id, meta)

        def update_progress(percent: float, message: str):
            meta.progress_percent = percent
            meta.progress_message = message
            self.fs.save_meta(doc_id, meta)

        try:
            # LiteLLM env vars (LLM_MODEL, LLM_API_KEY, LLM_API_BASE, plus provider-specific
            # keys like GEMINI_API_KEY, GROQ_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY)
            # are loaded from .env by python-dotenv in the pageindex utils module.
            from backend.pageindex.page_index import page_index

            raw_tree = page_index(
                doc=str(pdf_path),
                model=self.model,
                toc_check_page_num=20,
                max_page_num_each_node=10,
                max_token_num_each_node=20000,
                if_add_node_id="yes",
                if_add_node_summary="yes",
                if_add_doc_description="yes",
                if_add_node_text="no",
                progress_callback=update_progress,
            )

            # Save raw tree to filesystem
            self.fs.save_tree(doc_id, raw_tree)

            # Convert to our schema
            tree = self._convert_tree(doc_id, meta.filename, meta.page_count, raw_tree)

            # Update meta to COMPLETE
            meta.indexing_status = IndexingStatus.COMPLETE
            meta.indexed_at = datetime.now(timezone.utc).isoformat()
            self.fs.save_meta(doc_id, meta)

            return tree

        except Exception as e:
            meta.indexing_status = IndexingStatus.FAILED
            meta.error_message = str(e)
            self.fs.save_meta(doc_id, meta)
            raise

    def get_tree(self, doc_id: str) -> Optional[DocumentTree]:
        meta = self.fs.load_meta(doc_id)
        raw_tree = self.fs.load_tree(doc_id)
        if not meta or not raw_tree:
            return None
        return self._convert_tree(doc_id, meta.filename, meta.page_count, raw_tree)

    def _convert_tree(
        self, doc_id: str, filename: str, total_pages: int, raw: dict
    ) -> DocumentTree:
        """Convert PageIndex raw output format to our DocumentTree schema."""
        node_count = [0]

        def convert_node(raw_node: dict, depth: int = 0) -> TreeNode:
            node_count[0] += 1
            children = [
                convert_node(child, depth + 1)
                for child in raw_node.get("nodes", [])
            ]
            return TreeNode(
                node_id=raw_node.get("node_id", f"node_{node_count[0]}"),
                title=raw_node.get("title", "Untitled Section"),
                start_page=raw_node.get("start_index", 0),
                end_page=raw_node.get("end_index", 0),
                summary=raw_node.get("summary"),
                children=children,
                depth=depth,
            )

        root_nodes = []
        # PageIndex output is a dict with "structure" (list) and optional "doc_description"
        if isinstance(raw, dict):
            structure = raw.get("structure", [])
            if isinstance(structure, list):
                root_nodes = [convert_node(n) for n in structure]
            elif isinstance(structure, dict):
                root_nodes = [convert_node(structure)]
        elif isinstance(raw, list):
            root_nodes = [convert_node(n) for n in raw]

        description = None
        if isinstance(raw, dict):
            description = raw.get("doc_description")

        return DocumentTree(
            doc_id=doc_id,
            filename=filename,
            description=description,
            total_pages=total_pages,
            node_count=node_count[0],
            root_nodes=root_nodes,
        )
