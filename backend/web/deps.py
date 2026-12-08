import redis
from fastapi import Depends, Header, HTTPException

from core.database import get_db
from core.redis_client import session_user_id
from core.security import read_token
from repository.user_repository import UserRepository


def current_session(authorization: str | None = Header(default=None), db=Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "로그인이 필요합니다.")
    payload = read_token(authorization.removeprefix("Bearer ").strip())
    if not payload or not payload.get("jti"):
        raise HTTPException(401, "로그인이 만료되었습니다. 다시 로그인하세요.")
    try:
        stored = session_user_id(payload["jti"])
    except redis.RedisError as error:
        raise HTTPException(503, "Redis에 연결하지 못했습니다.") from error
    if stored is None or str(stored) != str(payload.get("sub")):
        raise HTTPException(401, "로그인이 만료되었습니다. 다시 로그인하세요.")
    user = UserRepository(db).find(int(payload["sub"]))
    if not user:
        raise HTTPException(401, "등록된 회원이 아닙니다.")
    return {"user": user, "jti": payload["jti"]}


def current_user(session=Depends(current_session)):
    return session["user"]
