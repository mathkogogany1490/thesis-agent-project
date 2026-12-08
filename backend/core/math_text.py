import re


DISPLAY = re.compile(r"\\\[([\s\S]+?)\\\]")
INLINE = re.compile(r"\\\(([\s\S]+?)\\\)")
ENVIRONMENT = re.compile(
    r"\\begin\{(equation\*?|align\*?|gather\*?|aligned|multline\*?)\}[\s\S]+?\\end\{\1\}"
)
PROTECTED = re.compile(r"\$\$[\s\S]+?\$\$|\$[^$\n]+?\$")
LATEX_RUN = re.compile(
    r"\\[A-Za-z]{2,}"
    r"(?:\{[^{}]*\}|\[[^\[\]]*\]|\s*\\[A-Za-z]{2,}|\s*[\^_]\{[^{}]*\}|\s*[\^_][A-Za-z0-9]|\s*[+\-=<>|,;:/*()0-9A-Za-z])*"
)


def promote_latex(text):
    """Wrap bare LaTeX commands so Markdown can render them as formulas."""
    if not text:
        return text or ""
    text = DISPLAY.sub(lambda match: f"\n$$\n{match.group(1).strip()}\n$$\n", text)
    text = INLINE.sub(lambda match: f"${match.group(1).strip()}$", text)
    text = ENVIRONMENT.sub(lambda match: f"\n$$\n{match.group(0)}\n$$\n", text)
    parts = PROTECTED.split(text)
    marks = PROTECTED.findall(text)
    merged = []
    for index, part in enumerate(parts):
        merged.append(LATEX_RUN.sub(_wrap, part))
        if index < len(marks):
            merged.append(marks[index])
    return "".join(merged)


def _wrap(match):
    raw = match.group(0)
    body = raw.strip()
    if not body or body.startswith("$"):
        return raw
    tail = raw[len(raw.rstrip()) :]
    return f"${body}${tail}"
