import os
from functools import lru_cache
from fastapi import Depends
from .services.filesystem_service import FilesystemService
from .services.pageindex_service import PageIndexService
from .services.openai_service import OpenAIQAService


@lru_cache
def get_filesystem_service() -> FilesystemService:
    return FilesystemService(data_dir=os.environ.get("DATA_DIR", "./data"))


@lru_cache
def get_pageindex_service() -> PageIndexService:
    return PageIndexService(fs=get_filesystem_service())


@lru_cache
def get_qa_service() -> OpenAIQAService:
    return OpenAIQAService(fs=get_filesystem_service())


# FastAPI Depends shortcuts
get_fs = Depends(get_filesystem_service)
get_pageindex = Depends(get_pageindex_service)
get_qa = Depends(get_qa_service)
