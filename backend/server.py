"""旅行时光机 API + 前端托管"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from db import init_db, close_db
from trips import router as trips_router

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
MUSIC_DIR = os.path.join(os.path.dirname(__file__), "..", "music")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()

app = FastAPI(title="旅行时光机", version="2.1", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
app.include_router(trips_router)

@app.get("/api/health")
async def health():
    return {"status":"ok","service":"travel-time-machine"}

@app.get("/")
async def root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/landing")
async def landing():
    return FileResponse(os.path.join(FRONTEND_DIR, "landing.html"))

@app.get("/history")
async def history_page():
    return FileResponse(os.path.join(FRONTEND_DIR, "history.html"))

@app.get("/progress")
async def progress_page():
    return FileResponse(os.path.join(FRONTEND_DIR, "progress.html"))

# 静态文件（CSS / JS / 图片）
app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")
app.mount("/img", StaticFiles(directory=os.path.join(FRONTEND_DIR, "img")), name="img")
app.mount("/music", StaticFiles(directory=MUSIC_DIR), name="music")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "8001"))
    # reload=False：Windows 下避免子进程泄漏，Ctrl+C 即干净退出
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=False)
