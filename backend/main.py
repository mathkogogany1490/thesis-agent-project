import redis
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from core.database import STORAGE_DIR, init_db
from core.redis_client import get_redis
from web.analysis_api import router as analysis_router
from web.auth_api import router as auth_router
from web.paper_api import router as paper_router
from web.writing_api import router as writing_router

init_db()

app = FastAPI(title="논문 분석 실습")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(paper_router)
app.include_router(analysis_router)
app.include_router(writing_router)
app.mount("/storage", StaticFiles(directory=STORAGE_DIR), name="storage")


@app.get("/api/health")
def health():
    try:
        get_redis().ping()
    except redis.RedisError as error:
        raise HTTPException(503, "Redis에 연결하지 못했습니다.") from error
    return {"status": "ok"}
