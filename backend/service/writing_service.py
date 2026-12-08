import json

from core.math_text import promote_latex
from core.openai_client import generate, openai_enabled
from repository.analysis_repository import AnalysisRepository
from schema.analysis_schema import AnalysisRequest
from service.analysis_service import AnalysisService


HIDDEN = {"evidence", "excerpt", "content", "original", "original_text", "payload", "embedding"}


class WritingService:
    def __init__(self, db):
        self.repository = AnalysisRepository(db)
        self.db = db

    def write(self, request):
        produced = AnalysisService(self.db).analyze(AnalysisRequest(topic=request.requirements.strip()))
        analysis = self.repository.find(produced["analysis_id"])
        if not analysis:
            raise ValueError("조건으로 분석을 저장하지 못했습니다.")
        limit = request.max_chars
        if openai_enabled():
            text = self._draft(request, analysis, limit)
        else:
            text = self._scaffold(request, analysis, limit)
        text = promote_latex(text).strip()
        if len(text) > limit:
            text = text[:limit].rstrip()
        equations = _formula_cards(analysis.result or {})
        return {
            "title": "해결 방안",
            "sections": [{"chapter": "해결 방안", "content": text, "char_count": len(text)}],
            "document": text,
            "char_count": len(text),
            "max_chars": limit,
            "warnings": [],
            "mode": "openai" if openai_enabled() else "practice",
            "output_mode": "solution",
            "equations": equations,
        }

    def _draft(self, request, analysis, limit):
        brief = json.dumps(_public(analysis.result or {}), ensure_ascii=False)[:12000]
        prompt = f"""
고객이 적은 조건:
{request.requirements}

논문 분석에서 고객이 읽을 내용만 골랐습니다. 임베딩 원문은 포함하지 않았습니다.
{brief}

이 조건에 대한 해결 방안을 한국어로 한 편 쓰세요.
포함할 소제목:
## 지적한 한계
## 문제
## 논문에서 찾은 근거
## 해결 방안
## 식과 그래프
## 아직 확인하지 못한 것

규칙:
- 분석에 있는 기법, 변수, 목적함수, 평가, 구조방정식만 근거로 쓰세요.
- 분석에 없는 저자, 계수, 실험 숫자를 만들지 마세요.
- 임베딩 문장과 영어 원문을 그대로 붙이지 마세요. 고객이 읽도록 한국어로 풀어 쓰세요.
- 수식은 글자가 아니라 수학식으로 보이게 쓰세요. 독립된 식은 빈 줄 다음 $$ 와 $$ 사이에 넣으세요. 문장 안 기호는 $ 와 $ 사이에 넣으세요.
- latex 필드의 백슬래시 명령을 달러 없이 본문에 두지 마세요.
- 식과 그래프에서는 분석에 있는 각 수식을 빠뜨리지 마세요. symbols, calculation, application, conditions, limits가 있으면 그 내용을 줄이지 말고 기호, 계산 순서, 고객 조건에 값을 넣는 절차, 결과를 읽는 방법, 성립 조건, 한계로 풀어 쓰세요.
- 논문에서 읽은 식과 조건을 위해 제안하는 식을 문장으로 구분하세요. 제안은 [제안]으로 시작하세요.
- 인용은 분석의 참고 번호 [1], [2]만 쓰세요.
- 공백 포함 {limit}자 이내입니다.
- 소제목과 본문만 출력하세요.
"""
        text = generate(prompt).strip()
        if len(text) > limit:
            text = generate(
                "다음 글을 한국어 설명과 수식의 $$ 구분을 유지한 채 "
                f"공백 포함 {limit}자 이내로 줄이세요.\n\n{text}"
            ).strip()
        return text

    def _scaffold(self, request, analysis, limit):
        lines = [
            "OpenAI 키를 연결하면 같은 조건으로 해결 방안 문장을 채웁니다.",
            f"조건: {request.requirements[:400]}",
        ]
        summary = str((analysis.result or {}).get("summary") or "").strip()
        if summary:
            lines.append(summary[:500])
        for item in _formula_cards(analysis.result or {}):
            latex = str(item.get("latex") or "").strip()
            if not latex:
                continue
            lines.append(f"$$\n{latex}\n$$")
            for label, key in (
                ("설명", "meaning"),
                ("기호", "symbols"),
                ("계산 과정", "calculation"),
                ("응용 방법", "application"),
                ("성립 조건", "conditions"),
                ("한계", "limits"),
            ):
                text = str(item.get(key) or "").strip()
                if text:
                    lines.append(f"{label}: {text}")
        return "\n\n".join(lines)[:limit]


def _formula_cards(result):
    groups = (
        ("equations", ""),
        ("objective_functions", "목적함수"),
        ("evaluation_functions", "평가함수"),
        ("structural_equations", "구조방정식"),
        ("regression_equations", "회귀식"),
    )
    rows = []
    for key, label in groups:
        for item in result.get(key) or []:
            rows.append((item, label))
    model = result.get("research_model") or {}
    for item in model.get("structural_equations") or []:
        rows.append((item, "구조방정식"))
    seen = set()
    cards = []
    for item, label in rows:
        if not isinstance(item, dict):
            continue
        latex = str(item.get("latex") or item.get("structural_latex") or "").strip()
        if not latex or latex in seen:
            continue
        seen.add(latex)
        cards.append(
            {
                "name": item.get("name") or "",
                "category": item.get("category") or label,
                "latex": latex,
                "direction": item.get("direction") or "",
                "status": item.get("status") or "",
                "meaning": item.get("meaning") or "",
                "symbols": item.get("symbols") or "",
                "calculation": item.get("calculation") or "",
                "application": item.get("application") or "",
                "conditions": item.get("conditions") or "",
                "limits": item.get("limits") or "",
            }
        )
    return cards


def _public(value):
    if isinstance(value, dict):
        return {key: _public(item) for key, item in value.items() if key not in HIDDEN}
    if isinstance(value, list):
        return [_public(item) for item in value]
    return value
