import hashlib
import hmac
import os
import time
import uuid

import jwt

SECRET = os.getenv("AUTH_SECRET", "research-class-secret-key-32bytes")
TOKEN_SECONDS = int(os.getenv("JWT_EXPIRE_SECONDS", str(60 * 60 * 24 * 7)))
ALGORITHM = "HS256"


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000).hex()
    return hmac.compare_digest(digest, digest_hex)


def make_token(user_id, email):
    jti = uuid.uuid4().hex
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "email": email,
        "jti": jti,
        "iat": now,
        "exp": now + TOKEN_SECONDS,
    }
    token = jwt.encode(payload, SECRET, algorithm=ALGORITHM)
    return token, jti


def read_token(token):
    try:
        return jwt.decode(token, SECRET, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
