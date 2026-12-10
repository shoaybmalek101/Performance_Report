#!/usr/bin/env python3
"""
OSHO Performance Test - Custom HTML Report Generator
Generates standalone HTML report (all inline, email-safe) from JTL files.

Usage:
  From JMeter Aggregate Report CSV (exact JMeter values):
    python generate_report.py --jtl results/r.jtl --aggregate results/aggregate.csv

  Auto (reads JMX for scenarios, calculates from JTL):
    python generate_report.py

  Single report:
    python generate_report.py --jtl results/r.jtl

  Combined comparison report:
    python generate_report.py --compare results/r1.jtl results/r2.jtl

  With metadata:
    python generate_report.py --run-by "Bina" --type "Load Test" --env "Staging"

To get Aggregate CSV from JMeter:
  Open Aggregate Report listener -> click 'Save Table Data' -> save as aggregate.csv
"""

import csv, sys, os, re, argparse, xml.etree.ElementTree as ET
from datetime import datetime
from collections import defaultdict
import math
import configparser

HIGH_RT_THRESHOLD = 3000
KEY_PREFIX = '[KEY]'

C_NAVY   = "#1F3864"
C_BLUE   = "#2E75B6"
C_LBLUE  = "#D6E4F0"
C_WHITE  = "#FFFFFF"
C_LGREY  = "#F2F2F2"
C_RED    = "#C00000"
C_LRED   = "#FFDAD6"
C_GREEN  = "#375623"
C_LGREEN = "#E2EFDA"
C_TEXT   = "#1A1A2E"

# ── Config loader ─────────────────────────────────────────────────────────────

def _load_config():
    cfg = configparser.ConfigParser()
    config_path = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'config.ini'))
    cfg.read(config_path)
    return cfg

CONFIG = _load_config()

def _cfg(section, key, fallback):
    return CONFIG.get(section, key, fallback=fallback)

HIGH_RT_THRESHOLD = int(_cfg('report', 'threshold', 3000))

# Find JMX: config.ini [project] jmx= takes priority, then first .jmx alphabetically
def _find_jmx():
    jmeter_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'jmeter'))
    configured = _cfg('project', 'jmx', '')
    if configured:
        return os.path.join(jmeter_dir, configured)
    try:
        files = [f for f in os.listdir(jmeter_dir) if f.endswith('.jmx')]
        if files:
            return os.path.join(jmeter_dir, sorted(files)[0])
    except OSError:
        pass
    return os.path.join(jmeter_dir, 'test.jmx')

JMX_PATH = _find_jmx()
PROJECT_NAME = os.path.splitext(os.path.basename(JMX_PATH))[0]


# ── JMX reader ────────────────────────────────────────────────────────────────

def read_scenarios_from_jmx(jmx_path):
    """Extract thread group configs from JMX. Returns list of dicts."""
    scenarios = []
    try:
        tree = ET.parse(jmx_path)
        root = tree.getroot()
        for tg in root.iter('ThreadGroup'):
            name    = tg.get('testname', 'Unknown')
            enabled = tg.get('enabled', 'true').lower()
            if enabled == 'false':
                continue
            threads  = tg.findtext('intProp[@name="ThreadGroup.num_threads"]') or '1'
            ramp     = tg.findtext('intProp[@name="ThreadGroup.ramp_time"]') or '0'
            # Duration from scheduler or loop
            duration = tg.findtext('stringProp[@name="ThreadGroup.duration"]') or ''
            loops    = ''
            lc = tg.find('.//LoopController')
            if lc is not None:
                loops = lc.findtext('stringProp[@name="LoopController.loops"]') or ''

            dur_str  = f"{int(duration)//60}min" if duration.isdigit() and int(duration) >= 60 \
                       else (f"{duration}s" if duration else (f"{loops} loop(s)" if loops else 'N/A'))
            ramp_str = f"{ramp}s"
            scenarios.append({
                'name':     name,
                'users':    threads,
                'ramp':     ramp_str,
                'duration': dur_str,
            })
    except Exception as e:
        print(f"Warning: could not read JMX ({e}), using default scenario table.")
    return scenarios


def parse_scenarios_arg(scenario_list):
    """Parse 'Name:users:ramp:duration' strings from CLI."""
    result = []
    for s in scenario_list:
        parts = s.split(':')
        result.append({
            'name':     parts[0] if len(parts) > 0 else 'Scenario',
            'users':    parts[1] if len(parts) > 1 else '1',
            'ramp':     parts[2] if len(parts) > 2 else 'N/A',
            'duration': parts[3] if len(parts) > 3 else 'N/A',
        })
    return result


def scenario_table_html(scenarios):
    if not scenarios:
        return ""
    rows = "".join(
        f"<tr><td>{i+1}</td><td>{s['name']}</td><td>{s['users']}</td>"
        f"<td>{s['ramp']}</td><td>{s['duration']}</td></tr>"
        for i, s in enumerate(scenarios)
    )
    return f"""
<table style="width:auto;min-width:500px;margin-top:10px;">
  <thead><tr>
    <th>#</th><th>Thread Group</th><th>Users</th><th>Ramp-Up</th><th>Duration</th>
  </tr></thead>
  <tbody>{rows}</tbody>
</table>"""


# ── Aggregate CSV reader (JMeter 'Save Table Data') ─────────────────────────

def parse_aggregate_csv(csv_path):
    """
    Reads the CSV saved by JMeter's Aggregate Report 'Save Table Data' button.
    Returns stats dict keyed by label (same shape as compute_stats output),
    plus '__TOTAL__' for the TOTAL row.
    Expected columns (JMeter default):
      Label, # Samples, Average, Median, 90% Line, 95% Line, 99% Line,
      Min, Maximum, Error %, Throughput, Received KB/sec, Sent KB/sec
    """
    if not os.path.exists(csv_path):
        print(f"WARNING: Aggregate CSV not found: {os.path.abspath(csv_path)} — falling back to JTL calculation.")
        return {}
    stats = {}
    with open(csv_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            label = row.get('Label', '').strip()
            if not label:
                continue
            key = '__TOTAL__' if label.upper() == 'TOTAL' else label

            # Parse throughput — JMeter may write '2.1/sec', '44.2/min', '1.4/sec'
            tput_raw = row.get('Throughput', '0').strip()
            tput_val = _parse_throughput(tput_raw)
            tput_display = f"{round(tput_val, 2)}/sec"

            err_raw = row.get('Error %', '0').replace('%', '').strip()
            stats[key] = {
                'samples':    int(row.get('# Samples', 0)),
                'avg':        int(float(row.get('Average', 0))),
                'median':     int(float(row.get('Median', 0))),
                'min':        int(float(row.get('Min', 0))),
                'max':        int(float(row.get('Max', row.get('Maximum', 0)))),
                'p90':        int(float(row.get('90% Line', 0))),
                'p95':        int(float(row.get('95% Line', 0))),
                'p99':        int(float(row.get('99% Line', 0))),
                'error_pct':  float(err_raw) if err_raw else 0.0,
                'throughput': tput_val,
                'throughput_raw': tput_display,
                'kb_s':       float(row.get('Received KB/sec', 0) or 0),
                'errors':     0,
                'error_rows': [],
            }
    return stats


def _parse_throughput(raw):
    """Convert '2.1/sec', '44.2/min', '1.4/sec' -> float per second."""
    raw = raw.strip()
    try:
        if '/min' in raw:
            return round(float(raw.replace('/min', '')) / 60, 4)
        return float(raw.replace('/sec', '').replace('/s', ''))
    except ValueError:
        return 0.0


# ── JTL parser ────────────────────────────────────────────────────────────────

def parse_jtl(jtl_path):
    if not os.path.exists(jtl_path):
        print(f"ERROR: JTL file not found: {os.path.abspath(jtl_path)}")
        print("       Run the JMeter test first to generate results.")
        sys.exit(1)
    samples = []
    with open(jtl_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                samples.append({
                    'label':   row.get('label', ''),
                    'elapsed': int(row.get('elapsed', 0)),
                    'success': row.get('success', 'true').strip().lower() == 'true',
                    'code':    row.get('responseCode', ''),
                    'message': row.get('responseMessage', ''),
                    'bytes':   int(row.get('bytes', 0)),
                    'ts':      int(row.get('timeStamp', 0)),
                })
            except (ValueError, KeyError):
                continue
    return _extract_latest_run(samples)


def _extract_latest_run(samples):
    """If the JTL contains multiple appended runs, return only the last one.
    Detects run boundaries by finding gaps > 60s between consecutive timestamps."""
    if not samples:
        return samples
    samples_sorted = sorted(samples, key=lambda s: s['ts'])
    # Find the start of the last run: largest gap > 60000ms between consecutive samples
    GAP_MS = 60_000
    last_run_start = 0
    for i in range(1, len(samples_sorted)):
        gap = samples_sorted[i]['ts'] - samples_sorted[i-1]['ts']
        if gap > GAP_MS:
            last_run_start = i
    if last_run_start > 0:
        skipped = last_run_start
        samples_sorted = samples_sorted[last_run_start:]
        print(f"INFO: JTL contained multiple runs — using latest {len(samples_sorted)} samples (skipped {skipped} from previous runs).")
    return samples_sorted


def compute_stats(samples):
    by_label = defaultdict(list)
    for s in samples:
        by_label[s['label']].append(s)

    # JMeter uses total test duration (first to last sample across ALL labels) for throughput
    global_start = min(s['ts'] for s in samples)
    global_end   = max(s['ts'] + s['elapsed'] for s in samples)
    global_dur_s = (global_end - global_start) / 1000.0

    def label_stats(rows):
        elapsed     = sorted(r['elapsed'] for r in rows)
        n           = len(elapsed)
        errors      = [r for r in rows if not r['success']]
        total_bytes = sum(r['bytes'] for r in rows)
        throughput  = n / global_dur_s if global_dur_s > 0 else 0

        def pct(p):
            idx = min(int(math.ceil(p / 100.0 * n)) - 1, n - 1)
            return elapsed[max(idx, 0)]

        return {
            'samples':    n,
            'avg':        int(sum(elapsed) / n) if n else 0,
            'median':     elapsed[(n - 1) // 2] if n % 2 != 0 else (elapsed[n//2 - 1] + elapsed[n//2]) // 2 if elapsed else 0,
            'min':        elapsed[0] if elapsed else 0,
            'max':        elapsed[-1] if elapsed else 0,
            'p90':        pct(90),
            'p95':        pct(95),
            'p99':        pct(99),
            'errors':     len(errors),
            'error_pct':  round(len(errors) / n * 100, 2) if n else 0,
            'throughput': round(throughput, 2),
            'kb_s':       round(total_bytes / 1024 / global_dur_s, 2) if global_dur_s > 0 else 0,
            'error_rows': errors,
        }

    stats = {}
    for label, rows in sorted(by_label.items()):
        stats[label] = label_stats(rows)
    stats['__TOTAL__'] = label_stats(samples)
    return stats


def bottlenecks(stats, threshold):
    """Return labels where avg response time exceeds threshold, sorted by avg desc."""
    result = []
    for label, s in stats.items():
        if label == '__TOTAL__':
            continue
        if s['avg'] > threshold:
            result.append((label, s['avg'], s['p90'], s['p95'], s['max'], s['samples']))
    return sorted(result, key=lambda x: x[1], reverse=True)


def bottlenecks_table_html(items, threshold):
    if not items:
        return f'<p style="color:{C_GREEN};font-weight:bold">&#10003; All APIs are within the {threshold}ms threshold.</p>'
    rows = "".join(
        f'<tr><td>{label}</td><td class="hi-red">{avg}</td><td>{p90}</td><td>{p95}</td><td>{mx}</td><td>{n}</td></tr>'
        for label, avg, p90, p95, mx, n in items
    )
    return f"""
<table>
  <thead><tr>
    <th>API / Label</th><th>Avg (ms)</th><th>90th %ile (ms)</th><th>95th %ile (ms)</th><th>Max (ms)</th><th># Samples</th>
  </tr></thead>
  <tbody>{rows}</tbody>
</table>"""


def top5_errors(samples):
    counts, messages = defaultdict(int), {}
    for s in samples:
        if not s['success']:
            key = (s['label'], s['code'])
            counts[key] += 1
            messages[key] = s['message']
    return [(lb, cd, ct, messages.get((lb, cd), ''))
            for (lb, cd), ct in sorted(counts.items(), key=lambda x: x[1], reverse=True)[:5]]


# ── CSS ───────────────────────────────────────────────────────────────────────

INLINE_CSS = f"""
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family:'Calibri',Calibri,Arial,sans-serif; font-size:11pt;
       color:{C_TEXT}; background:{C_LGREY}; }}
.page {{ max-width:1100px; margin:0 auto; background:{C_WHITE};
         padding:32px 40px 48px; }}
h1 {{ font-size:22pt; color:{C_NAVY}; border-bottom:3px solid {C_BLUE};
      padding-bottom:8px; margin-bottom:20px; }}
h2 {{ font-size:14pt; color:{C_NAVY}; margin:28px 0 10px;
      border-left:4px solid {C_BLUE}; padding-left:10px; }}
h3 {{ font-size:12pt; color:{C_BLUE}; margin:18px 0 6px; }}
p  {{ line-height:1.6; margin-bottom:6px; }}
.meta-grid {{ display:grid; grid-template-columns:1fr 1fr;
              gap:6px 32px; margin-bottom:24px; }}
.meta-row {{ display:flex; gap:8px; font-size:10.5pt; }}
.meta-label {{ font-weight:bold; color:{C_NAVY}; min-width:140px; }}
table {{ width:100%; border-collapse:collapse; font-size:10pt; margin-bottom:16px; }}
th {{ background:{C_NAVY}; color:{C_WHITE}; padding:7px 10px;
      text-align:left; font-size:10pt; white-space:nowrap; }}
td {{ padding:6px 10px; border-bottom:1px solid #dde3ec; }}
tr:nth-child(even) td {{ background:{C_WHITE}; }}
tr:hover td {{ background:{C_LBLUE}; }}
.hi-red {{ color:{C_RED}; font-weight:bold; }}
.hi-green {{ color:{C_GREEN}; font-weight:bold; }}
.total-row td {{ background:{C_NAVY} !important; color:#FFFFFF !important; font-weight:bold; font-size:10.5pt; }}
tr:hover .total-row td {{ background:{C_NAVY} !important; }}
.key-row td {{ background:{C_LBLUE} !important; border-top:1px solid #333 !important; border-bottom:1px solid #333 !important; }}
.key-row td:first-child {{ border-left:1px solid #333 !important; }}
.key-row td:last-child {{ border-right:1px solid #333 !important; }}
tr:hover.key-row td {{ background:{C_LBLUE} !important; }}
.summary-cards {{ display:grid; grid-template-columns:repeat(4,1fr);
                  gap:14px; margin:16px 0 24px; }}
.card {{ background:{C_LBLUE}; border-radius:6px; padding:14px 16px;
         border-top:4px solid {C_BLUE}; }}
.card.red {{ background:{C_LRED}; border-top-color:{C_RED}; }}
.card.green {{ background:{C_LGREEN}; border-top-color:{C_GREEN}; }}
.card-val {{ font-size:20pt; font-weight:bold; color:{C_NAVY}; }}
.card-lbl {{ font-size:9pt; color:#555; margin-top:2px; }}
.footer {{ margin-top:36px; font-size:9pt; color:#888;
           border-top:1px solid #dde3ec; padding-top:10px; }}
@media print {{
  body {{ background:{C_WHITE}; }}
  .page {{ padding:0; }}
}}
</style>
"""


def rt_cell(val):
    cls = ' class="hi-red"' if val > HIGH_RT_THRESHOLD else ''
    return f'<td{cls}>{val}</td>'


def err_cell(pct):
    cls = ' class="hi-red"' if pct > 0 else ' class="hi-green"'
    return f'<td{cls}>{pct:.2f}%</td>'


def cards_html(total):
    err_cls = 'red' if total['error_pct'] > 0 else 'green'
    return f"""
<div class="summary-cards">
  <div class="card"><div class="card-val">{total['samples']}</div>
    <div class="card-lbl">Total Samples</div></div>
  <div class="card {err_cls}"><div class="card-val">{total['error_pct']}%</div>
    <div class="card-lbl">Error Rate</div></div>
  <div class="card"><div class="card-val">{total['avg']} ms</div>
    <div class="card-lbl">Avg Response Time</div></div>
  <div class="card"><div class="card-val">{total['throughput']}/s</div>
    <div class="card-lbl">Throughput</div></div>
</div>"""


def stats_table_html(stats, highlight=None):
    highlight = set(highlight or [])
    rows = ""
    for label, s in stats.items():
        if label == '__TOTAL__':
            continue
        tput = s.get('throughput_raw') or f"{s['throughput']}/s"
        # auto-highlight if label starts with [KEY] prefix or is in explicit highlight set
        display_label = label[len(KEY_PREFIX):].strip() if label.startswith(KEY_PREFIX) else label
        is_key = label.startswith(KEY_PREFIX) or label in highlight or display_label in highlight
        cls = ' class="key-row"' if is_key else ''
        rows += f"""<tr{cls}><td>{display_label}</td><td>{s['samples']}</td>
  {rt_cell(s['avg'])}<td>{s['median']}</td><td>{s['min']}</td><td>{s['max']}</td>
  <td>{s['p90']}</td><td>{s['p95']}</td><td>{s['p99']}</td>
  {err_cell(s['error_pct'])}<td>{tput}</td></tr>"""
    t = stats['__TOTAL__']
    tput_total = t.get('throughput_raw') or f"{t['throughput']}/s"
    rows += f"""<tr class="total-row">
  <td>TOTAL</td><td>{t['samples']}</td>
  <td>{t['avg']}</td><td>{t['median']}</td><td>{t['min']}</td><td>{t['max']}</td>
  <td>{t['p90']}</td><td>{t['p95']}</td><td>{t['p99']}</td>
  <td>{t['error_pct']}%</td><td>{tput_total}</td></tr>"""
    return f"""
<table>
  <thead><tr><th>Label</th><th># Samples</th><th>Avg (ms)</th><th>Median (ms)</th>
  <th>Min (ms)</th><th>Max (ms)</th><th>90th %ile</th><th>95th %ile</th><th>99th %ile</th>
  <th>Error %</th><th>Throughput</th></tr></thead>
  <tbody>{rows}</tbody>
</table>"""


def errors_table_html(samples):
    rows = "".join(
        f"<tr><td>{s['label']}</td><td>{s['code']}</td><td>{s['message']}</td></tr>"
        for s in samples if not s['success']
    ) or '<tr><td colspan="3" style="color:green;text-align:center">No errors</td></tr>'
    return f"""
<table>
  <thead><tr><th>Label</th><th>Response Code</th><th>Message</th></tr></thead>
  <tbody>{rows}</tbody>
</table>"""


def top5_table_html(top5):
    rows = "".join(
        f"<tr><td>{lb}</td><td>{cd}</td><td>{ct}</td><td>{mg}</td></tr>"
        for lb, cd, ct, mg in top5
    ) or '<tr><td colspan="4" style="color:green;text-align:center">No errors</td></tr>'
    return f"""
<table>
  <thead><tr><th>Sampler Label</th><th>Response Code</th><th>Count</th><th>Message</th></tr></thead>
  <tbody>{rows}</tbody>
</table>"""


# ── Report builders ───────────────────────────────────────────────────────────

def build_single_report(jtl_path, scenarios, run_by, test_type, env, out_path, aggregate_csv=None, highlight=None):
    samples = parse_jtl(jtl_path)
    if not samples:
        print(f"ERROR: No samples found in {jtl_path}")
        sys.exit(1)

    if aggregate_csv:
        stats = parse_aggregate_csv(aggregate_csv)
        if not stats or '__TOTAL__' not in stats:
            if stats:
                print("WARNING: No TOTAL row found in aggregate CSV, falling back to JTL calculation.")
            stats = compute_stats(samples)
        # detect [KEY] labels from JTL and apply to matching stats entries
        jtl_labels = set(s['label'] for s in samples)
        key_labels = {lbl[len(KEY_PREFIX):].strip() for lbl in jtl_labels if lbl.startswith(KEY_PREFIX)}
        for lbl in list(stats.keys()):
            if lbl in key_labels:
                stats[lbl]['is_key'] = True
    else:
        stats = compute_stats(samples)
        for lbl in list(stats.keys()):
            if lbl.startswith(KEY_PREFIX):
                stats[lbl]['is_key'] = True
    top5   = top5_errors(samples)
    total  = stats['__TOTAL__']
    now    = datetime.now().strftime('%d-%b-%Y %H:%M')
    ts_min = min(s['ts'] for s in samples)
    dur_s  = (max(s['ts'] + s['elapsed'] for s in samples) - ts_min) / 1000
    dur_str   = f"{int(dur_s//60)}m {int(dur_s%60)}s"
    start_str = datetime.fromtimestamp(ts_min/1000).strftime('%d-%b-%Y %H:%M:%S')

    scen_tbl = scenario_table_html(scenarios)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{PROJECT_NAME} Performance Test Report</title>
{INLINE_CSS}
</head>
<body>
<div class="page">
  <h1>{PROJECT_NAME} Performance Test Report</h1>

  <h2>Objective</h2>
  <p>To validate the <strong>{PROJECT_NAME}</strong> application performance under the defined load conditions
  across all configured test scenarios. The test measures response time, throughput, and error rate
  and identifies endpoints that may exhibit performance degradation or potential bottlenecks.</p>
  {scen_tbl}

  <h2>Test Summary</h2>
  <div class="meta-grid">
    <div class="meta-row"><span class="meta-label">Project:</span><span>{PROJECT_NAME} Performance Test</span></div>
    <div class="meta-row"><span class="meta-label">Environment:</span><span>{env}</span></div>
    <div class="meta-row"><span class="meta-label">Tool Used:</span><span>Apache JMeter 5.6.3</span></div>
    <div class="meta-row"><span class="meta-label">Test Type:</span><span>{test_type}</span></div>
    <div class="meta-row"><span class="meta-label">Start Time:</span><span>{start_str}</span></div>
    <div class="meta-row"><span class="meta-label">Duration:</span><span>{dur_str}</span></div>
    <div class="meta-row"><span class="meta-label">Run By:</span><span>{run_by}</span></div>
    <div class="meta-row"><span class="meta-label">Report Generated:</span><span>{now}</span></div>
    <div class="meta-row"><span class="meta-label">Metrics Evaluated:</span>
      <span>Response Time (ms), Throughput, Error Rate</span></div>
  </div>

  {cards_html(total)}

  <h2>Statistics</h2>
  <p style="font-size:9.5pt;color:#555;margin-bottom:6px;">Avg response times highlighted in red exceed {HIGH_RT_THRESHOLD}ms threshold.</p>
  {stats_table_html(stats, highlight)}

  <h2>Top Performance Bottlenecks</h2>
  <p style="font-size:9.5pt;color:#555;margin-bottom:6px;">APIs with average response time exceeding the <strong>{HIGH_RT_THRESHOLD}ms</strong> threshold, sorted by slowest first.</p>
  {bottlenecks_table_html(bottlenecks(stats, HIGH_RT_THRESHOLD), HIGH_RT_THRESHOLD)}

  <h2>Errors</h2>
  {errors_table_html(samples)}

  <h2>Top 5 Errors by Sampler</h2>
  {top5_table_html(top5)}

  <div class="footer">
    Generated by {PROJECT_NAME} Performance Report Generator &bull; {now}
  </div>
</div>
</body>
</html>"""

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"Report saved: {out_path}")


def build_combined_report(jtl_paths, scenarios, run_by, test_type, env, out_path):
    now = datetime.now().strftime('%d-%b-%Y %H:%M')
    all_runs = []
    for jtl_path in jtl_paths:
        samples = parse_jtl(jtl_path)
        stats   = compute_stats(samples)
        top5    = top5_errors(samples)
        # label for this run = filename without extension
        label = os.path.splitext(os.path.basename(jtl_path))[0]
        all_runs.append((label, jtl_path, samples, stats, top5))

    scen_tbl = scenario_table_html(scenarios)

    # Comparison table
    comp_header = "<tr><th>Metric</th>" + "".join(
        f'<th class="compare-header">{lb}</th>' for lb, *_ in all_runs) + "</tr>"

    def comp_row(metric, key, suffix=""):
        vals = [s['__TOTAL__'][key] for _, _, _, s, _ in all_runs]
        cells = ""
        for v in vals:
            best  = min(vals) if key != 'throughput' else max(vals)
            worst = max(vals) if key != 'throughput' else min(vals)
            if v == best and len(set(vals)) > 1:
                cls = ' class="hi-green"'
            elif v == worst and len(set(vals)) > 1:
                cls = ' class="hi-red"'
            else:
                cls = ''
            cells += f"<td{cls}>{v}{suffix}</td>"
        return f"<tr><td><strong>{metric}</strong></td>{cells}</tr>"

    comp_table = f"""
<table>
  <thead>{comp_header}</thead>
  <tbody>
    {comp_row('Total Samples',     'samples')}
    {comp_row('Avg Response (ms)', 'avg')}
    {comp_row('90th %ile (ms)',    'p90')}
    {comp_row('95th %ile (ms)',    'p95')}
    {comp_row('99th %ile (ms)',    'p99')}
    {comp_row('Max (ms)',          'max')}
    {comp_row('Error Rate',        'error_pct', '%')}
    {comp_row('Throughput',        'throughput', '/s')}
  </tbody>
</table>"""

    # Key observations
    totals = [s['__TOTAL__'] for _, _, _, s, _ in all_runs]
    labels = [lb for lb, *_ in all_runs]
    insights = []
    for i in range(1, len(totals)):
        prev, curr = totals[i-1], totals[i]
        rt_delta  = curr['avg'] - prev['avg']
        rt_pct    = round(rt_delta / prev['avg'] * 100, 1) if prev['avg'] else 0
        err_delta = curr['error_pct'] - prev['error_pct']
        insights.append(
            f"<li>From <strong>{labels[i-1]}</strong> to <strong>{labels[i]}</strong>: "
            f"avg response time {'increased' if rt_delta>0 else 'decreased'} by "
            f"<strong>{abs(rt_delta)}ms ({abs(rt_pct)}%)</strong>; "
            f"error rate {'rose to' if err_delta>0 else 'stayed at'} "
            f"<strong>{curr['error_pct']}%</strong>.</li>"
        )

    # Per-run detail sections
    per_run_html = ""
    for run_label, jtl_path, samples, stats, top5 in all_runs:
        total     = stats['__TOTAL__']
        ts_min    = min(s['ts'] for s in samples)
        ts_max    = max(s['ts'] for s in samples)
        dur       = (ts_max - ts_min) / 1000
        start_str = datetime.fromtimestamp(ts_min/1000).strftime('%d-%b-%Y %H:%M:%S')

        stat_rows = ""
        for label, s in stats.items():
            if label == '__TOTAL__':
                continue
            stat_rows += f"""<tr><td>{label}</td><td>{s['samples']}</td>
  {rt_cell(s['avg'])}<td>{s['p90']}</td><td>{s['p95']}</td>
  {err_cell(s['error_pct'])}<td>{s['throughput']}/s</td></tr>"""
        stat_rows += f"""<tr style="background:{C_NAVY};color:{C_WHITE};font-weight:bold;">
  <td>TOTAL</td><td>{total['samples']}</td>
  <td>{total['avg']}</td><td>{total['p90']}</td><td>{total['p95']}</td>
  <td>{total['error_pct']}%</td><td>{total['throughput']}/s</td></tr>"""

        per_run_html += f"""
<h2>{run_label} &mdash; {start_str} &mdash; {int(dur//60)}m {int(dur%60)}s</h2>
{cards_html(total)}
<h3>Statistics</h3>
<table>
  <thead><tr><th>Label</th><th># Samples</th><th>Avg (ms)</th>
  <th>90th %ile</th><th>95th %ile</th><th>Error %</th><th>Throughput</th></tr></thead>
  <tbody>{stat_rows}</tbody>
</table>
<h3>Top 5 Errors by Sampler</h3>
{top5_table_html(top5)}"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{PROJECT_NAME} Performance Test - Combined Report</title>
{INLINE_CSS}
</head>
<body>
<div class="page">
  <h1>{PROJECT_NAME} Performance Test Report &mdash; Combined</h1>

  <h2>Objective</h2>
  <p>To validate the <strong>{PROJECT_NAME}</strong> application performance under the defined load conditions
  across all configured test scenarios. The test measures response time, throughput, and error rate
  and identifies endpoints that may exhibit performance degradation or potential bottlenecks.</p>
  {scen_tbl}

  <h2>Test Summary</h2>
  <div class="meta-grid">
    <div class="meta-row"><span class="meta-label">Project:</span><span>{PROJECT_NAME} Performance Test</span></div>
    <div class="meta-row"><span class="meta-label">Environment:</span><span>{env}</span></div>
    <div class="meta-row"><span class="meta-label">Tool Used:</span><span>Apache JMeter 5.6.3</span></div>
    <div class="meta-row"><span class="meta-label">Test Type:</span><span>{test_type}</span></div>
    <div class="meta-row"><span class="meta-label">Run By:</span><span>{run_by}</span></div>
    <div class="meta-row"><span class="meta-label">Report Generated:</span><span>{now}</span></div>
  </div>

  <h2>Load Comparison Summary</h2>
  {comp_table}

  <h2>Key Observations</h2>
  <ul style="padding-left:20px;line-height:1.8">
    {''.join(insights) if insights else '<li>Only one run provided — no comparison available.</li>'}
  </ul>

  {per_run_html}

  <div class="footer">
    Generated by {PROJECT_NAME} Performance Report Generator &bull; {now}
  </div>
</div>
</body>
</html>"""

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"Combined report saved: {out_path}")


# ── Entry point ───────────────────────────────────────────────────────────────

def _resolve(path):
    """Resolve a path: if it exists as-is use it, otherwise try relative to project root."""
    if os.path.isabs(path) or os.path.exists(path):
        return path
    project_root = os.path.join(os.path.dirname(__file__), '..')
    candidate = os.path.normpath(os.path.join(project_root, path))
    if os.path.exists(candidate):
        return candidate
    return path  # return original so error message is meaningful


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--threshold', type=int, default=None, help='Response time threshold in ms (default: 3000)')
    parser.add_argument('--highlight', nargs='+', help='Label names to highlight as key requests')
    parser.add_argument('--aggregate', help='JMeter Aggregate Report CSV (from Save Table Data button) — uses exact JMeter values')
    parser.add_argument('--jtl',       help='Path to JTL file (absolute or relative to project root)')
    parser.add_argument('--compare',   nargs='+', help='Multiple JTL files for combined report')
    parser.add_argument('--scenarios', nargs='+',
                        help='Thread group info: "Name:users:ramp:duration" (overrides JMX auto-read)')
    parser.add_argument('--run-by',    default=_cfg('report', 'run_by', os.environ.get('USERNAME', os.environ.get('USER', 'QA Team')).title()))
    parser.add_argument('--type',      default=_cfg('report', 'type', 'Performance / Load Test'))
    parser.add_argument('--env',       default=_cfg('report', 'env', 'Staging'))
    parser.add_argument('--out',       default=None)
    args = parser.parse_args()

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'results'))
    os.makedirs(results_dir, exist_ok=True)

    if args.jtl:
        args.jtl = _resolve(args.jtl)
    if args.aggregate:
        args.aggregate = _resolve(args.aggregate)
    if args.compare:
        args.compare = [_resolve(p) for p in args.compare]

    # CLI threshold overrides config.ini which overrides built-in default
    if args.threshold:
        globals()['HIGH_RT_THRESHOLD'] = args.threshold

    # Apply highlight from config.ini if not passed via CLI
    if not args.highlight:
        cfg_labels = _cfg('highlight', 'labels', '')
        if cfg_labels.strip():
            args.highlight = [l.strip() for l in cfg_labels.split(',') if l.strip()]

    # Resolve scenarios: CLI > JMX auto-read
    if args.scenarios:
        scenarios = parse_scenarios_arg(args.scenarios)
    else:
        scenarios = read_scenarios_from_jmx(JMX_PATH)

    if args.compare:
        out = args.out or os.path.join(results_dir, f'{PROJECT_NAME}_combined_report_{ts}.html')
        build_combined_report(args.compare, scenarios, args.run_by, args.type, args.env, out)
    elif args.jtl:
        out = args.out or os.path.join(results_dir, f'{PROJECT_NAME}_report_{ts}.html')
        build_single_report(args.jtl, scenarios, args.run_by, args.type, args.env, out, args.aggregate, args.highlight)
    else:
        jtl_files = [os.path.join(results_dir, f) for f in os.listdir(results_dir) if f.endswith('.jtl')]
        if not jtl_files:
            print(f"ERROR: No JTL files found in {results_dir}")
            print("       Run the JMeter test first, then re-run this script.")
            sys.exit(1)
        latest = max(jtl_files, key=os.path.getmtime)
        print(f"Auto-detected JTL: {latest}")
        out = args.out or os.path.join(results_dir, f'{PROJECT_NAME}_report_{ts}.html')
        build_single_report(latest, scenarios, args.run_by, args.type, args.env, out, args.aggregate, args.highlight)


if __name__ == '__main__':
    main()
