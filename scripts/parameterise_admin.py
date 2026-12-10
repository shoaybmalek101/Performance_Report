"""
Parameterises form_build_id, form_token, and title in the three admin controllers:
  ADD Article, ADD Detube, Add newsletter-articles

For each controller:
1. Adds RegexExtractors after the GET /node/add/<type> sampler to extract
   form_build_id and form_token from the response.
2. Replaces hardcoded form_build_id, form_token, and title values in the POST
   with JMeter variables.

Only modifies these three controllers. Nothing else is touched.
"""

import re

JMX = 'jmeter/osho-performance.jmx'

REGEX_EXTRACTOR_TEMPLATE = """
            <RegexExtractor guiclass="RegexExtractorGui" testclass="RegexExtractor" testname="Extract {var_suffix}" enabled="true">
              <stringProp name="RegexExtractor.useHeaders">false</stringProp>
              <stringProp name="RegexExtractor.refname">{var_name}</stringProp>
              <stringProp name="RegexExtractor.regex">name=&quot;{field_name}&quot;[^&gt;]*value=&quot;([^&quot;]+)&quot;</stringProp>
              <stringProp name="RegexExtractor.template">$1$</stringProp>
              <stringProp name="RegexExtractor.default">NOT_FOUND</stringProp>
              <boolProp name="RegexExtractor.default_empty_value">false</boolProp>
              <stringProp name="RegexExtractor.match_number">1</stringProp>
            </RegexExtractor>
            <hashTree/>"""

with open(JMX, encoding='utf-8') as f:
    content = f.read()

original = content  # keep for diff check

# ── Helper: insert RegexExtractors into the hashTree of a specific GET sampler ──

def add_extractors_after_get(content, get_testname_fragment, var_prefix):
    """
    Finds the GET sampler whose testname contains get_testname_fragment,
    then inserts two RegexExtractors (form_build_id, form_token) into its hashTree.
    """
    # Find the closing </hashTree> of that GET sampler's hashTree and insert before it
    # Pattern: find the sampler, then find its first </hashTree>
    pattern = rf'(testname="{re.escape(get_testname_fragment)}"[^>]*>.*?<hashTree>)(.*?)(</hashTree>)'
    
    extractors = (
        REGEX_EXTRACTOR_TEMPLATE.format(
            var_suffix=f'{var_prefix} form_build_id',
            var_name=f'{var_prefix}_form_build_id',
            field_name='form_build_id'
        ) +
        REGEX_EXTRACTOR_TEMPLATE.format(
            var_suffix=f'{var_prefix} form_token',
            var_name=f'{var_prefix}_form_token',
            field_name='form_token'
        )
    )

    # Use a targeted replacement: find the GET sampler block and its immediate hashTree
    # We look for the specific testname and inject into the first empty or near-empty hashTree after it
    marker = f'testname="{get_testname_fragment}"'
    idx = content.find(marker)
    if idx == -1:
        print(f'WARNING: GET sampler not found: {get_testname_fragment}')
        return content

    # Find the hashTree that belongs to this sampler (first <hashTree> after the sampler close tag)
    sampler_end = content.find('</HTTPSamplerProxy>', idx)
    if sampler_end == -1:
        print(f'WARNING: Could not find end of sampler: {get_testname_fragment}')
        return content

    hashtree_start = content.find('<hashTree>', sampler_end)
    hashtree_end   = content.find('</hashTree>', hashtree_start)

    # Insert extractors before </hashTree>
    content = content[:hashtree_end] + extractors + '\n          ' + content[hashtree_end:]
    print(f'  Added extractors after GET: {get_testname_fragment}')
    return content


def replace_param(content, sampler_testname, param_name, old_value, new_value):
    """Replace a specific param value inside a specific sampler."""
    idx = content.find(f'testname="{sampler_testname}"')
    if idx == -1:
        print(f'WARNING: Sampler not found: {sampler_testname}')
        return content
    # Find the param within this sampler's scope (next 5000 chars)
    scope = content[idx:idx+5000]
    if old_value not in scope:
        print(f'WARNING: Value not found in {sampler_testname}: {old_value[:40]}')
        return content
    # Replace only within scope
    new_scope = scope.replace(old_value, new_value, 1)
    content = content[:idx] + new_scope + content[idx+5000:]
    print(f'  Replaced in {sampler_testname}: {param_name} = {new_value}')
    return content


print('=== Parameterising ADD Article ===')
# GET sampler that loads the article form (the one before the POST)
content = add_extractors_after_get(content, '/node/add/article-354', 'article')
# Replace hardcoded values in the POST sampler
content = replace_param(content, '/node/add/article-391', 'title',
    'Performance Test Article - OSHO Meditation 001',
    'Performance Test Article ${__threadNum} ${__time(yyyyMMddHHmmss)}')
content = replace_param(content, '/node/add/article-391', 'form_build_id',
    'form-pK9tN_gczrvnK9Py1LBnr1L8pEmX69PVcXrJS1muQIU',
    '${article_form_build_id}')
content = replace_param(content, '/node/add/article-391', 'form_token',
    'RmlAKUgpFxkgUuINjyXjAzOu15S3r4HbCTrTmYVTGuE',
    '${article_form_token}')

print('\n=== Parameterising ADD Detube ===')
content = add_extractors_after_get(content, '/node/add/detube-409', 'detube')
content = replace_param(content, '/node/add/detube-423', 'title',
    'OSHO Meditation and Awareness',
    'OSHO Meditation and Awareness ${__threadNum} ${__time(yyyyMMddHHmmss)}')
content = replace_param(content, '/node/add/detube-423', 'form_build_id',
    'form-hvYuX9LgeTNqv1oaBiJjPAoLm8Vcv7Evz8V1FE024pQ',
    '${detube_form_build_id}')
content = replace_param(content, '/node/add/detube-423', 'form_token',
    'izhKUcK_BRNaQOjeE3AqhPvmS4BHMPQUyUZfpTx9jsQ',
    '${detube_form_token}')

print('\n=== Parameterising Add newsletter-articles ===')
content = add_extractors_after_get(content, '/node/add/newsletter-articles-457', 'newsletter')
content = replace_param(content, '/node/add/newsletter-articles-482', 'title',
    'OSHO Meditation and the Art of Awareness',
    'OSHO Meditation and the Art of Awareness ${__threadNum} ${__time(yyyyMMddHHmmss)}')
content = replace_param(content, '/node/add/newsletter-articles-482', 'form_build_id',
    'form-JYyZIvXjWjZudyzI4oFL1LZl07PZo_gOYZlXoasAdw0',
    '${newsletter_form_build_id}')
content = replace_param(content, '/node/add/newsletter-articles-482', 'form_token',
    'v61llag2XTG4xilZslqnibUBtQVAoujwbmbAIVm1PsU',
    '${newsletter_form_token}')

if content == original:
    print('\nERROR: No changes were made!')
else:
    with open(JMX, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'\nJMX saved successfully.')
