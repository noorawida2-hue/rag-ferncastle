"""Local static audit. Print paths only on failure, never sensitive matches."""
import ast
import re
from pathlib import Path
import nbformat

ROOT = Path(__file__).resolve().parent
patterns = [
    r"(?i)postgres(?:ql)?://[^\s]+",
    r"\bsk-(?:proj-)?[a-zA-Z0-9_-]{20,}",
    r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}",
    r"(?i)\b(?:password|api_key|pgpassword|openai_api_key)\s*=\s*['\"][^'\"]+['\"]",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"\bsb_(?:secret|publishable)_[\w-]{15,}",
]


def audit():
    scanned = 0
    for path in ROOT.rglob("*"):
        if any(part in {".git", ".venv", "__pycache__"} for part in path.parts):
            continue
        if not path.is_file() or path.suffix not in {".py", ".md", ".ipynb", ".json", ".sql", ".txt", ".log", ".csv", ".html"}:
            continue
        data = path.read_text(encoding="utf-8-sig")
        if any(re.search(p, data) for p in patterns):
            raise ValueError(f"Review possible secret in {path.name}")
        if path.suffix == ".py":
            ast.parse(data)
        elif path.suffix == ".ipynb":
            doc = nbformat.reads(data, as_version=4)
            nbformat.validate(doc)
            for cell in doc.cells:
                if cell.cell_type == "code":
                    ast.parse(cell.source)
                    if cell.outputs:
                        raise ValueError("Review saved notebook output")
        scanned += 1
    print("Validated notebook schemas and syntax. Files scanned:", scanned)


if __name__ == "__main__":
    audit()
