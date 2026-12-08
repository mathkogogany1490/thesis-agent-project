import json
import logging
import re
from prompts.search_prompt import build_search_prompt
from prompts.analysis_prompt import build_analysis_prompt
from prompts.equation_prompt import build_equation_prompt
from prompts.equation_explanation_prompt import build_equation_explanation_prompt
from prompts.translation_prompt import build_translation_prompt
from prompts.generalization_prompt import build_generalization_prompt

logger = logging.getLogger(__name__)

from core.openai_client import embed, generate_json, provider_name
from core.text_tools import detect_language
from repository.analysis_repository import AnalysisRepository
from repository.paper_repository import PaperRepository
from service.result_presentation import present_result

FACETS = [
    ("technique", None, "사용하는 기법"),
    ("theory", "text", "필요한 이론"),
    ("independent_variable", "text", "독립변수"),
    ("dependent_variable", "text", "종속변수"),
    ("evaluation_variable", "text", "평가변수"),
    ("research_model", "text", "연구 모형 구조방정식"),
    ("structural_equation", "equation", "구조방정식"),
    ("correlation", "text", "독립변수와 종속변수의 상관"),
    ("objective_function", "equation", "목적함수"),
    ("statistical_test", "text", "카이제곱 ANOVA t 검정"),
    ("graph", "figure", "그래프"),
]


def _korean_prose(value):
    text = str(value or "").strip()
    hangul = len(re.findall(r"[가-힣]", text))
    return text if hangul >= 12 else ""


def _customer_text(value, excerpt):
    text = " ".join(str(value or "").split())
    quote = " ".join(str(excerpt or "").split())
    if quote and text.startswith(quote):
        text = text[len(quote) :].strip()
    return text


def empty_result():
    return {
        "summary": "",
        "generalization": {
            "principle": "",
            "applies_when": "",
            "does_not_apply_when": "",
            "for_customer": "",
        },
        "request_reading": {
            "refined_question": "",
            "limitation": "",
            "problem": "",
            "proposed_method": "",
            "search_languages": [],
            "search_queries": [],
        },
        "research_gap": "",
        "techniques": [],
        "theories": [],
        "variables": [],
        "relationships": [],
        "research_model": {
            "name": "",
            "summary": "",
            "latent_variables": [],
            "paths": [],
            "structural_equations": [],
        },
        "structural_equations": [],
        "correlations": [],
        "objective_functions": [],
        "evaluation_functions": [],
        "regression_equations": [],
        "paths": [],
        "graphs": [],
        "equations": [],
        "figures": [],
        "tables": [],
        "hypotheses": [],
        "statistical_tests": [],
        "suggestions": [],
        "evidence_notes": [],
        "experiment_design": "",
        "limitations": [],
        "mode": "practice",
    }


class AnalysisService:
    def __init__(self, db):
        self.papers = PaperRepository(db)
        self.analyses = AnalysisRepository(db)

    def analyze(self, request):
        provider = provider_name()
        papers = self.papers.find_all()
        if not papers:
            raise ValueError("먼저 논문 PDF를 한 편 이상 등록하세요.")
        if any(paper.provider != provider for paper in papers):
            raise ValueError("저장 방식이 현재 키 설정과 다릅니다. 논문을 다시 등록하세요.")
        languages = sorted({(paper.language or "ko") for paper in papers})
        titles = {paper.id: paper.title for paper in papers}
        reading, plan = self._plan(request.topic, languages)
        found = {}
        for item in plan:
            rows = self._search(item, request.top_k, provider)
            for chunk, distance in rows:
                found[chunk.id] = self._source(chunk, float(distance), titles)
        ranked = sorted(found.values(), key=lambda item: item["distance"])
        reserved = [item for item in ranked if item["kind"] == "equation"][:15]
        reserved_ids = {item["source_id"] for item in reserved}
        rest = [item for item in ranked if item["source_id"] not in reserved_ids]
        sources = reserved + rest[: max(0, 30 - len(reserved))]
        if not sources:
            raise ValueError("등록된 논문에서 요청과 가까운 문장, 수식, 그래프를 찾지 못했습니다.")
        cited = {item["paper_id"] for item in sources}
        summaries = [
            {
                "paper": titles.get(paper.id, ""),
                "research_model": (paper.summary or {}).get("research_model") or {},
                "structural_equations": (paper.summary or {}).get("structural_equations") or [],
            }
            for paper in papers
            if paper.id in cited
        ]
        if provider == "openai":
            result = self._interpret(request.topic, reading, sources, summaries)
            self._extract_equations(request.topic, sources, result)
            self._explain_formulas(request.topic, sources, result)
        else:
            result = self._practice(request.topic, reading, sources, languages)
        if provider != "openai":
            result = self._with_research_model(result, summaries)
        result = self._attach_evidence(result, sources)
        if provider == "openai":
            used = self._cited_sources(result, sources)
            readings = self._read_in_korean(reading, used)
            result = self._generalize(request.topic, reading, result, readings)
        result = present_result(result, sources)
        result["request_reading"] = reading
        saved = self.analyses.save(request.topic, result, sources, provider)
        return {
            "analysis_id": saved.id,
            "result": result,
            "sources": sources,
        }

    def _plan(self, topic, languages):
        reading = {
            "refined_question": topic.strip(),
            "limitation": "",
            "problem": "",
            "proposed_method": "",
            "search_languages": languages,
            "search_queries": [],
        }
        if provider_name() != "openai":
            reading["refined_question"] = ""
            plan = self._queries_from_question(topic.strip(), languages)
            reading["search_queries"] = [item["query"] for item in plan]
            return reading, plan
        language_rule = (
            "등록 논문에 영어가 있습니다. 검색 문장은 논문에 저장된 언어로 쓰세요. 영어 논문이면 같은 뜻을 영어 문장으로도 만드세요."
            if "en" in languages
            else "등록 논문은 한국어입니다. 검색 문장은 한국어로 쓰세요."
        )
        try:
            planned = generate_json(
                build_search_prompt(topic, languages, language_rule)
            )
        except Exception:
            logger.exception("Research search planning failed")
            planned = {}
        if isinstance(planned, dict) and (planned.get("refined_question") or "").strip():
            reading["refined_question"] = planned["refined_question"].strip()
            reading["limitation"] = planned.get("limitation") or ""
            reading["problem"] = planned.get("problem") or ""
            reading["proposed_method"] = planned.get("proposed_method") or ""
            cleaned = []
            for item in planned.get("queries") or []:
                if not isinstance(item, dict) or not str(item.get("query") or "").strip():
                    continue
                language = item.get("language") if item.get("language") in languages else languages[0]
                kind = item.get("kind") if item.get("kind") in {"text", "equation", "figure", "table"} else None
                cleaned.append(
                    {
                        "query": str(item["query"]).strip(),
                        "kind": kind,
                        "language": language,
                    }
                )
            plan = self._queries_from_question(reading["refined_question"], languages, cleaned[:12])
            plan = self._with_concept_queries(topic, languages, plan)
            reading["search_queries"] = [item["query"] for item in plan]
            return reading, plan
        plan = self._with_concept_queries(topic, languages, self._queries_from_question(reading["refined_question"], languages))
        reading["search_queries"] = [item["query"] for item in plan]
        return reading, plan

    def _queries_from_question(self, question, languages, queries=None):
        prepared = []
        covered = set()
        for item in queries or []:
            key = (item.get("kind"), item.get("language"), item.get("query"))
            if key in covered:
                continue
            covered.add(key)
            prepared.append(item)
        for language in languages:
            for kind in ("text", "equation", "figure", "table"):
                if any(item.get("kind") == kind and item.get("language") == language for item in prepared):
                    continue
                prepared.append({"query": question, "kind": kind, "language": language})
        return prepared

    def _with_concept_queries(self, topic, languages, queries):
        text = (topic or "").lower()
        keys = ("군집", "밀도", "분포", "차원", "정규", "주성분", "pca", "cluster", "density", "gaussian", "normal")
        if not any(key in text for key in keys):
            return queries
        concepts = [
            ("normal distribution Gaussian probability density", "equation"),
            ("principal component analysis PCA covariance eigenvector", "equation"),
            ("low-density region minimum density separation", "text"),
            ("clustering algorithm mixture model", "text"),
        ]
        prepared = list(queries)
        existing = {item.get("query") for item in prepared}
        for language in languages:
            if language != "en" and "en" in languages:
                continue
            for query, kind in concepts:
                if query in existing:
                    continue
                prepared.append({"query": query, "kind": kind, "language": language})
                existing.add(query)
        return prepared

    def _search(self, item, top_k, provider):
        vector = embed(item["query"])
        rows = self.papers.search(vector, top_k, provider, item.get("kind"), item.get("language"))
        if not rows and item.get("kind"):
            rows = self.papers.search(vector, top_k, provider, None, item.get("language"))
        if not rows and item.get("language"):
            rows = self.papers.search(vector, top_k, provider, item.get("kind"))
        return rows

    def _with_research_model(self, result, summaries):
        model = result.get("research_model")
        if not isinstance(model, dict):
            model = {
                "name": "",
                "summary": "",
                "latent_variables": [],
                "paths": [],
                "structural_equations": [],
            }
        equations = [
            item
            for item in (model.get("structural_equations") or [])
            if isinstance(item, dict) and item.get("latex")
        ]
        paths = [
            item
            for item in (model.get("paths") or [])
            if isinstance(item, dict) and item.get("from") and item.get("to")
        ]
        latents = [
            item for item in (model.get("latent_variables") or []) if isinstance(item, dict) and item.get("name")
        ]
        if not equations:
            equations = [
                item
                for item in (result.get("structural_equations") or [])
                if isinstance(item, dict) and item.get("latex")
            ]
        if not paths:
            paths = [
                item for item in (result.get("paths") or []) if isinstance(item, dict) and item.get("from") and item.get("to")
            ]
        for summary in summaries:
            stored = summary.get("research_model") or {}
            if not model.get("name") and stored.get("name"):
                model["name"] = stored.get("name") or ""
                model["summary"] = stored.get("summary") or model.get("summary") or ""
            if not equations:
                equations = [
                    item
                    for item in (stored.get("structural_equations") or summary.get("structural_equations") or [])
                    if isinstance(item, dict) and item.get("latex")
                ]
            if not paths:
                paths = [
                    item
                    for item in (stored.get("paths") or [])
                    if isinstance(item, dict) and item.get("from") and item.get("to")
                ]
            if not latents:
                latents = [
                    item for item in (stored.get("latent_variables") or []) if isinstance(item, dict) and item.get("name")
                ]
        if (equations or paths or model.get("name")) and not latents:
            latents = [
                {
                    "name": item.get("name"),
                    "role": item.get("role") or "",
                    "indicators": item.get("symbol") or "",
                    "source_id": item.get("source_id") or "",
                }
                for item in (result.get("variables") or [])
                if isinstance(item, dict) and item.get("name")
            ]
        model["structural_equations"] = equations
        model["paths"] = paths
        model["latent_variables"] = latents if (equations or paths or model.get("name") or model.get("summary")) else []
        if not (model["structural_equations"] or model["paths"] or model.get("name") or model.get("summary")):
            model["name"] = ""
            model["summary"] = ""
        result["research_model"] = model
        return result

    def _interpret(self, topic, reading, sources, summaries):
        evidence = [
            {
                "source_id": item["source_id"],
                "paper": item["paper_title"],
                "page": item["page"],
                "kind": item["kind"],
                "language": item["language"],
                "content": item["content"],
                "payload": item.get("payload") or {},
            }
            for item in sources
        ]
        result = empty_result()
        try:
            parsed = generate_json(
                build_analysis_prompt(topic, reading, evidence, summaries)
            )
        except Exception as exc:
            logger.exception("Paper analysis LLM stage failed")
            raise RuntimeError("논문 분석 LLM 호출 실패") from exc
        if not isinstance(parsed, dict) or not parsed:
            raise ValueError("논문 분석 응답이 비어 있거나 JSON 객체가 아닙니다.")
        if isinstance(parsed, dict):
            for key, value in parsed.items():
                if key in result and key != "request_reading" and isinstance(value, type(result[key])):
                    result[key] = value
        general = result.get("generalization")
        if isinstance(general, str):
            result["generalization"] = {
                "principle": general,
                "applies_when": "",
                "does_not_apply_when": "",
                "for_customer": "",
            }
        elif not isinstance(general, dict):
            result["generalization"] = empty_result()["generalization"]
        result["mode"] = "openai"
        result["request_reading"] = reading
        return result

    def _extract_equations(self, topic, sources, result):
        equation_sources = [item for item in sources if item.get("kind") == "equation"]
        if not equation_sources:
            return result
        collected = [item for item in (result.get("equations") or []) if isinstance(item, dict)]
        seen = set()
        for item in collected:
            seen.add((str(item.get("latex") or "").strip(), str(item.get("source_id") or "")))
        for start in range(0, len(equation_sources), 5):
            batch = equation_sources[start : start + 5]
            evidence = [
                {
                    "source_id": item["source_id"],
                    "paper": item["paper_title"],
                    "page": item["page"],
                    "content": item.get("content") or "",
                    "payload": item.get("payload") or {},
                }
                for item in batch
            ]
            try:
                parsed = generate_json(build_equation_prompt(topic, evidence))
            except Exception:
                logger.exception("Equation analysis failed")
                result.setdefault("limitations", [])
                if isinstance(result["limitations"], list):
                    result["limitations"].append("수식 분석 호출 중 일부를 건너뛰었습니다.")
                continue
            if not isinstance(parsed, dict):
                continue
            for item in parsed.get("equations") or []:
                if not isinstance(item, dict) or not str(item.get("latex") or "").strip():
                    continue
                key = (str(item.get("latex") or "").strip(), str(item.get("source_id") or ""))
                if key in seen:
                    continue
                seen.add(key)
                item["status"] = "extracted"
                collected.append(item)
        result["equations"] = collected
        return result

    def _explain_formulas(self, topic, sources, result):
        by_id = {item["source_id"]: item for item in sources}
        grouped = {}
        lists = [
            result.get("equations") or [],
            result.get("objective_functions") or [],
            result.get("evaluation_functions") or [],
            result.get("structural_equations") or [],
            result.get("regression_equations") or [],
        ]
        model = result.get("research_model") if isinstance(result.get("research_model"), dict) else {}
        lists.append(model.get("structural_equations") or [])
        for rows in lists:
            for row in rows:
                if not isinstance(row, dict):
                    continue
                latex = str(row.get("latex") or row.get("structural_latex") or "").strip()
                if not latex:
                    continue
                grouped.setdefault(latex, []).append(row)
        catalog = []
        for index, (latex, rows) in enumerate(grouped.items()):
            row = rows[0]
            source = by_id.get(str(row.get("source_id") or ""))
            catalog.append(
                {
                    "id": str(index),
                    "name": row.get("name") or "",
                    "category": row.get("category") or "",
                    "latex": latex,
                    "direction": row.get("direction") or "",
                    "source_text": ((source or {}).get("content") or "")[:1500],
                }
            )
        if not catalog:
            return result
        latex_by_id = {item["id"]: item["latex"] for item in catalog}
        for start in range(0, len(catalog), 3):
            batch = catalog[start : start + 3]
            try:
                parsed = generate_json(build_equation_explanation_prompt(topic, batch))
            except Exception:
                logger.exception("Equation explanation failed")
                result.setdefault("limitations", [])
                if isinstance(result["limitations"], list):
                    result["limitations"].append("수식 응용 설명 중 일부를 건너뛰었습니다.")
                continue
            if not isinstance(parsed, dict):
                continue
            for item in parsed.get("items") or []:
                if not isinstance(item, dict):
                    continue
                latex = latex_by_id.get(str(item.get("id") or ""))
                if not latex:
                    continue
                for row in grouped.get(latex) or []:
                    for field in ("symbols", "calculation", "application", "conditions", "limits"):
                        text = _korean_prose(item.get(field))
                        if text:
                            row[field] = text
        return result

    def _cited_sources(self, result, sources):
        used = set()

        def collect(rows):
            for row in rows or []:
                if isinstance(row, dict) and row.get("source_id"):
                    used.add(str(row["source_id"]))

        for key in (
            "techniques",
            "theories",
            "variables",
            "structural_equations",
            "correlations",
            "objective_functions",
            "evaluation_functions",
            "regression_equations",
            "paths",
            "graphs",
            "equations",
            "statistical_tests",
            "suggestions",
            "evidence_notes",
        ):
            collect(result.get(key))
        model = result.get("research_model") or {}
        if isinstance(model, dict):
            for key in ("latent_variables", "paths", "structural_equations"):
                collect(model.get(key))
        chosen = [item for item in sources if item["source_id"] in used]
        return chosen or sources[:8]

    def _read_in_korean(self, reading, sources):
        evidence = [
            {
                "source_id": item["source_id"],
                "paper": item["paper_title"],
                "page": item["page"],
                "content": (item.get("content") or ""),
            }
            for item in sources[:12]
        ]
        if not evidence:
            return []
        try:
            parsed = generate_json(
                build_translation_prompt(reading, evidence)
            )
        except Exception:
            logger.exception("Evidence translation failed")
            return []
        readings = []
        for item in (parsed or {}).get("readings") or []:
            if not isinstance(item, dict):
                continue
            source_id = str(item.get("source_id") or "").strip()
            korean = str(item.get("korean") or "").strip()
            if source_id and korean and detect_language(korean) != "en":
                readings.append({"source_id": source_id, "korean": korean})
        return readings

    def _generalize(self, topic, reading, result, readings):
        if not readings:
            result["limitations"].append("한국어 근거 해석 결과가 없어 일반화를 생략했습니다.")
            return result
        extracted = {
            "variables": result.get("variables") or [],
            "structural_equations": result.get("structural_equations") or [],
            "research_model": result.get("research_model") or {},
            "correlations": result.get("correlations") or [],
            "evaluation_functions": result.get("evaluation_functions") or [],
            "objective_functions": result.get("objective_functions") or [],
            "regression_equations": result.get("regression_equations") or [],
            "statistical_tests": result.get("statistical_tests") or [],
            "equations": result.get("equations") or [],
            "suggestions": result.get("suggestions") or [],
        }

        def slim(value):
            if isinstance(value, list):
                return [slim(item) for item in value]
            if isinstance(value, dict):
                return {
                    key: slim(item)
                    for key, item in value.items()
                    if key not in {"evidence", "excerpt", "content"}
                }
            return value

        try:
            parsed = generate_json(
                build_generalization_prompt(topic, reading, slim(extracted), readings)
            )
        except Exception:
            logger.exception("Research generalization failed")
            result["limitations"].append("연구 일반화 호출 실패: 추출 결과만 반환합니다.")
            return result
        if not isinstance(parsed, dict):
            return result
        summary = str(parsed.get("summary") or "").strip()
        if summary and detect_language(summary) != "en":
            result["summary"] = summary
        general = parsed.get("generalization")
        if isinstance(general, dict):
            cleaned = {
                "principle": str(general.get("principle") or "").strip(),
                "applies_when": str(general.get("applies_when") or "").strip(),
                "does_not_apply_when": str(general.get("does_not_apply_when") or "").strip(),
                "for_customer": str(general.get("for_customer") or "").strip(),
            }
            if any(cleaned.values()) and detect_language(" ".join(cleaned.values())) != "en":
                result["generalization"] = cleaned
        gap = str(parsed.get("research_gap") or "").strip()
        if gap and detect_language(gap) != "en":
            result["research_gap"] = gap
        explanations = {}
        for item in parsed.get("explanations") or []:
            if isinstance(item, dict) and item.get("source_id") and item.get("meaning"):
                meaning = str(item["meaning"]).strip()
                if detect_language(meaning) != "en":
                    explanations[str(item["source_id"])] = meaning
        korean_by_id = {item["source_id"]: item["korean"] for item in readings}

        def apply_korean(row):
            if not isinstance(row, dict):
                return row
            source_id = str(row.get("source_id") or "")
            meaning = explanations.get(source_id) or ""
            fallback = korean_by_id.get(source_id) or ""
            for key in ("meaning", "explanation", "detail", "point", "description", "note"):
                if key not in row and key != "meaning":
                    continue
                current = str(row.get(key) or "").strip()
                replacement = meaning or (fallback if detect_language(current or "en") == "en" else "")
                if replacement and not current:
                    row[key] = replacement
            return row

        for key in (
            "techniques",
            "theories",
            "variables",
            "structural_equations",
            "correlations",
            "objective_functions",
            "evaluation_functions",
            "regression_equations",
            "graphs",
            "equations",
            "statistical_tests",
            "evidence_notes",
        ):
            result[key] = [apply_korean(row) for row in result.get(key) or []]
        model = result.get("research_model")
        if isinstance(model, dict):
            for key in ("latent_variables", "paths", "structural_equations"):
                model[key] = [apply_korean(row) for row in model.get(key) or []]
            if detect_language(str(model.get("summary") or "en")) == "en":
                model["summary"] = result["generalization"].get("principle") or model.get("summary") or ""
            result["research_model"] = model
        suggestions = []
        for item in parsed.get("suggestions") or []:
            if not isinstance(item, dict):
                continue
            topic_text = str(item.get("topic") or "").strip()
            detail = str(item.get("detail") or "").strip()
            if topic_text and detect_language(f"{topic_text} {detail}") != "en":
                suggestions.append(
                    {
                        "topic": topic_text,
                        "detail": detail,
                        "source_id": str(item.get("source_id") or ""),
                    }
                )
        if suggestions:
            result["suggestions"] = (result.get("suggestions") or []) + suggestions
        for note in result.get("evidence_notes") or []:
            source_id = str(note.get("source_id") or "")
            if explanations.get(source_id):
                note["point"] = explanations[source_id]
            elif not note.get("point") and korean_by_id.get(source_id):
                note["point"] = korean_by_id[source_id]
        return result

    def _attach_evidence(self, result, sources):
        by_id = {item["source_id"]: item for item in sources}

        def paper_text(source):
            return " ".join((source.get("content") or "").split())[:480]

        def find_source(row):
            source = by_id.get(str(row.get("source_id") or ""))
            if source:
                return source
            needles = [row.get("latex"), row.get("name"), row.get("coefficient"), row.get("from"), row.get("independent")]
            for item in sources:
                content = item.get("content") or ""
                for needle in needles:
                    token = str(needle or "").strip()
                    if len(token) > 3 and token[:80] in content:
                        row["source_id"] = item["source_id"]
                        return item
            return None

        def fill(row):
            if not isinstance(row, dict):
                return None
            source = by_id.get(str(row.get("source_id") or ""))
            if not source:
                return row
            excerpt = paper_text(source)
            row["paper_title"] = source["paper_title"]
            row["page"] = source["page"]
            row["kind"] = source["kind"]
            row["evidence"] = excerpt
            for key in (
                "meaning",
                "explanation",
                "detail",
                "note",
                "description",
                "finding",
                "summary",
                "point",
                "symbols",
                "calculation",
                "application",
                "conditions",
                "limits",
            ):
                if key not in row:
                    continue
                row[key] = _customer_text(row.get(key), excerpt)
            return row

        for key in (
            "techniques",
            "theories",
            "variables",
            "structural_equations",
            "correlations",
            "objective_functions",
            "evaluation_functions",
            "regression_equations",
            "paths",
            "graphs",
            "equations",
            "statistical_tests",
            "suggestions",
        ):
            result[key] = [item for item in (fill(row) for row in result.get(key) or []) if item]
        model = result.get("research_model")
        if isinstance(model, dict):
            for key in ("latent_variables", "paths", "structural_equations"):
                model[key] = [item for item in (fill(row) for row in model.get(key) or []) if item]
            result["research_model"] = model
        notes = [item for item in (fill(row) for row in result.get("evidence_notes") or []) if item]
        used = {item.get("source_id") for item in notes if item.get("source_id")}
        for key in (
            "techniques",
            "theories",
            "variables",
            "structural_equations",
            "correlations",
            "evaluation_functions",
            "objective_functions",
            "regression_equations",
            "statistical_tests",
            "graphs",
        ):
            for row in result.get(key) or []:
                if row.get("source_id") and row.get("source_id") not in used and row.get("evidence"):
                    notes.append(
                        {
                            "source_id": row["source_id"],
                            "paper_title": row.get("paper_title") or "",
                            "page": row.get("page"),
                            "point": row.get("meaning") or row.get("explanation") or row.get("name") or "",
                            "evidence": row["evidence"],
                        }
                    )
                    used.add(row["source_id"])
        if not notes:
            notes = [
                {
                    "source_id": item["source_id"],
                    "paper_title": item["paper_title"],
                    "page": item["page"],
                    "point": "",
                    "evidence": (item.get("content") or "")[:900],
                }
                for item in sources[:12]
            ]
        result["evidence_notes"] = notes
        result["summary"] = _customer_text(result.get("summary"), "")
        if not result["summary"]:
            points = [str(item.get("point") or "").strip() for item in notes if item.get("point")]
            result["summary"] = " ".join(points) if points else "논문 근거를 고객이 읽을 수 있는 설명으로 정리하지 못했습니다."
        model = result.get("research_model")
        if isinstance(model, dict):
            model["summary"] = _customer_text(model.get("summary"), "")
        return result

    def _practice(self, topic, reading, sources, languages):
        result = empty_result()
        result["summary"] = (
            f"등록된 논문 {len({item['paper_id'] for item in sources})}편에서 요청과 가까운 조각을 모았습니다. "
            "기법, 구조방정식, 상관계수, 목적함수의 해석은 OpenAI 키를 연결한 뒤 다시 분석합니다."
        )
        if "en" in languages:
            result["summary"] += " 영어 논문은 영어로 저장되어 있습니다. 요청을 영어로 바꿔 찾는 단계는 키가 있을 때 수행합니다."
        result["research_gap"] = "해석 모델이 없어 상관계수와 구조방정식은 비워 둡니다."
        result["limitations"] = ["OpenAI 키가 없으면 논문에 없는 숫자를 채우지 않습니다."]
        result["experiment_design"] = topic
        result["request_reading"] = reading
        return result

    def _source(self, chunk, distance, titles):
        return {
            "source_id": f"S{chunk.id}",
            "paper_id": chunk.paper_id,
            "paper_title": titles.get(chunk.paper_id, ""),
            "page": chunk.page,
            "kind": chunk.kind,
            "language": chunk.language or "ko",
            "content": chunk.content,
            "payload": chunk.payload or {},
            "distance": round(distance, 4),
        }
