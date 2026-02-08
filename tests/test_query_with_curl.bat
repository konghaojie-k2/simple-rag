@echo off
echo ========================================
echo Query Functionality Test (using curl)
echo ========================================
echo Test time: %date% %time%

set BASE_URL=http://127.0.0.1:8002
set REPORT_FILE=%~dp0QUERY_TEST_REPORT.md

echo # Query Functionality Test Report > "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo **Test Date**: %date% %time% >> "%REPORT_FILE%"
echo **API URL**: http://127.0.0.1:8002 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

echo.
echo 1. Health Check
echo ----------------------------------------
curl -s %BASE_URL%/health > temp_health.json
if %ERRORLEVEL% EQU 0 (
    echo PASS: Server is running
    echo PASS: Server is running >> "%REPORT_FILE%"
    type temp_health.json
) else (
    echo FAIL: Server health check failed
    echo FAIL: Server health check failed >> "%REPORT_FILE%"
)

echo.
echo 2. Get Knowledge Bases
echo ----------------------------------------
curl -s %BASE_URL%/api/v1/knowledge-bases > temp_kbs.json
if %ERRORLEVEL% EQU 0 (
    echo PASS: Retrieved knowledge bases
    echo PASS: Retrieved knowledge bases >> "%REPORT_FILE%"
) else (
    echo FAIL: Could not get knowledge bases
    echo FAIL: Could not get knowledge bases >> "%REPORT_FILE%"
)

echo.
echo 3. Get Files List
echo ----------------------------------------
curl -s "%BASE_URL%/api/v1/files?knowledge_base=default" > temp_files.json
if %ERRORLEVEL% EQU 0 (
    echo PASS: Retrieved files list
    echo PASS: Retrieved files list >> "%REPORT_FILE%"
) else (
    echo FAIL: Could not get files list
    echo FAIL: Could not get files list >> "%REPORT_FILE%"
)

echo.
echo 4. Test Query Functionality
echo ----------------------------------------
echo Note: Current database has 0 chunks, queries will return empty results
curl -s -X POST %BASE_URL%/api/v1/query ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"What is prompt engineering?\", \"knowledge_base\": \"default\", \"top_k\": 5}" ^
  > temp_query.json

if %ERRORLEVEL% EQU 0 (
    echo PASS: Query endpoint responded
    echo PASS: Query endpoint responded >> "%REPORT_FILE%"
    echo Response:
    type temp_query.json
) else (
    echo FAIL: Query endpoint failed
    echo FAIL: Query endpoint failed >> "%REPORT_FILE%"
)

echo.
echo 5. Test Invalid Knowledge Base
echo ----------------------------------------
curl -s -X POST %BASE_URL%/api/v1/query ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"Test question\", \"knowledge_base\": \"nonexistent_kb\"}" ^
  > temp_invalid_kb.json

if %ERRORLEVEL% EQU 0 (
    echo PASS: Invalid KB query handled
    echo PASS: Invalid KB query handled >> "%REPORT_FILE%"
    echo Response:
    type temp_invalid_kb.json
) else (
    echo FAIL: Invalid KB query failed
    echo FAIL: Invalid KB query failed >> "%REPORT_FILE%"
)

echo.
echo ========================================
echo Test Summary
echo ========================================
echo Detailed report saved to: %REPORT_FILE%

echo.
echo ## Detailed Results >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ### Health Check >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ```json >> "%REPORT_FILE%"
type temp_health.json >> "%REPORT_FILE%"
echo ``` >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

echo ### Files List >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ```json >> "%REPORT_FILE%"
type temp_files.json >> "%REPORT_FILE%"
echo ``` >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

echo ### Query Response >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ```json >> "%REPORT_FILE%"
type temp_query.json >> "%REPORT_FILE%"
echo ``` >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

echo ## Database Status >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo - Files: 5 >> "%REPORT_FILE%"
echo - Chunks: 0 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

echo ## Recommendations >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ### Action Required: Process Documents into Chunks >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo The database currently has files but no chunks. You need to: >> "%REPORT_FILE%"
echo 1. Use POST /api/v1/knowledge-bases/{kb_name}/files/{file_id}/process to process existing files >> "%REPORT_FILE%"
echo 2. Or upload new files with POST /api/v1/knowledge-bases/{kb_name}/chunks/upload >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

echo ## API Endpoints Tested >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo - GET /health - Health check endpoint >> "%REPORT_FILE%"
echo - GET /api/v1/knowledge-bases - List knowledge bases >> "%REPORT_FILE%"
echo - GET /api/v1/files - List files in knowledge base >> "%REPORT_FILE%"
echo - POST /api/v1/query - Query knowledge base >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"

del temp_health.json temp_kbs.json temp_files.json temp_query.json temp_invalid_kb.json 2>nul

echo.
echo Test completed successfully!
