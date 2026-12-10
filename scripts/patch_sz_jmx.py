"""
Patch SZ.jmx:
  1. Add User Defined Variables (URL, PORT, auth_token) to the Test Plan
  2. Replace hardcoded domain  -> ${URL}
  3. Replace hardcoded port    -> ${PORT}  (in header values only)
  4. Replace hardcoded token   -> Bearer ${auth_token}
"""

import re

SRC = r"d:\Bina_Working\Automation\JMeter-Scripts\jmeter-scripts\PerformanceTests\jmeter\SZ.jmx"

with open(SRC, "r", encoding="utf-8") as f:
    content = f.read()

# ── 1. Inject User Defined Variables into the Test Plan ──────────────────────
UDV_BLOCK = """      <elementProp name="TestPlan.user_defined_variables" elementType="Arguments" guiclass="ArgumentsPanel" testclass="Arguments" testname="User Defined Variables">
        <collectionProp name="Arguments.arguments">
          <elementProp name="URL" elementType="Argument">
            <stringProp name="Argument.name">URL</stringProp>
            <stringProp name="Argument.value">erp.dev.szwholesale.net</stringProp>
            <stringProp name="Argument.metadata">=</stringProp>
          </elementProp>
          <elementProp name="PORT" elementType="Argument">
            <stringProp name="Argument.name">PORT</stringProp>
            <stringProp name="Argument.value">52182</stringProp>
            <stringProp name="Argument.metadata">=</stringProp>
          </elementProp>
          <elementProp name="auth_token" elementType="Argument">
            <stringProp name="Argument.name">auth_token</stringProp>
            <stringProp name="Argument.value"></stringProp>
            <stringProp name="Argument.metadata">=</stringProp>
          </elementProp>
        </collectionProp>
      </elementProp>"""

OLD_UDV = """      <elementProp name="TestPlan.user_defined_variables" elementType="Arguments" guiclass="ArgumentsPanel" testclass="Arguments" testname="User Defined Variables">
        <collectionProp name="Arguments.arguments"/>
      </elementProp>"""

content = content.replace(OLD_UDV, UDV_BLOCK, 1)

# ── 2. Replace domain in HTTPSampler.domain ───────────────────────────────────
content = content.replace(
    "<stringProp name=\"HTTPSampler.domain\">erp.stag.szwholesale.net</stringProp>",
    "<stringProp name=\"HTTPSampler.domain\">${URL}</stringProp>"
)

# ── 3. Replace port in header values (Referer, screen-url, Origin) ────────────
# Covers both :55401 and :52182 occurrences in header string values
content = re.sub(
    r'(https://erp\.(?:stag|dev)\.szwholesale\.net):\d+',
    r'\1:${PORT}',
    content
)

# ── 4. Replace hardcoded Bearer token ─────────────────────────────────────────
content = re.sub(
    r'Bearer [A-Za-z0-9|]+',
    'Bearer ${auth_token}',
    content
)

with open(SRC, "w", encoding="utf-8") as f:
    f.write(content)

print("Done. SZ.jmx patched successfully.")
