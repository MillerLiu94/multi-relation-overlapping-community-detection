"""HTTP 路由共用的 FastAPI 依賴。"""
from typing import Annotated

from fastapi import Depends, Request

from ..datasets.store import DatasetStore


def get_store(request: Request) -> DatasetStore:
    return request.app.state.store


StoreDep = Annotated[DatasetStore, Depends(get_store)]
