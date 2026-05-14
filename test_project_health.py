#!/usr/bin/env python3
"""
Comprehensive project health check script.
Verifies all components are working correctly.
"""

import sys
import importlib
from pathlib import Path

def test_python_version():
    """Check Python version is 3.8+"""
    print("\n" + "="*60)
    print("1. PYTHON VERSION CHECK")
    print("="*60)
    version_info = sys.version_info
    version_str = f"{version_info.major}.{version_info.minor}.{version_info.micro}"
    print(f"Python version: {version_str}")
    
    if version_info.major >= 3 and version_info.minor >= 8:
        print("✅ PASS - Python 3.8+ required")
        return True
    else:
        print("❌ FAIL - Python 3.8+ required")
        return False


def test_imports():
    """Test importing all core modules"""
    print("\n" + "="*60)
    print("2. IMPORT TESTS")
    print("="*60)
    
    modules_to_test = [
        "app.config",
        "app.models",
        "app.chunking",
        "app.vector_db",
        "app.llm",
        "app.rag",
        "app.ingest",
        "app.agents.base",
        "app.agents.retrieval_agent",
        "app.agents.explanation_agent",
        "app.agents.debug_agent",
        "app.agents.review_agent",
        "app.agents.orchestrator",
        "app.monitoring.metrics",
        "app.evaluation.store",
        "app.evaluation.deepeval_adapter",
        "app.utils.file_loader",
        "app.utils.graph",
        "app.utils.bug_detector",
    ]
    
    failed = []
    for module_name in modules_to_test:
        try:
            importlib.import_module(module_name)
            print(f"✅ {module_name}")
        except Exception as e:
            print(f"❌ {module_name}: {str(e)[:50]}")
            failed.append((module_name, str(e)))
    
    if failed:
        print(f"\n❌ {len(failed)} imports failed")
        return False
    else:
        print(f"\n✅ All {len(modules_to_test)} imports successful")
        return True


def test_fastapi_app():
    """Test FastAPI app instantiation"""
    print("\n" + "="*60)
    print("3. FASTAPI APP INSTANTIATION")
    print("="*60)
    
    try:
        from app.main import app, settings, agents, evaluation_store
        print("✅ Imported: app (FastAPI instance)")
        print(f"✅ App name: {settings.app_name}")
        print(f"✅ Embedding model: {settings.embedding_model}")
        print(f"✅ Ollama base URL: {settings.ollama_base_url}")
        print(f"✅ Ollama model: {settings.ollama_model}")
        print(f"✅ AgentOrchestrator initialized: {agents is not None}")
        print(f"✅ EvaluationStore initialized: {evaluation_store is not None}")
        return True
    except Exception as e:
        print(f"❌ FAIL - {str(e)}")
        return False


def test_dependencies():
    """Check if all required packages are installed"""
    print("\n" + "="*60)
    print("4. DEPENDENCY CHECK")
    print("="*60)
    
    required_packages = [
        "fastapi",
        "uvicorn",
        "pydantic_settings",
        "requests",
        "numpy",
        "faiss",
        "sentence_transformers",
        "langchain",
        "langchain_community",
        "tree_sitter",
        "deepeval",
        "pytest",
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing.append(package)
    
    if missing:
        print(f"\n❌ {len(missing)} packages missing: {', '.join(missing)}")
        return False
    else:
        print(f"\n✅ All {len(required_packages)} required packages installed")
        return True


def test_vector_store_init():
    """Test VectorStore initialization"""
    print("\n" + "="*60)
    print("5. VECTOR STORE INITIALIZATION")
    print("="*60)
    
    try:
        from app.vector_db import VectorStore
        vs = VectorStore("test-repo")
        print(f"✅ VectorStore instantiated")
        print(f"✅ Repo ID: {vs.repo_id}")
        print(f"✅ Index path: {vs.index_path}")
        print(f"✅ Metadata path: {vs.meta_path}")
        print(f"✅ Manifest path: {vs.manifest_path}")
        return True
    except Exception as e:
        print(f"❌ FAIL - {str(e)}")
        return False


def test_ollama_config():
    """Test Ollama configuration"""
    print("\n" + "="*60)
    print("6. OLLAMA CONFIGURATION CHECK")
    print("="*60)
    
    try:
        from app.config import get_settings
        from app.llm import OllamaClient
        
        settings = get_settings()
        print(f"✅ Ollama Base URL: {settings.ollama_base_url}")
        print(f"✅ Primary Model: {settings.ollama_model}")
        print(f"✅ Fallback Models: {settings.ollama_fallback_models}")
        print(f"✅ Request Timeout: {settings.request_timeout_seconds}s")
        
        client = OllamaClient()
        print(f"✅ OllamaClient instantiated")
        print("\n⚠️  NOTE: Ollama service must be running for Q&A functionality")
        print("   Start with: ollama serve")
        print("   Pull models: ollama pull deepseek-coder")
        return True
    except Exception as e:
        print(f"❌ FAIL - {str(e)}")
        return False


def test_chunking_engine():
    """Test chunking functionality"""
    print("\n" + "="*60)
    print("7. CHUNKING ENGINE TEST")
    print("="*60)
    
    try:
        from app.chunking import chunk_file
        from app.utils.file_loader import CodeFile
        from pathlib import Path
        
        # Create test code
        test_code = """
def example_function(x):
    '''A simple example function.'''
    return x * 2

class ExampleClass:
    def method(self):
        pass
"""
        code_file = CodeFile(Path("test.py"), "test.py", test_code, "hash123")
        chunks = chunk_file(code_file)
        
        print(f"✅ Chunked {len(chunks)} chunks from test code")
        if chunks:
            print(f"✅ First chunk size: {len(chunks[0].text)} chars")
            print(f"✅ Chunk metadata: {list(chunks[0].metadata.keys())}")
        return True
    except Exception as e:
        print(f"❌ FAIL - {str(e)}")
        return False


def test_config_settings():
    """Test configuration loading"""
    print("\n" + "="*60)
    print("8. CONFIGURATION SETTINGS TEST")
    print("="*60)
    
    try:
        from app.config import get_settings
        settings = get_settings()
        
        print(f"✅ App Name: {settings.app_name}")
        print(f"✅ Repo Storage: {settings.repo_storage_dir}")
        print(f"✅ Vector Store: {settings.vector_store_dir}")
        print(f"✅ Chunk Size: {settings.chunk_size}")
        print(f"✅ Chunk Overlap: {settings.chunk_overlap}")
        print(f"✅ Retrieval Top-K: {settings.retrieval_top_k}")
        print(f"✅ Allowed Extensions: {settings.allowed_extensions}")
        return True
    except Exception as e:
        print(f"❌ FAIL - {str(e)}")
        return False


def test_models_validation():
    """Test Pydantic model validation"""
    print("\n" + "="*60)
    print("9. PYDANTIC MODELS VALIDATION")
    print("="*60)
    
    try:
        from app.models import IngestRequest, AskRequest, Citation, AskResponse
        
        # Test IngestRequest
        ingest_req = IngestRequest(repo_path="/path/to/repo", repo_id="test")
        print(f"✅ IngestRequest: {ingest_req.repo_id}")
        
        # Test AskRequest
        ask_req = AskRequest(question="What is this?", repo_id="test")
        print(f"✅ AskRequest: '{ask_req.question}'")
        
        # Test Citation
        citation = Citation(
            path="app/main.py",
            file_name="main.py",
            start_line=1,
            end_line=10,
            symbol="function_name",
            score=0.95,
            preview="def function():\n    pass"
        )
        print(f"✅ Citation: {citation.file_name} (score: {citation.score})")
        
        # Test AskResponse
        response = AskResponse(
            answer="This is an answer",
            citations=[citation],
            metrics={"model": "test"}
        )
        print(f"✅ AskResponse with {len(response.citations)} citation(s)")
        return True
    except Exception as e:
        print(f"❌ FAIL - {str(e)}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("KLOGN PROJECT HEALTH CHECK")
    print("="*60)
    
    tests = [
        ("Python Version", test_python_version),
        ("Dependencies", test_dependencies),
        ("Module Imports", test_imports),
        ("FastAPI App", test_fastapi_app),
        ("Vector Store", test_vector_store_init),
        ("Ollama Config", test_ollama_config),
        ("Chunking Engine", test_chunking_engine),
        ("Config Settings", test_config_settings),
        ("Pydantic Models", test_models_validation),
    ]
    
    results = {}
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"\n⚠️ Test '{name}' crashed: {str(e)}")
            results[name] = False
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:8} - {name}")
    
    print(f"\n{passed}/{total} checks passed")
    
    if passed == total:
        print("\n🟢 PROJECT HEALTH: EXCELLENT")
        print("\nNext steps:")
        print("  1. Start Ollama service: ollama serve")
        print("  2. Pull models: ollama pull deepseek-coder")
        print("  3. Start API: uvicorn app.main:app --reload")
        print("  4. Open web UI: http://localhost:8000/ui")
    elif passed >= total * 0.8:
        print("\n🟡 PROJECT HEALTH: GOOD (Minor issues)")
    else:
        print("\n🔴 PROJECT HEALTH: ISSUES FOUND (Review above)")
    
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
