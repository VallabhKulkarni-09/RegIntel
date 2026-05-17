import os
import json
import uuid
import shutil
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from ..models.schemas import DocumentMeta, IndexingStatus


class FilesystemService:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.documents_dir = self.data_dir / "documents"
        self.indexes_dir = self.data_dir / "indexes"
        self._init_dirs()

    def _init_dirs(self):
        self.documents_dir.mkdir(parents=True, exist_ok=True)
        self.indexes_dir.mkdir(parents=True, exist_ok=True)

    def generate_doc_id(self) -> str:
        return str(uuid.uuid4())[:8]

    def get_document_dir(self, doc_id: str) -> Path:
        return self.documents_dir / doc_id

    def get_index_dir(self, doc_id: str) -> Path:
        return self.indexes_dir / doc_id

    def get_pdf_path(self, doc_id: str, filename: str) -> Path:
        return self.get_document_dir(doc_id) / filename

    def get_meta_path(self, doc_id: str) -> Path:
        return self.get_document_dir(doc_id) / "meta.json"

    def get_tree_path(self, doc_id: str) -> Path:
        return self.get_index_dir(doc_id) / "tree.json"

    def save_uploaded_file(
        self, doc_id: str, filename: str, content: bytes, page_count: int
    ) -> DocumentMeta:
        doc_dir = self.get_document_dir(doc_id)
        doc_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = doc_dir / filename
        pdf_path.write_bytes(content)

        meta = DocumentMeta(
            doc_id=doc_id,
            filename=filename,
            file_size_bytes=len(content),
            page_count=page_count,
            uploaded_at=datetime.now(timezone.utc).isoformat(),
            indexing_status=IndexingStatus.PENDING,
        )
        self.save_meta(doc_id, meta)
        return meta

    def save_meta(self, doc_id: str, meta: DocumentMeta):
        self.get_meta_path(doc_id).write_text(meta.model_dump_json(indent=2))

    def load_meta(self, doc_id: str) -> Optional[DocumentMeta]:
        meta_path = self.get_meta_path(doc_id)
        if not meta_path.exists():
            return None
        return DocumentMeta.model_validate_json(meta_path.read_text())

    def list_all_documents(self) -> list[DocumentMeta]:
        metas = []
        if not self.documents_dir.exists():
            return metas
        for doc_dir in self.documents_dir.iterdir():
            if doc_dir.is_dir():
                meta = self.load_meta(doc_dir.name)
                if meta:
                    metas.append(meta)
        return sorted(metas, key=lambda m: m.uploaded_at, reverse=True)

    def save_tree(self, doc_id: str, tree_data: dict):
        index_dir = self.get_index_dir(doc_id)
        index_dir.mkdir(parents=True, exist_ok=True)
        (index_dir / "tree.json").write_text(json.dumps(tree_data, indent=2))

    def load_tree(self, doc_id: str) -> Optional[dict]:
        tree_path = self.get_tree_path(doc_id)
        if not tree_path.exists():
            return None
        return json.loads(tree_path.read_text())

    def delete_document(self, doc_id: str):
        doc_dir = self.get_document_dir(doc_id)
        index_dir = self.get_index_dir(doc_id)
        if doc_dir.exists():
            shutil.rmtree(doc_dir)
        if index_dir.exists():
            shutil.rmtree(index_dir)
