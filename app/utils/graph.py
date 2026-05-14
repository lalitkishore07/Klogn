from __future__ import annotations

import ast
import re

from app.utils.file_loader import CodeFile


def build_repository_graph(files: list[CodeFile]) -> dict:
    graph = {"files": {}, "imports": [], "symbols": [], "edges": []}
    for code_file in files:
        graph["files"][code_file.relative_path] = {"imports": [], "functions": [], "classes": [], "language": code_file.path.suffix.lstrip(".")}
        if code_file.path.suffix == ".py":
            _build_python_graph(graph, code_file)
        else:
            _build_regex_graph(graph, code_file)
    return graph


def _build_python_graph(graph: dict, code_file: CodeFile) -> None:
    try:
        tree = ast.parse(code_file.content)
    except SyntaxError:
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                _add_import(graph, code_file.relative_path, alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            _add_import(graph, code_file.relative_path, module)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _add_symbol(graph, code_file.relative_path, "function", node.name, getattr(node, "lineno", None))
        elif isinstance(node, ast.ClassDef):
            _add_symbol(graph, code_file.relative_path, "class", node.name, getattr(node, "lineno", None))


def _build_regex_graph(graph: dict, code_file: CodeFile) -> None:
    content = code_file.content
    suffix = code_file.path.suffix.lower()
    if suffix in {".js", ".ts"}:
        patterns = [
            (r"^\s*import\s+.*?from\s+['\"]([^'\"]+)['\"]", "import"),
            (r"^\s*export\s+function\s+([A-Za-z_]\w*)", "function"),
            (r"^\s*function\s+([A-Za-z_]\w*)", "function"),
            (r"^\s*class\s+([A-Za-z_]\w*)", "class"),
            (r"^\s*const\s+([A-Za-z_]\w*)\s*=\s*\(", "function"),
        ]
    elif suffix in {".java"}:
        patterns = [
            (r"^\s*import\s+([\w\.\*]+);", "import"),
            (r"\bclass\s+([A-Za-z_]\w*)", "class"),
            (r"\b(?:public|private|protected)?\s*(?:static\s+)?[\w\<\>\[\]]+\s+([A-Za-z_]\w*)\s*\(", "function"),
        ]
    elif suffix in {".cpp", ".cc", ".cxx", ".hpp", ".h"}:
        patterns = [
            (r"^\s*#include\s+[<\"]([^>\"]+)[>\"]", "import"),
            (r"\bclass\s+([A-Za-z_]\w*)", "class"),
            (r"\b([A-Za-z_]\w*)\s*\([^;]*\)\s*(?:const)?\s*\{", "function"),
        ]
    else:
        patterns = []

    for line_number, line in enumerate(content.splitlines(), start=1):
        for pattern, kind in patterns:
            match = re.search(pattern, line)
            if not match:
                continue
            name = match.group(1)
            if kind == "import":
                _add_import(graph, code_file.relative_path, name)
            else:
                _add_symbol(graph, code_file.relative_path, kind, name, line_number)


def _add_symbol(graph: dict, source: str, symbol_type: str, name: str, line: int | None) -> None:
    if symbol_type == "function":
        graph["files"][source]["functions"].append(name)
    elif symbol_type == "class":
        graph["files"][source]["classes"].append(name)
    graph["symbols"].append({"type": symbol_type, "name": name, "path": source, "line": line})
    graph["edges"].append({"source": source, "target": name, "type": symbol_type, "line": line})


def _add_import(graph: dict, source: str, target: str) -> None:
    graph["files"][source]["imports"].append(target)
    graph["imports"].append({"source": source, "target": target})
    graph["edges"].append({"source": source, "target": target, "type": "import"})
