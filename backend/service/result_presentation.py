"""Drop empty analysis rows and number the papers used as evidence."""

TEXT_KEYS = (
    "meaning",
    "explanation",
    "detail",
    "point",
    "description",
    "note",
    "finding",
    "summary",
    "symbols",
    "calculation",
    "application",
    "conditions",
    "limits",
)

ROW_KEYS = {
    "techniques": ("name", "meaning"),
    "theories": ("name", "meaning"),
    "variables": ("name", "meaning", "symbol"),
    "relationships": ("from", "to", "meaning"),
    "structural_equations": ("latex", "meaning"),
    "correlations": ("independent", "dependent", "coefficient", "note"),
    "objective_functions": ("latex", "meaning", "direction"),
    "evaluation_functions": ("name", "latex", "meaning"),
    "regression_equations": ("latex", "structural_latex", "meaning"),
    "paths": ("from", "to", "coefficient"),
    "graphs": ("description", "axes"),
    "equations": ("latex", "name", "meaning"),
    "figures": ("description",),
    "tables": ("description",),
    "hypotheses": ("name", "meaning"),
    "statistical_tests": ("method", "comparison", "finding", "explanation"),
    "suggestions": ("topic", "detail"),
    "evidence_notes": ("point",),
}


def _filled(row, keys):
    return any(str(row.get(key) or "").strip() for key in keys)


def _mark(text, number):
    text = str(text or "").strip()
    if not text or not number:
        return text
    token = f"[{number}]"
    if token in text:
        return text
    return f"{text} {token}"


def present_result(result, sources):
    by_id = {item["source_id"]: item for item in sources}
    order = []
    index = {}
    pages = {}

    def number_for(source_id):
        source = by_id.get(str(source_id or ""))
        if not source:
            return None
        paper_id = source.get("paper_id")
        if paper_id not in index:
            index[paper_id] = len(order) + 1
            order.append(source)
            pages[paper_id] = []
        page = source.get("page")
        if page and page not in pages[paper_id]:
            pages[paper_id].append(page)
        return index[paper_id]

    def clean_row(row, keys):
        if not isinstance(row, dict) or not _filled(row, keys):
            return None
        number = number_for(row.get("source_id"))
        for key in TEXT_KEYS:
            if key in row:
                row[key] = _mark(row.get(key), number)
        return row

    for key, keys in ROW_KEYS.items():
        result[key] = [item for item in (clean_row(row, keys) for row in result.get(key) or []) if item]

    model = result.get("research_model")
    if isinstance(model, dict):
        for key in ("latent_variables", "paths", "structural_equations"):
            keys = ROW_KEYS.get(key, ("name", "latex", "meaning", "from", "to"))
            model[key] = [item for item in (clean_row(row, keys) for row in model.get(key) or []) if item]
        first_equation = (model.get("structural_equations") or [None])[0] or {}
        model["summary"] = _mark(model.get("summary"), number_for(first_equation.get("source_id")))
        if not any(model.get(key) for key in ("name", "summary", "latent_variables", "paths", "structural_equations")):
            result["research_model"] = {
                "name": "",
                "summary": "",
                "latent_variables": [],
                "paths": [],
                "structural_equations": [],
            }
        else:
            result["research_model"] = model

    result["references"] = [
        {
            "number": index[item["paper_id"]],
            "paper_title": item.get("paper_title") or "논문",
            "pages": pages.get(item["paper_id"]) or [],
        }
        for item in order
    ]
    marks = " ".join(f"[{item['number']}]" for item in result["references"])
    for key in ("summary", "research_gap"):
        text = str(result.get(key) or "").strip()
        if text and marks and "[" not in text:
            result[key] = f"{text} {marks}"
    general = result.get("generalization")
    if isinstance(general, dict):
        for key in ("principle", "applies_when", "does_not_apply_when", "for_customer"):
            text = str(general.get(key) or "").strip()
            if text and marks and "[" not in text:
                general[key] = f"{text} {marks}"
        result["generalization"] = general
    return result
