from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from core.database import MAX_UPLOAD_BYTES, STORAGE_DIR, get_db
from repository.paper_repository import PaperRepository
from schema.paper_schema import ChunkResponse, PaperResponse
from service.paper_service import PaperService
from web.deps import current_user

router = APIRouter(prefix="/api/papers", tags=["Paper"], dependencies=[Depends(current_user)])


@router.post("/upload", response_model=PaperResponse)
def upload_paper(file: UploadFile = File(...), db=Depends(get_db)):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "파일 크기가 너무 큽니다.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(400, "PDF만 등록할 수 있습니다.")
    return PaperService(db).upload(file.filename or "paper.pdf", data)


@router.get("", response_model=list[PaperResponse])
def get_papers(db=Depends(get_db)):
    return PaperRepository(db).find_all()


@router.get("/{paper_id}")
def get_paper(paper_id: int, db=Depends(get_db)):
    repository = PaperRepository(db)
    paper = repository.find(paper_id)
    if not paper:
        raise HTTPException(404, "논문이 없습니다.")
    chunks = [
        ChunkResponse(
            id=chunk.id,
            page=chunk.page,
            kind=chunk.kind,
            content=chunk.content[:800],
            payload=chunk.payload or {},
        )
        for chunk in repository.chunks(paper_id)
    ]
    return {
        "paper": PaperResponse.model_validate(paper),
        "chunks": chunks,
    }


@router.get("/{paper_id}/pages/{page}")
def get_page_image(paper_id: int, page: int):
    path = STORAGE_DIR / str(paper_id) / f"page_{page}.png"
    if not path.is_file():
        raise HTTPException(404, "페이지 그림이 없습니다.")
    return FileResponse(path)


@router.delete("/{paper_id}")
def delete_paper(paper_id: int, db=Depends(get_db)):
    if not PaperService(db).remove(paper_id):
        raise HTTPException(404, "논문이 없습니다.")
    return {"message": "삭제했습니다."}
