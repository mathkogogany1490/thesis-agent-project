import json
import shutil
from pathlib import Path

import fitz

from core.database import MAX_PAGES, STORAGE_DIR
from core.openai_client import embed, generate_json, openai_enabled, provider_name
from core.text_tools import db_text, detect_language, split_text
from model.paper import Paper, PaperChunk
from repository.analysis_repository import AnalysisRepository
from repository.paper_repository import PaperRepository


def _without_null(value):
    if isinstance(value, str):
        return db_text(value)
    if isinstance(value, list):
        return [_without_null(item) for item in value]
    if isinstance(value, dict):
        return {db_text(key): _without_null(item) for key, item in value.items()}
    return value


def visual_text(item):
    labels = {"equation": "수식", "figure": "그림", "table": "표"}
    lines = [labels.get(item.get("kind"), "내용")]
    for key in ("title", "latex", "description"):
        value = db_text(item.get(key)).strip()
        if value:
            lines.append(value)
    data = item.get("data")
    if data not in (None, "", []):
        lines.append(db_text(json.dumps(data, ensure_ascii=False))[:2000])
    return "\n".join(lines).strip()


EMPTY_SUMMARY = {
    "language": "ko",
    "techniques": [],
    "theories": [],
    "independent_variables": [],
    "dependent_variables": [],
    "evaluation_variables": [],
    "research_model": {
        "name": "",
        "summary": "",
        "latent_variables": [],
        "paths": [],
        "structural_equations": [],
    },
    "structural_equations": [],
    "objective_functions": [],
    "correlations": [],
    "graphs": [],
    "note": "",
}


class PaperService:
    def __init__(self, db):
        self.repository = PaperRepository(db)
        self.db = db

    def upload(self, filename, data):
        provider = provider_name()
        paper = self.repository.add(
            Paper(
                title=Path(filename).stem[:300] or "논문",
                filename=Path(filename).name[:300],
                status="processing",
                provider=provider,
                language="ko",
                summary=dict(EMPTY_SUMMARY),
                message="",
            )
        )
        folder = STORAGE_DIR / str(paper.id)
        folder.mkdir(parents=True, exist_ok=True)
        pdf_path = folder / "source.pdf"
        pdf_path.write_bytes(data)

        warnings = []
        read_pages = 0
        total_pages = 0
        page_texts = []
        collected = []
        try:
            document = fitz.open(pdf_path)
            total_pages = len(document)
            preview = []
            for index in range(min(total_pages, 3)):
                preview.append(document[index].get_text("text") or "")
            language = detect_language("\n".join(preview))
            paper.language = language
            for index in range(min(total_pages, MAX_PAGES)):
                page = document[index]
                number = index + 1
                read_pages += 1
                image_path = folder / f"page_{number}.png"
                page.get_pixmap(matrix=fitz.Matrix(1.3, 1.3)).save(image_path)
                text = page.get_text("text") or ""
                page_texts.append(text)
                image_ref = {"image_path": f"/storage/{paper.id}/page_{number}.png"}
                pieces = split_text(text)
                for piece in pieces:
                    self._save_chunk(paper, number, "text", piece, image_ref, provider, language)
                    collected.append({"kind": "text", "page": number, "content": piece[:900]})
                text_saved = bool(pieces)
                if openai_enabled() and not text_saved:
                    text_saved = self._read_prose(
                        paper, number, image_path, provider, language, collected
                    )
                if openai_enabled():
                    warnings.extend(
                        self._read_visuals(
                            paper,
                            number,
                            text,
                            image_path,
                            provider,
                            language,
                            collected,
                            has_images=bool(page.get_images()),
                            text_saved=text_saved,
                        )
                    )
            document.close()
            paper.page_count = read_pages
            paper.summary = self._summarize(language, collected)
            paper.status = "completed"
            language_label = "영어" if language == "en" else "한국어"
            if openai_enabled():
                paper.message = (
                    f"분야와 관계없이 {language_label} 문장을 임베딩했습니다. "
                    "수식이 있으면 LaTeX로, 그래프·작품·사진·표가 있으면 그 글을 임베딩했습니다. "
                    "연구 분석은 이 벡터에서 가까운 내용을 찾습니다."
                )
            else:
                paper.message = (
                    f"분야와 관계없이 {language_label} 문장과 본문의 수식을 임베딩했습니다. "
                    "그림과 표는 OpenAI 키를 넣은 뒤 이 논문을 다시 등록하면 페이지 그림에서 읽어 임베딩합니다."
                )
            if language == "en":
                paper.message += " 분석 요청은 영어로 바꿔 이 논문의 영어 저장본에서 찾습니다."
            if total_pages > MAX_PAGES:
                paper.message += f" 앞 {MAX_PAGES}페이지만 읽었습니다."
            if warnings:
                paper.message += " " + " ".join(warnings[:2])
        except Exception as error:
            self.db.rollback()
            paper = self.repository.find(paper.id)
            paper.status = "error"
            paper.message = db_text(error)[:1000]
        return self.repository.save(paper)

    def _read_prose(self, paper, number, image_path, provider, language, collected):
        language_rule = "영어 문장은 영어 그대로 적으세요." if language == "en" else "한국어 문장은 한국어로 적으세요."
        result = self._ask_json(
            f"""
이 페이지에 보이는 본문 문장만 paragraphs에 적으세요.
문과, 이과, 공과, 예술 등 분야를 가리지 마세요.
수식, 그림 설명, 표 칸은 넣지 마세요.
{language_rule}
JSON:
{{"paragraphs": []}}
""",
            image_path.read_bytes(),
        )
        saved = False
        paragraphs = result.get("paragraphs") if isinstance(result, dict) else []
        image_ref = {"image_path": f"/storage/{paper.id}/page_{number}.png"}
        for paragraph in paragraphs or []:
            for piece in split_text(paragraph):
                self._save_chunk(paper, number, "text", piece, image_ref, provider, language)
                collected.append({"kind": "text", "page": number, "content": piece[:900]})
                saved = True
        return saved

    def _read_visuals(self, paper, number, text, image_path, provider, language, collected, has_images=False, text_saved=False):
        warnings = []
        language_rule = "영어 페이지이면 제목과 설명도 영어로 쓰세요. 번역하지 마세요." if language == "en" else "한국어로 설명하세요."
        field_rule = "문과, 이과, 공과, 예술 등 어떤 분야든 보이는 것만 적으세요. 그 분야에 없는 수식, 축, 숫자는 만들지 마세요."
        image = image_path.read_bytes()
        saved = self._store_visual_items(
            paper,
            number,
            self._ask_visuals(
                f"""
이 논문 페이지에서 수식, 그림, 표를 항목으로 만드세요.
본문 문단은 넣지 마세요.
수식이 보이면 latex에 LaTeX만 적으세요. 설명은 latex에 넣지 마세요.
그림은 그래프, 도표, 사진, 작품, 악보, 지도, 도해를 포함합니다. 보이는 내용을 description에 적으세요.
표는 보이는 칸을 data에 적으세요.
{field_rule}
{language_rule}
페이지에서 읽힌 문장:
{text[:4000]}
""",
                image,
            ),
            provider,
            language,
            collected,
        )
        if has_images and "figure" not in saved:
            saved.update(
                self._store_visual_items(
                    paper,
                    number,
                    self._ask_visuals(
                        f"""
이 페이지의 그림만 고르세요. 그래프, 도표, 사진, 작품, 악보, 지도, 도해가 보이면 figure로 적으세요.
같이 보이는 식은 equation으로 두고 latex에 LaTeX만 적으세요. 표는 table입니다.
보이지 않으면 items는 빈 배열입니다.
{field_rule}
{language_rule}
""",
                        image,
                    ),
                    provider,
                    language,
                    collected,
                )
            )
        if not text_saved and not saved:
            warnings.append(f"{number}쪽은 문장, 수식, 그림, 표를 읽지 못했습니다.")
        return warnings

    def _ask_json(self, prompt, image):
        try:
            result = generate_json(prompt + "\n읽을 수 없는 내용은 만들지 마세요.", image)
        except Exception:
            return {}
        return result if isinstance(result, dict) else {}

    def _ask_visuals(self, prompt, image):
        result = self._ask_json(
            prompt
            + """
JSON:
{
  "items": [
    {"kind": "equation", "title": "", "latex": "", "description": "", "data": null}
  ]
}
kind는 equation, figure, table 중 하나입니다.
""",
            image,
        )
        return result.get("items") if isinstance(result, dict) else []

    def _store_visual_items(self, paper, number, items, provider, language, collected):
        saved = set()
        for item in items or []:
            if not isinstance(item, dict):
                continue
            kind = item.get("kind") or "figure"
            if kind not in {"equation", "figure", "table"}:
                continue
            item["kind"] = kind
            if kind == "equation":
                content = db_text(item.get("latex")).strip()
            else:
                content = visual_text(item)
            if not content or (kind != "equation" and content.count("\n") < 1 and len(content) < 8):
                continue
            item["image_path"] = f"/storage/{paper.id}/page_{number}.png"
            self._save_chunk(paper, number, kind, content, item, provider, language)
            collected.append({"kind": kind, "page": number, "content": content[:900]})
            saved.add(kind)
        return saved

    def _summarize(self, language, collected):
        summary = dict(EMPTY_SUMMARY)
        summary["language"] = language
        if not openai_enabled():
            summary["structural_equations"] = [
                {"latex": item["content"][:300], "meaning": f"{item['page']}쪽", "source_page": item["page"]}
                for item in collected
                if item["kind"] == "equation"
            ][:8]
            summary["graphs"] = [
                {"description": item["content"][:300], "source_page": item["page"]}
                for item in collected
                if item["kind"] == "figure"
            ][:8]
            summary["note"] = "키 없이 저장해서 기법, 독립변수, 구조방정식 해석은 비어 있습니다."
            return summary
        sample = collected[:16]
        language_rule = "항목의 문장은 논문 언어인 영어로 유지하세요." if language == "en" else "항목의 문장은 한국어로 정리하세요."
        try:
            parsed = generate_json(
                f"""
아래는 한 논문에서 읽은 조각입니다.
논문 분야는 문과, 이과, 공과, 예술 등 제한이 없습니다. 그 논문에 있는 내용만 채우세요.
{language_rule}
논문에 없는 기법, 개념, 변수, 수식, 상관계수, 그림은 만들지 마세요.
수식이나 변수가 없으면 그 배열은 비우세요.
연구 모형이나 구조방정식 모형이 글에 있으면 research_model만 채우세요. 없으면 이름과 설명은 빈 문자열이고 배열은 비우세요.
상관계수가 글에 없으면 coefficient는 빈 문자열입니다.

조각:
{json.dumps(sample, ensure_ascii=False)[:12000]}

JSON:
{{
  "techniques": [],
  "theories": [],
  "independent_variables": [{{"name": "", "symbol": "", "meaning": ""}}],
  "dependent_variables": [{{"name": "", "symbol": "", "meaning": ""}}],
  "evaluation_variables": [{{"name": "", "meaning": ""}}],
  "research_model": {{
    "name": "",
    "summary": "",
    "latent_variables": [{{"name": "", "role": "", "indicators": ""}}],
    "paths": [{{"from": "", "to": "", "coefficient": ""}}],
    "structural_equations": [{{"latex": "", "meaning": ""}}]
  }},
  "structural_equations": [{{"latex": "", "meaning": ""}}],
  "objective_functions": [{{"latex": "", "direction": "", "meaning": ""}}],
  "correlations": [{{"independent": "", "dependent": "", "coefficient": "", "note": ""}}],
  "graphs": [{{"description": ""}}]
}}
"""
            )
        except Exception:
            summary["note"] = "논문 요약 생성을 건너뛰었습니다. 문장 검색은 저장되어 있습니다."
            return summary
        if not isinstance(parsed, dict):
            summary["note"] = "논문 요약 형식이 비어 있습니다."
            return summary
        for key in EMPTY_SUMMARY:
            if key in parsed:
                summary[key] = parsed[key]
        summary["language"] = language
        summary["note"] = ""
        return summary

    def _save_chunk(self, paper, page, kind, content, payload, provider, language):
        content = db_text(content).strip()
        if not content:
            return
        self.repository.add_chunk(
            PaperChunk(
                paper_id=paper.id,
                page=page,
                kind=kind,
                content=content[:8000],
                payload=_without_null(payload),
                provider=provider,
                language=language,
                embedding=embed(content[:6000]),
            )
        )

    def remove(self, paper_id):
        paper = self.repository.find(paper_id)
        if not paper:
            return False
        AnalysisRepository(self.db).delete_by_paper(paper.id)
        folder = STORAGE_DIR / str(paper.id)
        self.repository.delete(paper)
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)
        return True
