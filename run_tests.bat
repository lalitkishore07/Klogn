@echo off
cd /d d:\AI\CodeBaseAssistant

echo ========================================
echo 1. Running health check script
echo ========================================
python test_project_health.py
echo.

echo ========================================
echo 2. Running pytest tests
echo ========================================
python -m pytest tests/test_chunking.py -v
echo.

echo ========================================
echo 3. Listing all Python files in app/
echo ========================================
echo --- Single level files (app\*.py) ---
dir app\*.py
echo.
echo --- Recursive files (app\**\*.py) ---
dir app\*.py /s
echo.

echo ========================================
echo 4. Checking for syntax errors
echo ========================================
echo --- Checking app/main.py ---
python -m py_compile app/main.py
if errorlevel 1 (echo SYNTAX ERROR in main.py) else (echo OK: main.py)
echo.

echo --- Checking app/rag.py ---
python -m py_compile app/rag.py
if errorlevel 1 (echo SYNTAX ERROR in rag.py) else (echo OK: rag.py)
echo.

echo --- Checking app/vector_db.py ---
python -m py_compile app/vector_db.py
if errorlevel 1 (echo SYNTAX ERROR in vector_db.py) else (echo OK: vector_db.py)
echo.

echo ========================================
echo 5. Checking requirements
echo ========================================
echo --- Running pip check ---
pip check
echo.
echo --- Looking for fastapi ---
pip list | findstr fastapi
echo.

echo ========================================
echo Tests Complete
echo ========================================
