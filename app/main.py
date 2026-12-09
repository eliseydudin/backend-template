from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.user import create_superuser
from app.lib.exceptions.http import HTTPException, ValidationError
from app.lib.logger import get_logger, setup_logger
from app.lib.responses import responses
from app.middleware.cors import CORSMiddleware
from app.routers.admin import router as admin_router
from app.routers.auth import router as auth_router

logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logger(logger)
    await create_superuser()
    logger.info("Setup completed")

    yield


app = FastAPI(lifespan=lifespan)
app.include_router(admin_router)
app.include_router(auth_router)

app.add_middleware(CORSMiddleware)


@app.exception_handler(HTTPException)
async def handle_http_exceptions(_app, error: HTTPException):
    return JSONResponse(
        error.dump_python(),
        status_code=error.status_code,
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_app, error: RequestValidationError):
    return JSONResponse(
        ValidationError.from_fastapi(error).dump_python(),
        status_code=ValidationError.status_code,
    )


@app.get("/health", responses=responses())
async def health():
    return {"status": "ok"}
