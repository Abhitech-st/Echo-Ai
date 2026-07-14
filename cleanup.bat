@echo off
echo Cleaning up Echo repo...

REM Delete duplicate folders
rmdir /s /q echo\agents
rmdir /s /q .pytest_cache

REM Delete __pycache__ folders
for /d /r %%d in (__pycache__) do @if exist "%%d" rmdir /s /q "%%d"

REM Rename mis-named files
if exist "MIT License.md" ren "MIT License.md" LICENSE
if exist "pyproject.sty" ren "pyproject.sty" pyproject.toml
if exist "Requirements.txt" ren "Requirements.txt" requirements.txt
if exist "Readme.md" ren "Readme.md" README.md
if exist "Tests\test_memory.txt" ren "Tests\test_memory.txt" test_memory.py
if exist "Examples\custom_tools.py" ren "Examples\custom_tools.py" custom_tool.py

REM Rename folders to lowercase (case-trick for Windows)
if exist "Data" (
    ren Data data_tmp
    ren data_tmp data
)
if exist "Tests" (
    ren Tests tests_tmp
    ren tests_tmp tests
)
if exist "Examples" (
    ren Examples examples_tmp
    ren examples_tmp examples
)
if exist "echo\servers" (
    ren echo\servers server_tmp
    ren echo\server_tmp server
)
if exist "echo\server\Static" (
    ren echo\server\Static static_tmp
    ren echo\server\static_tmp static
)

echo Done! Now verify with: tree /F
pause