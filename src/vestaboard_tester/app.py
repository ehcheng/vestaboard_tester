import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .board import BoardError, LocalVestaboard
from .characters import CHARACTERS, uniform_matrix

ROOT = Path(__file__).parent
load_dotenv()


class FrameRequest(BaseModel):
    code: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    host = os.getenv("VESTABOARD_HOST", "")
    key = os.getenv("VESTABOARD_LOCAL_API_KEY", "")
    timeout = float(os.getenv("VESTABOARD_VERIFY_TIMEOUT", "8"))
    app.state.board = LocalVestaboard(host, key, verify_timeout=timeout) if host and key else None
    app.state.write_lock = asyncio.Lock()
    yield
    if app.state.board:
        await app.state.board.close()


app = FastAPI(title="Vestaboard Bit Character Tester", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/config")
async def config() -> dict:
    return {
        "configured": app.state.board is not None,
        "characters": [character.__dict__ for character in CHARACTERS],
    }


@app.post("/api/frame")
async def frame(request: FrameRequest) -> dict:
    if app.state.board is None:
        raise HTTPException(503, "Set VESTABOARD_HOST and VESTABOARD_LOCAL_API_KEY")
    try:
        matrix = uniform_matrix(request.code)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if app.state.write_lock.locked():
        raise HTTPException(409, "Another frame is still being sent")
    try:
        async with app.state.write_lock:
            result = await app.state.board.write_verified(matrix)
    except BoardError as exc:
        raise HTTPException(502, str(exc)) from exc
    return {"ok": True, "code": request.code, **result.__dict__}

