@echo off
REM ============================================================
REM Performance Test Runner (Windows) - project-agnostic
REM Usage: run-performance-test.bat [PROFILE]
REM Profiles: smoke | baseline | load | stress | spike
REM
REM SETUP: Set JMETER_HOME to your JMeter installation, e.g.:
REM   set JMETER_HOME=C:\tools\apache-jmeter-5.6.3
REM   OR set it as a system/user environment variable.
REM ============================================================

SET PROFILE=%1
IF "%PROFILE%"=="" SET PROFILE=baseline

REM ---- Locate JMeter ----
IF "%JMETER_HOME%"=="" (
  REM Try common install locations as fallback
  FOR %%D IN (
    "C:\apache-jmeter-5.6.3"
    "C:\tools\apache-jmeter-5.6.3"
    "C:\Program Files\apache-jmeter-5.6.3"
    "D:\apache-jmeter-5.6.3"
    "D:\tools\apache-jmeter-5.6.3"
  ) DO (
    IF EXIST "%%~D\bin\jmeter.bat" (
      IF "%JMETER_HOME%"=="" SET JMETER_HOME=%%~D
    )
  )
)
IF "%JMETER_HOME%"=="" (
  echo ERROR: JMeter not found. Please set the JMETER_HOME environment variable.
  echo   Example: set JMETER_HOME=C:\tools\apache-jmeter-5.6.3
  EXIT /B 1
)
SET JMETER=%JMETER_HOME%\bin\jmeter.bat
echo Using JMeter: %JMETER%

REM ---- Auto-detect JMX ----
SET SCRIPT_DIR=%~dp0
SET JMX=
FOR %%F IN ("%SCRIPT_DIR%..\jmeter\*.jmx") DO IF "%JMX%"=="" SET JMX=%%F
IF "%JMX%"=="" (
  echo ERROR: No .jmx file found in jmeter\
  EXIT /B 1
)
echo Using JMX: %JMX%

SET PROPS=%SCRIPT_DIR%..\config\performance.properties
SET RESULTS_DIR=%SCRIPT_DIR%..\results
SET TIMESTAMP=%DATE:~10,4%%DATE:~4,2%%DATE:~7,2%_%TIME:~0,2%%TIME:~3,2%%TIME:~6,2%
SET TIMESTAMP=%TIMESTAMP: =0%
SET RESULTS_FILE=%RESULTS_DIR%\results_%TIMESTAMP%.jtl
SET REPORT_DIR=%RESULTS_DIR%\html-report_%TIMESTAMP%

IF NOT EXIST %RESULTS_DIR% mkdir %RESULTS_DIR%

IF "%PROFILE%"=="smoke" (
  echo Running SMOKE profile...
  call "%JMETER%" -n -t %JMX% -q %PROPS% ^
    -JCONCURRENCY_MODE=PER_SCENARIO ^
    -JLOGIN_USERS=1 -JSIGNUP_USERS=1 -JFORGOT_PASSWORD_USERS=1 ^
    -JPOST_LOGIN_USERS=1 -JRAMP_UP_SECONDS=5 -JHOLD_DURATION_SECONDS=30 ^
    
    -l %RESULTS_FILE% -e -o %REPORT_DIR%
  GOTO END
)

IF "%PROFILE%"=="baseline" (
  echo Running BASELINE profile...
  call "%JMETER%" -n -t %JMX% -q %PROPS% ^
    -JCONCURRENCY_MODE=GLOBAL -JSTANDARD_CONCURRENT_USERS=5 ^
    -JRAMP_UP_SECONDS=60 -JHOLD_DURATION_SECONDS=300 ^
    
    -l %RESULTS_FILE% -e -o %REPORT_DIR%
  GOTO END
)

IF "%PROFILE%"=="load" (
  echo Running LOAD profile...
  call "%JMETER%" -n -t %JMX% -q %PROPS% ^
    -JCONCURRENCY_MODE=PER_SCENARIO ^
    -JLOGIN_USERS=20 -JSIGNUP_USERS=10 -JFORGOT_PASSWORD_USERS=10 ^
    -JPOST_LOGIN_USERS=20 -JRAMP_UP_SECONDS=120 -JHOLD_DURATION_SECONDS=600 ^
    
    -l %RESULTS_FILE% -e -o %REPORT_DIR%
  GOTO END
)

IF "%PROFILE%"=="stress" (
  echo Running STRESS profile...
  call "%JMETER%" -n -t %JMX% -q %PROPS% ^
    -JCONCURRENCY_MODE=PER_SCENARIO ^
    -JLOGIN_USERS=50 -JSIGNUP_USERS=25 -JFORGOT_PASSWORD_USERS=10 ^
    -JPOST_LOGIN_USERS=50 -JRAMP_UP_SECONDS=180 -JHOLD_DURATION_SECONDS=600 ^
    
    -l %RESULTS_FILE% -e -o %REPORT_DIR%
  GOTO END
)

IF "%PROFILE%"=="spike" (
  echo Running SPIKE profile...
  call "%JMETER%" -n -t %JMX% -q %PROPS% ^
    -JCONCURRENCY_MODE=GLOBAL -JSTANDARD_CONCURRENT_USERS=100 ^
    -JRAMP_UP_SECONDS=10 -JHOLD_DURATION_SECONDS=60 ^
    
    -l %RESULTS_FILE% -e -o %REPORT_DIR%
  GOTO END
)

echo Unknown profile: %PROFILE%
echo Valid profiles: smoke baseline load stress spike
EXIT /B 1

:END
echo.
echo Results: %RESULTS_FILE%
echo Report:  %REPORT_DIR%\index.html
