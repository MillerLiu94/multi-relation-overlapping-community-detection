"""將領域錯誤集中轉換為 HTTP 回應。"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..errors import ConflictError, NotFoundError

GENERIC_NOT_FOUND = "找不到指定的資料。"


def _detail(error: Exception, fallback: str = "") -> str:
    message = str(error).strip()
    return message or fallback


def install_error_handlers(app: FastAPI) -> None:
    """在應用層統一對應領域錯誤，路由不必逐一重複 try/except。"""
    @app.exception_handler(FileNotFoundError)
    async def not_found(_: Request, error: FileNotFoundError):
        detail = _detail(error, GENERIC_NOT_FOUND) if isinstance(error, NotFoundError) else GENERIC_NOT_FOUND
        return JSONResponse(status_code=404, content={"detail": detail})

    @app.exception_handler(ConflictError)
    async def conflict(_: Request, error: ConflictError):
        return JSONResponse(status_code=409, content={"detail": _detail(error)})

    @app.exception_handler(ValueError)
    async def invalid(_: Request, error: ValueError):
        return JSONResponse(status_code=422, content={"detail": _detail(error)})
