$f = 'D:\Bina_Working\Automation\JMeter-Scripts\jmeter-scripts\osho-performance\jmeter\osho-performance.jmx'
$c = [System.IO.File]::ReadAllText($f)

# Find the start of Menu Access controller
$markerText = 'testname="Menu Access based on role"/>'
$startIdx = $c.IndexOf($markerText)
if ($startIdx -lt 0) { Write-Host "ERROR: marker not found"; exit 1 }
Write-Host ("Menu Access starts at char: " + $startIdx)

# Split: before and from the controller
$before = $c.Substring(0, $startIdx)
$section = $c.Substring($startIdx)

# Count replacements before making them
$count1 = ([regex]::Matches($section, '<stringProp name="HTTPSampler\.domain">staging\.osho\.com</stringProp>')).Count
$count2 = ([regex]::Matches($section, 'https://staging\.osho\.com')).Count
Write-Host ("HTTPSampler.domain replacements: $count1")
Write-Host ("https://staging.osho.com replacements: $count2")

# Replace HTTPSampler.domain hardcoded value
$section = $section.Replace(
    '<stringProp name="HTTPSampler.domain">staging.osho.com</stringProp>',
    '<stringProp name="HTTPSampler.domain">${STAGING_HOST}</stringProp>'
)

# Replace https://staging.osho.com in header values and argument values
$section = $section.Replace('https://staging.osho.com', 'https://${STAGING_HOST}')

# Verify counts after
$after1 = ([regex]::Matches($section, '<stringProp name="HTTPSampler\.domain">staging\.osho\.com</stringProp>')).Count
$after2 = ([regex]::Matches($section, 'https://staging\.osho\.com')).Count
Write-Host ("Remaining HTTPSampler.domain hardcoded: $after1")
Write-Host ("Remaining https://staging.osho.com: $after2")

# Write back
$newContent = $before + $section
[System.IO.File]::WriteAllText($f, $newContent, [System.Text.Encoding]::UTF8)
Write-Host "Done"

# Validate XML
try {
    [xml]$newContent | Out-Null
    Write-Host "XML valid"
} catch {
    Write-Host ("XML ERROR: " + $_.Exception.Message)
}
