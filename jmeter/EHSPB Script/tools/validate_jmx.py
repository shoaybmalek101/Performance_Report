"""Structural validation of the generated JMeter plan (no execution)."""
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JMX = os.path.join(ROOT, "EHSPlanBuilder_Performance_Test.jmx")

KNOWN = {
    "TestPlan", "SetupThreadGroup", "ThreadGroup", "PostThreadGroup",
    "TransactionController", "IfController", "ThroughputController",
    "HTTPSamplerProxy", "JSR223Sampler", "JSR223PreProcessor",
    "HeaderManager", "CookieManager", "CacheManager", "CSVDataSet",
    "ConfigTestElement", "UniformRandomTimer", "ConstantThroughputTimer",
    "JSONPostProcessor", "RegexExtractor", "ResponseAssertion",
    "JSONPathAssertion", "DurationAssertion", "BackendListener",
    "ResultCollector", "hashTree",
}

REQUIRED = {
    "HTTPSamplerProxy": ["HTTPSampler.domain", "HTTPSampler.path", "HTTPSampler.method"],
    "TransactionController": ["TransactionController.includeTimers"],
    "ThreadGroup": ["ThreadGroup.num_threads", "ThreadGroup.ramp_time"],
    "IfController": ["IfController.condition"],
    "JSONPostProcessor": ["JSONPostProcessor.referenceNames",
                          "JSONPostProcessor.jsonPathExprs"],
    "ResponseAssertion": ["Assertion.test_field", "Assertion.test_type"],
    "JSONPathAssertion": ["JSON_PATH"],
    "DurationAssertion": ["DurationAssertion.duration"],
}

errors = []
warnings = []

# 1. well-formedness
tree = ET.parse(JMX)
root = tree.getroot()
if root.tag != "jmeterTestPlan":
    errors.append("root element is %s" % root.tag)
if root.get("jmeter") != "5.6.3":
    warnings.append("jmeter version attribute is %s" % root.get("jmeter"))

# 2. every hashTree child must be followed by its own hashTree
def walk(ht, path):
    kids = list(ht)
    i = 0
    while i < len(kids):
        el = kids[i]
        name = el.tag
        if name == "hashTree":
            errors.append("orphan hashTree under %s" % path)
            i += 1
            continue
        if name not in KNOWN:
            errors.append("unknown element %s under %s" % (name, path))
        if i + 1 >= len(kids) or kids[i + 1].tag != "hashTree":
            errors.append("element %s (%s) has no following hashTree" % (name, path))
            i += 1
            continue
        props = {p.get("name") for p in el if p.tag in ("stringProp", "boolProp", "intProp", "longProp", "doubleProp")}
        for req in REQUIRED.get(name, []):
            if req not in props:
                errors.append("%s missing property %s" % (name, req))
        walk(kids[i + 1], path + "/" + (el.get("testname") or name))
        i += 2

for top in root:
    if top.tag == "hashTree":
        walk(top, "root")

# 3. counts
samplers = root.findall(".//HTTPSamplerProxy")
txs = root.findall(".//TransactionController")
if len(samplers) < 30:
    errors.append("only %d samplers" % len(samplers))
if len(txs) < 10:
    errors.append("only %d transaction controllers" % len(txs))

# 4. duplicate sampler names
names = [s.get("testname") for s in samplers]
dups = sorted({n for n in names if names.count(n) > 1})
if dups:
    warnings.append("duplicate sampler names: %s" % dups)

# 5. variable resolution
text = open(JMX, encoding="utf-8").read()
refs = {r for r in re.findall(r"\$\{([^}]+)\}", text)}
funcs = {r for r in refs if r.startswith("__")}
plain = refs - funcs
defined = set()
for udv in root.findall(".//elementProp[@elementType='Argument']"):
    nm = udv.find("stringProp[@name='Argument.name']")
    if nm is not None and nm.text:
        defined.add(nm.text)
for csv in root.findall(".//CSVDataSet"):
    vn = csv.find("stringProp[@name='variableNames']")
    if vn is not None and vn.text:
        defined.update(x.strip() for x in vn.text.split(","))
for pp in root.findall(".//JSONPostProcessor"):
    rn = pp.find("stringProp[@name='JSONPostProcessor.referenceNames']")
    if rn is not None and rn.text:
        defined.update(x.strip() for x in rn.text.split(","))
for rx in root.findall(".//RegexExtractor"):
    rn = rx.find("stringProp[@name='RegexExtractor.refname']")
    if rn is not None and rn.text:
        defined.add(rn.text.strip())
for js in root.findall(".//JSR223PreProcessor"):
    sc = js.find("stringProp[@name='script']")
    if sc is not None and sc.text:
        defined.update(re.findall(r"vars\.put\('([^']+)'", sc.text))
for js in root.findall(".//JSR223Sampler"):
    sc = js.find("stringProp[@name='script']")
    if sc is not None and sc.text:
        defined.update(re.findall(r"vars\.put\('([^']+)'", sc.text))

builtin = {"password", "threads", "rampup", "duration", "scenario"}
undefined = sorted(v for v in plain if v not in defined and v not in builtin)
if undefined:
    errors.append("undefined variables: %s" % undefined)

# 6. CSV file present
csv_cfg = root.find(".//CSVDataSet/stringProp[@name='filename']")
if csv_cfg is None:
    errors.append("CSV Data Set Config missing")
else:
    rel = csv_cfg.text.replace("${__P(data.dir,.)}", ".").replace("${__P(data.dir,.)}/", "")
    rel = rel.replace("./", "")
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        errors.append("CSV file not found: %s" % path)

# 7. password must not be hardcoded
if "manish_ace" in text and text.count("manish_ace") > 1:
    errors.append("possible hardcoded password in JMX")

print("samplers:", len(samplers))
print("transactions:", len(txs))
print("json extractors:", len(root.findall('.//JSONPostProcessor')))
print("regex extractors:", len(root.findall('.//RegexExtractor')))
print("response assertions:", len(root.findall('.//ResponseAssertion')))
print("json path assertions:", len(root.findall('.//JSONPathAssertion')))
print("duration assertions:", len(root.findall('.//DurationAssertion')))
print("variables referenced:", len(plain))
print()
for w in warnings:
    print("WARN:", w)
for e in errors:
    print("ERROR:", e)
if not errors:
    print("VALIDATION PASSED")
sys.exit(1 if errors else 0)
