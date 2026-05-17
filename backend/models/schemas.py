from pydantic import BaseModel
from typing import Optional, List
from enum import Enum


class IndexingStatus(str, Enum):
    PENDING = "pending"
    INDEXING = "indexing"
    COMPLETE = "complete"
    FAILED = "failed"


class DocumentMeta(BaseModel):
    doc_id: str
    filename: str
    file_size_bytes: int
    page_count: int
    uploaded_at: str  # ISO 8601
    indexing_status: IndexingStatus
    indexed_at: Optional[str] = None
    progress_percent: float = 0.0
    progress_message: Optional[str] = None
    error_message: Optional[str] = None


class DocumentListResponse(BaseModel):
    documents: List[DocumentMeta]
    total: int


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    message: str


class BatchUploadResponse(BaseModel):
    uploaded: List[UploadResponse]
    failed: List[dict]


class TreeNode(BaseModel):
    node_id: str
    title: str
    start_page: int
    end_page: int
    summary: Optional[str] = None
    children: List["TreeNode"] = []
    depth: int = 0


TreeNode.model_rebuild()


class DocumentTree(BaseModel):
    doc_id: str
    filename: str
    description: Optional[str] = None
    total_pages: int
    node_count: int
    root_nodes: List[TreeNode]


class Citation(BaseModel):
    node_id: str
    section_title: str
    start_page: int
    end_page: int
    relevance_snippet: str


class ReasoningStep(BaseModel):
    step_number: int
    action: str
    node_visited: str


class QARequest(BaseModel):
    doc_id: str
    question: str
    conversation_history: List[dict] = []


class QAResponse(BaseModel):
    answer: str
    citations: List[Citation]
    reasoning_steps: List[ReasoningStep]
    confidence: str  # "high" | "medium" | "low"
    tokens_used: Optional[int] = None


class IndexingStatusResponse(BaseModel):
    doc_id: str
    status: IndexingStatus
    progress_percent: float = 0.0
    progress_message: Optional[str] = None
    error_message: Optional[str] = None
