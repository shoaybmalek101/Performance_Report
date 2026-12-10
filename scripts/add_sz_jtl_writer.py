"""
Adds a Simple Data Writer ResultCollector to SZ.jmx so that JTL results
are saved automatically when running from CLI or JMeter GUI.

The writer is inserted as the FIRST child of the top-level hashTree
(sibling of the ThreadGroup / ProxyControl), so it captures all samplers.

JTL path written: results/SZ/results_latest.jtl
(relative to JMeter working directory, i.e. PerformanceTests/)
"""

import re

JMX = r'd:\Bina_Working\Automation\JMeter-Scripts\jmeter-scripts\PerformanceTests\jmeter\SZ.jmx'
JTL_PATH = 'results/SZ/results_latest.jtl'

DATA_WRITER_XML = f"""
      <ResultCollector guiclass="SimpleDataWriter" testclass="ResultCollector" testname="Save Results (JTL)" enabled="true">
        <boolProp name="ResultCollector.error_logging">false</boolProp>
        <objProp>
          <name>saveConfig</name>
          <value class="SampleSaveConfiguration">
            <time>true</time>
            <latency>true</latency>
            <timestamp>true</timestamp>
            <success>true</success>
            <label>true</label>
            <code>true</code>
            <message>true</message>
            <threadName>true</threadName>
            <dataType>true</dataType>
            <encoding>false</encoding>
            <assertions>true</assertions>
            <subresults>true</subresults>
            <responseData>false</responseData>
            <samplerData>false</samplerData>
            <xml>false</xml>
            <fieldNames>true</fieldNames>
            <responseHeaders>false</responseHeaders>
            <requestHeaders>false</requestHeaders>
            <responseDataOnError>false</responseDataOnError>
            <saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>
            <bytes>true</bytes>
            <sentBytes>true</sentBytes>
            <url>true</url>
            <threadCounts>true</threadCounts>
            <idleTime>true</idleTime>
            <connectTime>true</connectTime>
          </value>
        </objProp>
        <stringProp name="filename">{JTL_PATH}</stringProp>
      </ResultCollector>
      <hashTree/>"""

with open(JMX, 'r', encoding='utf-8') as f:
    content = f.read()

# Check if a Simple Data Writer already exists with a filename
if 'SimpleDataWriter' in content and JTL_PATH in content:
    print('Simple Data Writer already present with correct path. No changes needed.')
else:
    # Insert after the opening of the top-level hashTree that contains the TestPlan's children.
    # The structure is: <jmeterTestPlan><hashTree><TestPlan>...</TestPlan><hashTree> ← insert here
    # We find the second <hashTree> (the one that opens after </TestPlan>) and insert after it.
    # More reliably: find the ProxyControl block and insert the ResultCollector just before it.
    
    # Strategy: insert just before </hashTree>\n</jmeterTestPlan> — i.e. at the very end
    # of the top-level hashTree, after all existing content.
    # This ensures it's a sibling of all thread groups and captures everything.
    
    insert_marker = '    </hashTree>\n  </hashTree>\n</jmeterTestPlan>'
    replacement   = DATA_WRITER_XML + '\n    </hashTree>\n  </hashTree>\n</jmeterTestPlan>'
    
    if insert_marker not in content:
        # Try alternate whitespace
        insert_marker = '  </hashTree>\n</jmeterTestPlan>'
        replacement   = DATA_WRITER_XML + '\n  </hashTree>\n</jmeterTestPlan>'
    
    if insert_marker not in content:
        print('ERROR: Could not find insertion point. Check JMX structure manually.')
    else:
        new_content = content.replace(insert_marker, replacement, 1)
        with open(JMX, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f'Done. Simple Data Writer added. JTL will be saved to: {JTL_PATH}')
        print('Note: Create the results/SZ/ folder before running the test.')
