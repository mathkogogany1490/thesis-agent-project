from fastapi import APIRouter, Depends, HTTPException

from core.database import get_db
from schema.writing_schema import WritingRequest
from service.writing_service import WritingService
from web.deps import current_user

router = APIRouter(prefix="/api/writing", tags=["Writing"], dependencies=[Depends(current_user)])


@router.post("")
def write_paper(request: WritingRequest, db=Depends(get_db)):
    try:
        return WritingService(db).write(request)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
