from fastapi import APIRouter, Depends, HTTPException

from core.database import get_db
from repository.analysis_repository import AnalysisRepository
from schema.analysis_schema import AnalysisRequest
from service.analysis_service import AnalysisService
from web.deps import current_user

router = APIRouter(prefix="/api/analysis", tags=["Analysis"], dependencies=[Depends(current_user)])


@router.post("")
def analyze(request: AnalysisRequest, db=Depends(get_db)):
    try:
        return AnalysisService(db).analyze(request)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("")
def list_analyses(db=Depends(get_db)):
    rows = AnalysisRepository(db).latest()
    return [
        {
            "analysis_id": row.id,
            "topic": row.topic,
            "provider": row.provider,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.get("/{analysis_id}")
def get_analysis(analysis_id: int, db=Depends(get_db)):
    analysis = AnalysisRepository(db).find(analysis_id)
    if not analysis:
        raise HTTPException(404, "분석 결과가 없습니다.")
    return {
        "analysis_id": analysis.id,
        "topic": analysis.topic,
        "result": analysis.result,
        "sources": analysis.sources,
        "provider": analysis.provider,
    }
