import subprocess
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
import uvicorn

from src.infra.env import env
from src.infra.errors import register
from src.rfqs.routes import router


app = FastAPI(title="gocomet_oa")
app.add_middleware(CORSMiddleware, allow_origins=[env.WEB_URL], allow_methods=["*"], allow_headers=["*"])
app.include_router(router)
register(app)


@app.get("/health", response_class=PlainTextResponse)
async def health(): return "ok"


def dev():
    uvicorn.run("src.main:app", reload=True, port=env.PORT)


def start():
    subprocess.Popen([sys.executable, "-m", "celery", "-A", "src.jobs.worker", "worker", "-B", "--concurrency=1", "--without-gossip", "--without-mingle", "--without-heartbeat", "--loglevel=info"])
    uvicorn.run("src.main:app", host="0.0.0.0", port=env.PORT)
