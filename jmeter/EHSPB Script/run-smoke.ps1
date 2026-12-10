# run-smoke.ps1 - Scenario 1: smoke test (1 virtual user, 1 minute)
#
# Default behaviour: the previous smoke results and report are deleted first,
# so report_smoke\index.html always contains ONLY the latest run.
#
# Usage:
#   $env:EHS_PASSWORD = "your_password"
#   powershell -ExecutionPolicy Bypass -File .\run-smoke.ps1
#
# Keep every run instead (timestamped folders):
#   powershell -ExecutionPolicy Bypass -File .\run-smoke.ps1 -KeepHistory
#
# Open the plan in the JMeter GUI instead of running headless:
#   powershell -ExecutionPolicy Bypass -File .\run-smoke.ps1 -Gui

param(
    [switch]$KeepHistory,
    [switch]$Gui
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$jmeter = Join-Path $env:TEMP "jmeter563\apache-jmeter-5.6.3\bin\jmeter.bat"
if (-not (Test-Path $jmeter)) {
    throw "JMeter not found at $jmeter. Install JMeter 5.6.3+ or edit `$jmeter in this script."
}

if (-not $env:EHS_PASSWORD) {
    throw "EHS_PASSWORD is not set. Run this first: `$env:EHS_PASSWORD = 'your_password'"
}

if ($Gui) {
    Write-Host "Launching JMeter GUI (smoke scenario: 1 user, 1 minute)"
    Write-Host "In the GUI click the green Start button (or Run > Start)."
    Write-Host ""
    & $jmeter `
        -t (Join-Path $root "EHSPlanBuilder_Performance_Test.jmx") `
        -p (Join-Path $root "user.properties") `
        -Jscenario=smoke
    return
}

if ($KeepHistory) {
    $stamp  = Get-Date -Format "yyyyMMdd_HHmmss"
    $jtl    = Join-Path $root "results_smoke_$stamp.jtl"
    $report = Join-Path $root "report_smoke_$stamp"
} else {
    $jtl    = Join-Path $root "results_smoke.jtl"
    $report = Join-Path $root "report_smoke"

    # Start clean: the HTML report must contain only this run's data.
    if (Test-Path $jtl) {
        Write-Host "Removing previous results: $jtl"
        Remove-Item -Force $jtl
    }
    if (Test-Path $report) {
        Write-Host "Removing previous report : $report"
        Remove-Item -Recurse -Force $report
    }
}

Write-Host "JMeter  : $jmeter"
Write-Host "Scenario: smoke (1 user, 1 minute)"
Write-Host "Results : $jtl"
Write-Host "Report  : $report"
Write-Host ""

& $jmeter `
    -n `
    -t (Join-Path $root "EHSPlanBuilder_Performance_Test.jmx") `
    -p (Join-Path $root "user.properties") `
    -Jscenario=smoke `
    -l $jtl `
    -e -o $report

if ($LASTEXITCODE -ne 0) {
    throw "JMeter exited with code $LASTEXITCODE"
}

$index = Join-Path $report "index.html"
if (Test-Path $index) {
    Write-Host ""
    Write-Host "Opening report: $index"
    Start-Process $index
}
