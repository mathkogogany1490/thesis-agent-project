import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from core.text_tools import chapter_budget, detect_language, loads_json, local_embed, split_text


def test_split_and_budget():
    assert "\x00" not in split_text("a\x00b c")[0]
    assert len(split_text("가" * 2000, 900, 120)) >= 2
    assert chapter_budget(8000, ["초록", "서론"]) > 0
    try:
        chapter_budget(10, ["긴제목입니다"])
        raise AssertionError("small budget should fail")
    except ValueError:
        pass


def test_language():
    assert detect_language("The clustering objective minimizes the squared distance.") == "en"
    assert detect_language("군집의 목적함수는 제곱거리를 줄인다. " * 5) == "ko"


def test_json_and_embed():
    parsed = loads_json('설명\n```json\n{"a": 1}\n```')
    assert parsed["a"] == 1
    vector = local_embed("군집 목적함수")
    assert len(vector) == 1536
    assert abs(sum(value * value for value in vector) - 1) < 1e-6


if __name__ == "__main__":
    test_split_and_budget()
    test_language()
    test_json_and_embed()
    print("tools ok")
