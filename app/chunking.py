from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings
from app.utils.file_loader import CodeFile


@dataclass
class CodeChunk:
    id: str
    text: str
    metadata: dict


def chunk_repository(files: list[CodeFile]) -> list[CodeChunk]:
    chunks: list[CodeChunk] = []
    for code_file in files:
        chunks.extend(chunk_file(code_file))
    return chunks


def chunk_file(code_file: CodeFile) -> list[CodeChunk]:
    if code_file.path.suffix == ".py":
        chunks = _chunk_python_symbols(code_file)
        if chunks:
            return chunks
    return _sliding_window_chunks(code_file)


def _chunk_python_symbols(code_file: CodeFile) -> list[CodeChunk]:
    try:
        tree = ast.parse(code_file.content)
    except SyntaxError:
        return []

    lines = code_file.content.splitlines()
    chunks: list[CodeChunk] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        start = getattr(node, "lineno", 1)
        end = getattr(node, "end_lineno", start)
        text = "\n".join(lines[start - 1 : end])
        chunks.extend(_split_if_needed(code_file, text, start, end, getattr(node, "name", None)))

    module_symbols = {chunk.metadata["symbol"] for chunk in chunks if chunk.metadata.get("symbol")}
    module_level = _module_level_text(lines, tree)
    if module_level.strip():
        chunks.extend(_split_if_needed(code_file, module_level, 1, len(lines), "module"))

    if not chunks and not module_symbols:
        return _sliding_window_chunks(code_file)
    return chunks


def _module_level_text(lines: list[str], tree: ast.AST) -> str:
    occupied: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = getattr(node, "lineno", 1)
            end = getattr(node, "end_lineno", start)
            occupied.update(range(start, end + 1))
    kept = [line for index, line in enumerate(lines, start=1) if index not in occupied]
    return "\n".join(kept)


def _sliding_window_chunks(code_file: CodeFile) -> list[CodeChunk]:
    settings = get_settings()
    lines = code_file.content.splitlines()
    chunks: list[CodeChunk] = []
    step = max(settings.chunk_size - settings.chunk_overlap, 200)
    text = code_file.content
    for start_char in range(0, len(text), step):
        piece = text[start_char : start_char + settings.chunk_size]
        if not piece.strip():
            continue
        start_line = text[:start_char].count("\n") + 1
        end_line = start_line + piece.count("\n")
        chunks.append(_make_chunk(code_file, piece, start_line, end_line, None, len(chunks)))
    if not chunks and lines:
        chunks.append(_make_chunk(code_file, code_file.content, 1, len(lines), None, 0))
    return chunks


def _split_if_needed(
    code_file: CodeFile,
    text: str,
    start_line: int,
    end_line: int,
    symbol: str | None,
) -> list[CodeChunk]:
    settings = get_settings()
    if len(text) <= settings.chunk_size:
        return [_make_chunk(code_file, text, start_line, end_line, symbol, 0)]

    chunks: list[CodeChunk] = []
    step = max(settings.chunk_size - settings.chunk_overlap, 200)
    for index, start_char in enumerate(range(0, len(text), step)):
        piece = text[start_char : start_char + settings.chunk_size]
        if not piece.strip():
            continue
        offset_line = text[:start_char].count("\n")
        piece_start = start_line + offset_line
        piece_end = piece_start + piece.count("\n")
        chunks.append(_make_chunk(code_file, piece, piece_start, piece_end, symbol, index))
    return chunks


def _make_chunk(
    code_file: CodeFile,
    text: str,
    start_line: int,
    end_line: int,
    symbol: str | None,
    index: int,
) -> CodeChunk:
    chunk_id = f"{code_file.sha256}:{start_line}:{end_line}:{index}"
    return CodeChunk(
        id=chunk_id,
        text=text,
        metadata={
            "id": chunk_id,
            "path": code_file.relative_path,
            "file_name": Path(code_file.relative_path).name,
            "start_line": start_line,
            "end_line": end_line,
            "symbol": symbol,
            "sha256": code_file.sha256,
        },
    )

