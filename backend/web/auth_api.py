from fastapi import APIRouter, Depends, HTTPException

from core.database import get_db
from schema.auth_schema import LoginRequest, SignupRequest, UserResponse
from service.auth_service import AuthService
from web.deps import current_session, current_user

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/signup")
def signup(request: SignupRequest, db=Depends(get_db)):
    try:
        return AuthService(db).signup(request)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.post("/login")
def login(request: LoginRequest, db=Depends(get_db)):
    try:
        return AuthService(db).login(request)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/me", response_model=UserResponse)
def me(user=Depends(current_user)):
    return UserResponse(id=user.id, email=user.email)


@router.post("/logout")
def logout(session=Depends(current_session), db=Depends(get_db)):
    try:
        AuthService(db).logout(session["jti"])
    except ValueError as error:
        raise HTTPException(503, str(error)) from error
    return {"message": f"{session['user'].email} 로그아웃"}
