$f = 'D:\Bina_Working\Automation\JMeter-Scripts\jmeter-scripts\osho-performance\jmeter\osho-performance.jmx'
$c = Get-Content $f -Raw -Encoding UTF8

# The new BeanShell script with proper XML entities
# && becomes &amp;&amp;  |  < becomes &lt;  |  > becomes &gt;  |  " becomes &quot;
$newScript = 'String mode = props.get("CONCURRENCY_MODE");
if (mode == null || mode.equals("")) mode = "GLOBAL";
String stdStr = props.get("STANDARD_CONCURRENT_USERS");
int std = (stdStr != null &amp;&amp; !stdStr.equals("")) ? Integer.parseInt(stdStr.trim()) : 5;
String[] keys = {"LOGIN_USERS","SIGNUP_USERS","FORGOT_PASSWORD_USERS","SOCIAL_SIGNUP_USERS","POST_LOGIN_USERS"};
String[] effKeys = {"EFF_LOGIN_USERS","EFF_SIGNUP_USERS","EFF_FORGOT_PASSWORD_USERS","EFF_SOCIAL_SIGNUP_USERS","EFF_POST_LOGIN_USERS"};
int[] defaults = {5,5,5,0,5};
for (int i = 0; i &lt; keys.length; i++) {
    int val;
    if (mode.equals("GLOBAL")) { val = std; }
    else { String v = props.get(keys[i]); val = (v != null &amp;&amp; !v.equals("")) ? Integer.parseInt(v.trim()) : defaults[i]; }
    props.put(effKeys[i], String.valueOf(val));
    log.info(effKeys[i] + "=" + val);
}
log.info("=== OSHO Concurrency Mode: " + mode + " ===");'

# Use regex to replace the script content between the script tags in the SETUP sampler
# Match the script tag content for the SETUP sampler specifically
$pattern = '(?s)(JSR223Sampler[^>]*>.*?SETUP - Resolve Effective User Counts.*?<stringProp name="script">)(.*?)(</stringProp>)'
$replacement = '${1}' + "`n" + $newScript + "`n          " + '${3}'

if ($c -match $pattern) {
    $c = [regex]::Replace($c, $pattern, $replacement, [System.Text.RegularExpressions.RegexOptions]::Singleline)
    [System.IO.File]::WriteAllText($f, $c, [System.Text.Encoding]::UTF8)
    Write-Host "SUCCESS: SETUP script replaced with XML-safe BeanShell"
} else {
    Write-Host "PATTERN NOT MATCHED"
}
