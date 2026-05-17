from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Depends
from typing import List
import asyncio
import fitz
from ..models.schemas import (
    DocumentMeta,
    DocumentListResponse,
    UploadResponse,
    BatchUploadResponse,
    IndexingStatus,
)
from ..services.filesystem_service import FilesystemService
from ..services.pageindex_service import PageIndexService
from ..dependencies import get_filesystem_service, get_pageindex_service

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    fs: FilesystemService = Depends(get_filesystem_service),
):
    docs = fs.list_all_documents()
    return DocumentListResponse(documents=docs, total=len(docs))


@router.post("/upload", response_model=UploadResponse)
async def upload_single(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    fs: FilesystemService = Depends(get_filesystem_service),
    pi: PageIndexService = Depends(get_pageindex_service),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are accepted")
    content = await file.read()
    if len(content) > 200 * 1024 * 1024:  # 200MB limit
        raise HTTPException(400, "File too large. Maximum size is 200MB")

    # Count pages
    try:
        doc = fitz.open(stream=content, filetype="pdf")
        page_count = len(doc)
        doc.close()
    except Exception:
        raise HTTPException(400, "Invalid PDF file")

    doc_id = fs.generate_doc_id()
    meta = fs.save_uploaded_file(doc_id, file.filename, content, page_count)

    # Trigger indexing in background
    background_tasks.add_task(_run_indexing, pi, doc_id)

    return UploadResponse(
        doc_id=doc_id,
        filename=file.filename,
        message="Upload successful. Indexing started in background.",
    )


@router.post("/upload-batch", response_model=BatchUploadResponse)
async def upload_batch(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    fs: FilesystemService = Depends(get_filesystem_service),
    pi: PageIndexService = Depends(get_pageindex_service),
):
    """Upload multiple PDFs at once (folder upload support)."""
    uploaded = []
    failed = []

    for file in files:
        try:
            if not file.filename.lower().endswith(".pdf"):
                failed.append({"filename": file.filename, "error": "Not a PDF"})
                continue
            content = await file.read()
            doc = fitz.open(stream=content, filetype="pdf")
            page_count = len(doc)
            doc.close()
            doc_id = fs.generate_doc_id()
            fs.save_uploaded_file(doc_id, file.filename, content, page_count)
            background_tasks.add_task(_run_indexing, pi, doc_id)
            uploaded.append(
                UploadResponse(
                    doc_id=doc_id,
                    filename=file.filename,
                    message="Queued for indexing",
                )
            )
        except Exception as e:
            failed.append({"filename": file.filename, "error": str(e)})

    return BatchUploadResponse(uploaded=uploaded, failed=failed)


@router.get("/{doc_id}", response_model=DocumentMeta)
async def get_document(
    doc_id: str,
    fs: FilesystemService = Depends(get_filesystem_service),
):
    meta = fs.load_meta(doc_id)
    if not meta:
        raise HTTPException(404, f"Document {doc_id} not found")
    return meta


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: str,
    fs: FilesystemService = Depends(get_filesystem_service),
):
    meta = fs.load_meta(doc_id)
    if not meta:
        raise HTTPException(404, f"Document {doc_id} not found")
    fs.delete_document(doc_id)
    return {"message": f"Document {doc_id} deleted"}


async def _run_indexing(pi: PageIndexService, doc_id: str):
    """Background task: runs PageIndex on the uploaded PDF in a thread pool.
    PageIndex uses asyncio.run() internally, so it must run in a separate thread."""
    try:
        await asyncio.to_thread(pi.build_index, doc_id)
    except Exception:
        # Error is already saved in meta.json by PageIndexService
        pass

