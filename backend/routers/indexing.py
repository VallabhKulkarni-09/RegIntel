from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
import asyncio
from ..models.schemas import IndexingStatusResponse, DocumentTree, IndexingStatus
from ..services.filesystem_service import FilesystemService
from ..services.pageindex_service import PageIndexService
from ..dependencies import get_filesystem_service, get_pageindex_service

router = APIRouter(prefix="/indexing", tags=["indexing"])


@router.get("/{doc_id}/status", response_model=IndexingStatusResponse)
async def get_indexing_status(
    doc_id: str,
    fs: FilesystemService = Depends(get_filesystem_service),
):
    meta = fs.load_meta(doc_id)
    if not meta:
        raise HTTPException(404, f"Document {doc_id} not found")
    return IndexingStatusResponse(
        doc_id=doc_id,
        status=meta.indexing_status,
        progress_percent=meta.progress_percent,
        progress_message=meta.progress_message,
        error_message=meta.error_message,
    )


@router.post("/{doc_id}/reindex", response_model=IndexingStatusResponse)
async def reindex_document(
    doc_id: str,
    background_tasks: BackgroundTasks,
    fs: FilesystemService = Depends(get_filesystem_service),
    pi: PageIndexService = Depends(get_pageindex_service),
):
    meta = fs.load_meta(doc_id)
    if not meta:
        raise HTTPException(404, f"Document {doc_id} not found")
    meta.indexing_status = IndexingStatus.PENDING
    meta.error_message = None
    fs.save_meta(doc_id, meta)
    background_tasks.add_task(_run_reindex, pi, doc_id)
    return IndexingStatusResponse(doc_id=doc_id, status=IndexingStatus.PENDING)


@router.get("/{doc_id}/tree", response_model=DocumentTree)
async def get_tree(
    doc_id: str,
    fs: FilesystemService = Depends(get_filesystem_service),
    pi: PageIndexService = Depends(get_pageindex_service),
):
    meta = fs.load_meta(doc_id)
    if not meta:
        raise HTTPException(404, f"Document {doc_id} not found")
    if meta.indexing_status != IndexingStatus.COMPLETE:
        raise HTTPException(
            409,
            f"Document is not fully indexed. Current status: {meta.indexing_status}",
        )
    tree = pi.get_tree(doc_id)
    if not tree:
        raise HTTPException(500, "Tree index not found despite COMPLETE status")
    return tree


async def _run_reindex(pi: PageIndexService, doc_id: str):
    """Background task: runs PageIndex reindex in a thread pool."""
    try:
        await asyncio.to_thread(pi.build_index, doc_id)
    except Exception:
        pass
