# Performance Tests

## Prerequisites

| Requirement | Notes |
|---|---|
| [Apache JMeter 5.6.3+](https://jmeter.apache.org/download_jmeter.cgi) | Any install location |
| Python 3.8+ | For report generation only |

---

## Running the Test (JMeter GUI)

1. Open JMeter GUI
2. **File → Open** → select the `.jmx` file from `jmeter/` folder
3. Click **Run → Start**

> JTL and aggregate CSV are saved automatically to `results/<ProjectName>/` folder.

---

## Generating the HTML Report

Open a terminal, `cd` into the project root folder (`PerformanceTests/`), then run:

**Auto-detect latest JTL:**
```bat
python scripts\generate_report.py
```

**Specific JTL file:**
```bat
python scripts\generate_report.py --jtl results\MMG\results_latest.jtl
```

**With metadata:**
```bat
python scripts\generate_report.py --run-by "Your Name" --type "Load Test" --env "Staging"
```

The report is saved to `results/<ProjectName>_report_<timestamp>.html`.

---

## Switching Projects

Edit `config.ini` and set the `jmx` value to the target JMX filename:

```ini
[project]
jmx = MMG.jmx
```

Then run `python scripts\generate_report.py` — report title, scenario table, and JTL path all update automatically.

---

## Project Structure

```
PerformanceTests/
├── jmeter/
│   ├── MMG.jmx              # JMeter test plan (MMG project)
│   └── ProjectB.jmx         # JMeter test plan (other projects)
├── results/
│   ├── MMG/
│   │   ├── results_latest.jtl        # Current run JTL
│   │   ├── results_20250115_090000.jtl  # Archived previous runs
│   │   └── aggregate.csv             # Current run aggregate
│   └── MMG_report_20250115_143022.html  # Generated reports
├── data/
│   └── users.csv            # Test credentials
├── scripts/
│   ├── run-performance-test.bat   # Windows CLI test runner (optional)
│   ├── run-performance-test.sh    # macOS/Linux CLI test runner (optional)
│   └── generate_report.py         # HTML report generator
├── config.ini               # Project settings (threshold, metadata, active JMX)
└── README.md
```

---

## Adding a New Project

1. Add the new `.jmx` file to `jmeter/`
2. Update `config.ini` → `jmx = NewProject.jmx`
3. Run the test in JMeter GUI
4. Run `python scripts\generate_report.py`
