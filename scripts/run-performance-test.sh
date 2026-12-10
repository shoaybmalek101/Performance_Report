#!/usr/bin/env bash
# ============================================================
# Performance Test Runner (Linux/macOS) - project-agnostic
# Usage: ./run-performance-test.sh [PROFILE]
# Profiles: smoke | baseline | load | stress | spike
#
# SETUP: Set JMETER_HOME to your JMeter installation, e.g.:
#   export JMETER_HOME=/opt/apache-jmeter-5.6.3
#   OR add it to your ~/.bashrc / ~/.zshrc
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PROFILE="${1:-baseline}"

# ---- Locate JMeter ----
if [ -z "${JMETER_HOME:-}" ]; then
  for candidate in \
    "/opt/apache-jmeter-5.6.3" \
    "/usr/local/apache-jmeter-5.6.3" \
    "$HOME/apache-jmeter-5.6.3" \
    "$HOME/tools/apache-jmeter-5.6.3"; do
    if [ -f "${candidate}/bin/jmeter" ]; then
      JMETER_HOME="${candidate}"
      break
    fi
  done
fi
if [ -z "${JMETER_HOME:-}" ]; then
  echo "ERROR: JMeter not found. Please set the JMETER_HOME environment variable."
  echo "  Example: export JMETER_HOME=/opt/apache-jmeter-5.6.3"
  exit 1
fi
JMETER="${JMETER_HOME}/bin/jmeter"
echo "Using JMeter: ${JMETER}"

# ---- Auto-detect JMX ----
JMX=$(find "${PROJECT_ROOT}/jmeter" -maxdepth 1 -name "*.jmx" | sort | head -1)
if [ -z "${JMX}" ]; then
  echo "ERROR: No .jmx file found in jmeter/"
  exit 1
fi
echo "Using JMX: ${JMX}"

PROPS="${PROJECT_ROOT}/config/performance.properties"
RESULTS_DIR="${PROJECT_ROOT}/results"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
RESULTS_FILE="${RESULTS_DIR}/results_${TIMESTAMP}.jtl"
REPORT_DIR="${RESULTS_DIR}/html-report_${TIMESTAMP}"

mkdir -p "${RESULTS_DIR}"

run_jmeter() {
  "${JMETER}" -n -t "${JMX}" -q "${PROPS}" "$@" \
    -l "${RESULTS_FILE}" -e -o "${REPORT_DIR}"
}

case "${PROFILE}" in
  smoke)
    echo "Running SMOKE profile..."
    run_jmeter \
      -JCONCURRENCY_MODE=PER_SCENARIO \
      -JLOGIN_USERS=1 -JSIGNUP_USERS=1 -JFORGOT_PASSWORD_USERS=1 \
      -JPOST_LOGIN_USERS=1 -JRAMP_UP_SECONDS=5 -JHOLD_DURATION_SECONDS=30
    ;;
  baseline)
    echo "Running BASELINE profile..."
    run_jmeter \
      -JCONCURRENCY_MODE=GLOBAL -JSTANDARD_CONCURRENT_USERS=5 \
      -JRAMP_UP_SECONDS=60 -JHOLD_DURATION_SECONDS=300
    ;;
  load)
    echo "Running LOAD profile..."
    run_jmeter \
      -JCONCURRENCY_MODE=PER_SCENARIO \
      -JLOGIN_USERS=20 -JSIGNUP_USERS=10 -JFORGOT_PASSWORD_USERS=10 \
      -JPOST_LOGIN_USERS=20 -JRAMP_UP_SECONDS=120 -JHOLD_DURATION_SECONDS=600
    ;;
  stress)
    echo "Running STRESS profile..."
    run_jmeter \
      -JCONCURRENCY_MODE=PER_SCENARIO \
      -JLOGIN_USERS=50 -JSIGNUP_USERS=25 -JFORGOT_PASSWORD_USERS=10 \
      -JPOST_LOGIN_USERS=50 -JRAMP_UP_SECONDS=180 -JHOLD_DURATION_SECONDS=600
    ;;
  spike)
    echo "Running SPIKE profile..."
    run_jmeter \
      -JCONCURRENCY_MODE=GLOBAL -JSTANDARD_CONCURRENT_USERS=100 \
      -JRAMP_UP_SECONDS=10 -JHOLD_DURATION_SECONDS=60
    ;;
  *)
    echo "Unknown profile: ${PROFILE}"
    echo "Valid profiles: smoke baseline load stress spike"
    exit 1
    ;;
esac

echo ""
echo "Results : ${RESULTS_FILE}"
echo "Report  : ${REPORT_DIR}/index.html"
