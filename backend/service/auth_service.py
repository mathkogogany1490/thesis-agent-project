import re

import redis

from core.redis_client import drop_session, save_session
from core.security import TOKEN_SECONDS, hash_password, make_token, verify_password
from model.user import User
from repository.user_repository import UserRepository

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthService:
    def __init__(self, db):
        self.repository = UserRepository(db)

    def signup(self, request):
        email = request.email.strip().lower()
        if not EMAIL_PATTERN.match(email):
            raise ValueError("이메일 형식이 아닙니다.")
        if self.repository.find_by_email(email):
            raise ValueError("이미 등록된 이메일입니다.")
        user = self.repository.add(User(email=email, password_hash=hash_password(request.password)))
        return self._session(user)

    def login(self, request):
        email = request.email.strip().lower()
        user = self.repository.find_by_email(email)
        if not user or not verify_password(request.password, user.password_hash):
            raise ValueError("이메일 또는 비밀번호가 맞지 않습니다.")
        return self._session(user)

    def logout(self, jti):
        try:
            drop_session(jti)
        except redis.RedisError as error:
            raise ValueError("Redis에 연결하지 못했습니다.") from error

    def _session(self, user):
        token, jti = make_token(user.id, user.email)
        try:
            save_session(jti, user.id, TOKEN_SECONDS)
        except redis.RedisError as error:
            raise ValueError("Redis에 연결하지 못했습니다.") from error
        return {"token": token, "user": {"id": user.id, "email": user.email}}
