from fastapi import APIRouter, HTTPException, Depends
from ..models.schemas import QARequest, QAResponse, IndexingStatus
from ..services.filesystem_service import FilesystemService
from ..services.openai_service import OpenAIQAService
from ..dependencies import get_filesystem_service, get_qa_service

router = APIRouter(prefix="/qa", tags=["qa"])


@router.post("", response_model=QAResponse)
async def ask_question(
    request: QARequest,
    fs: FilesystemService = Depends(get_filesystem_service),
    qa: OpenAIQAService = Depends(get_qa_service),
):
    meta = fs.load_meta(request.doc_id)
    if not meta:
        raise HTTPException(404, f"Document {request.doc_id} not found")
    if meta.indexing_status != IndexingStatus.COMPLETE:
        raise HTTPException(
            409,
            f"Document must be fully indexed before querying. Status: {meta.indexing_status}",
        )
    if not request.question.strip():
        raise HTTPException(400, "Question cannot be empty")

    try:
        return await qa.answer(request)
    except Exception as e:
        raise HTTPException(500, f"Q&A failed: {str(e)}")
