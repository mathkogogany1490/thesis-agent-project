import hashlib
import json
import math
import re

DIMENSION = 1536


def db_text(value):
    return str(value or "").replace("\x00", "")


def split_text(text, size=900, overlap=120):
    text = re.sub(r"\s+", " ", db_text(text)).strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def loads_json(raw):
    text = (raw or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("JSON 객체를 찾지 못했습니다.")
    return json.loads(text[start : end + 1])


def local_embed(text):
    vector = [0.0] * DIMENSION
    tokens = re.findall(r"[가-힣A-Za-z0-9]+", (text or "").lower())
    if not tokens:
        tokens = ["empty"]
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:2], "big") % DIMENSION
        sign = 1.0 if digest[2] % 2 == 0 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def detect_language(text):
    hangul = len(re.findall(r"[가-힣]", text or ""))
    latin = len(re.findall(r"[A-Za-z]", text or ""))
    if latin >= 40 and latin > hangul * 1.5:
        return "en"
    if hangul > latin:
        return "ko"
    return "en" if latin > hangul else "ko"


def chapter_budget(max_chars, chapters):
    overhead = sum(len(chapter) + 6 for chapter in chapters)
    available = max_chars - overhead
    if available <= 0 or not chapters:
        raise ValueError("글자 수 제한이 너무 작습니다.")
    return available // len(chapters)
