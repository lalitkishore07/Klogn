from __future__ import annotations

import ast

from app.utils.file_loader import CodeFile


SUSPICIOUS_TEXT_PATTERNS = {
    "bare-except": "Avoid broad exception handling without visibility.",
    "eval": "Dynamic eval usage can create security and correctness risks.",
    "exec": "Dynamic exec usage can create security and correctness risks.",
    "hardcoded-secret": "Potential hardcoded secret or credential.",
}


def detect_risks(files: list[CodeFile]) -> list[dict]:
    findings: list[dict] = []
    for code_file in files:
        findings.extend(_text_patterns(code_file))
        if code_file.path.suffix == ".py":
            findings.extend(_python_ast_patterns(code_file))
    return findings


def _text_patterns(code_file: CodeFile) -> list[dict]:
    findings: list[dict] = []
    for line_number, line in enumerate(code_file.content.splitlines(), start=1):
        lowered = line.lower()
        if "api_key" in lowered or "secret" in lowered or "password =" in lowered:
            findings.append(_finding(code_file.relative_path, line_number, "hardcoded-secret", line.strip()))
        if "eval(" in line:
            findings.append(_finding(code_file.relative_path, line_number, "eval", line.strip()))
        if "exec(" in line:
            findings.append(_finding(code_file.relative_path, line_number, "exec", line.strip()))
    return findings


def _python_ast_patterns(code_file: CodeFile) -> list[dict]:
    findings: list[dict] = []
    try:
        tree = ast.parse(code_file.content)
    except SyntaxError as exc:
        return [{"path": code_file.relative_path, "line": exc.lineno, "type": "syntax-error", "message": str(exc)}]

    defined = set()
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defined.add(node.name)
            if len(getattr(node, "body", [])) > 80:
                findings.append(_finding(code_file.relative_path, node.lineno, "large-function", node.name))
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                called.add(node.func.id)
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(_finding(code_file.relative_path, node.lineno, "bare-except", "except:"))

    public_dead = sorted(name for name in defined - called if not name.startswith("_"))
    for name in public_dead[:25]:
        findings.append({"path": code_file.relative_path, "line": None, "type": "possibly-dead-code", "message": f"Function {name} is defined but not called in this file."})
    return findings


def _finding(path: str, line: int | None, kind: str, snippet: str) -> dict:
    return {
        "path": path,
        "line": line,
        "type": kind,
        "message": SUSPICIOUS_TEXT_PATTERNS.get(kind, f"Suspicious pattern: {kind}"),
        "snippet": snippet,
    }

