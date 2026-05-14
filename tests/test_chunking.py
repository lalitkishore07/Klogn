from pathlib import Path

from app.chunking import chunk_file
from app.utils.file_loader import CodeFile


def test_python_function_chunking():
    content = "def hello():\n    return 'world'\n\nclass Thing:\n    pass\n"
    code_file = CodeFile(Path("demo.py"), "demo.py", content, "abc")
    chunks = chunk_file(code_file)
    symbols = {chunk.metadata["symbol"] for chunk in chunks}
    assert "hello" in symbols
    assert "Thing" in symbols

