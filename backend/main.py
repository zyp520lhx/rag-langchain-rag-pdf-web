from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.config import get_settings
from backend.rag_service import PaperRagService


settings = get_settings()
rag_service = PaperRagService(settings)

app = FastAPI(
    title="Academic Paper LangChain RAG",
    description="研究生论文文献 PDF 专用 RAG 问答系统",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(frontend_dir / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/documents")
def list_documents() -> dict[str, list[dict[str, int | str]]]:
    files = []
    for path in sorted(settings.upload_path.glob("*.pdf")):
        files.append(
            {
                "name": path.name,
                "size": path.stat().st_size,
            }
        )
    return {"documents": files}


@app.post("/api/upload")
async def upload_pdfs(files: list[UploadFile] = File(...)) -> dict[str, object]:
    if not files:
        raise HTTPException(status_code=400, detail="请选择至少一个 PDF 文件。")

    saved_paths: list[Path] = []
    for file in files:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail=f"{file.filename} 不是 PDF 文件。")

        safe_name = Path(file.filename).name
        target = settings.upload_path / f"{uuid4().hex[:8]}_{safe_name}"
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail=f"{safe_name} 文件为空。")
        target.write_bytes(content)
        saved_paths.append(target)

    try:
        result = rag_service.ingest_pdfs(saved_paths)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF 处理失败：{exc}") from exc

    return {
        "uploaded": [path.name for path in saved_paths],
        **result,
    }


@app.post("/api/ask")
def ask_question(payload: AskRequest) -> dict[str, object]:
    try:
        return rag_service.ask(payload.question.strip())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"问答生成失败：{exc}") from exc


@app.delete("/api/documents")
def clear_documents() -> dict[str, str]:
    for path in settings.upload_path.glob("*.pdf"):
        path.unlink(missing_ok=True)

    try:
        rag_service.clear()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"清空向量库失败：{exc}") from exc

    return {"message": "已清空上传论文和本地向量库。"}
