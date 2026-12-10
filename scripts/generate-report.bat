@echo off
REM ============================================================
REM OSHO Performance Test - HTML Report Generator
REM
REM Usage:
REM   Single report (auto-detect latest JTL):
REM     generate-report.bat
REM
REM   Single report (specific JTL):
REM     generate-report.bat --jtl results\results_20260907.jtl --users 5
REM
REM   Combined comparison report:
REM     generate-report.bat --compare results\r1.jtl:1 results\r2.jtl:5 results\r3.jtl:10
REM
REM   With custom metadata:
REM     generate-report.bat --jtl results\r1.jtl --users 10 --run-by "Bina" --env "Staging"
REM ============================================================

SET SCRIPT_DIR=%~dp0
SET PYTHON=python

%PYTHON% "%SCRIPT_DIR%generate_report.py" %*

IF %ERRORLEVEL% NEQ 0 (
  echo.
  echo ERROR: Report generation failed.
  EXIT /B 1
)
