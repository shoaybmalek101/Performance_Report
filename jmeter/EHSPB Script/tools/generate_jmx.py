#!/usr/bin/env python3
"""
Generates EHSPlanBuilder_Performance_Test.jmx for Apache JMeter 5.6.3+.

Every request, payload and correlation below was captured from the live
staging application (stage.ehsplanbuilder.blr.com) on 2026-12-07.
"""
import os
from xml.sax.saxutils import escape

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_FILE = os.path.join(OUT_DIR, "EHSPlanBuilder_Performance_Test.jmx")

API_HOST = "${API_HOST}"
UI_HOST = "${UI_HOST}"
UTIL_HOST = "${UTILITY_HOST}"

# --------------------------------------------------------------------------
# small XML helpers
# --------------------------------------------------------------------------
def q(v):
    return escape(str(v))


class Node:
    def __init__(self, xml, children=None):
        self.xml = xml
        self.children = children or []


def render(nodes, depth=0):
    pad = "  " * depth
    out = []
    for n in nodes:
        if isinstance(n, str):
            n = Node(n)
        out.append(pad + n.xml)
        out.append(pad + "<hashTree>")
        out.extend(render(n.children, depth + 1))
        out.append(pad + "</hashTree>")
    return out


def header_manager(name, headers):
    items = "".join(
        '\n            <elementProp name="" elementType="Header">'
        f'\n              <stringProp name="Header.name">{q(k)}</stringProp>'
        f'\n              <stringProp name="Header.value">{q(v)}</stringProp>'
        "\n            </elementProp>"
        for k, v in headers
    )
    return (
        f'<HeaderManager guiclass="HeaderPanel" testclass="HeaderManager" '
        f'testname="{q(name)}" enabled="true">'
        f'\n          <collectionProp name="HeaderManager.headers">{items}'
        "\n          </collectionProp>"
        "\n        </HeaderManager>"
    )


JSON_HEADERS = [("Content-Type", "application/json")]
AUTH_JSON_HEADERS = [("Content-Type", "application/json"),
                     ("Authorization", "Bearer ${authToken}")]

GLOBAL_HEADERS = [
    ("Accept", "application/json, text/plain, */*"),
    ("Accept-Language", "en-US"),
    ("Origin", "${ORIGIN}"),
    ("Referer", "${ORIGIN}/"),
    ("User-Agent", "${USER_AGENT}"),
]


def code_assert(desc="HTTP 200"):
    return (
        '<ResponseAssertion guiclass="AssertionGui" testclass="ResponseAssertion" '
        f'testname="Assert {desc}" enabled="true">'
        '\n          <collectionProp name="Asserion.test_strings">'
        '\n            <stringProp name="49586">200</stringProp>'
        "\n          </collectionProp>"
        '\n          <stringProp name="Assertion.custom_message">Expected HTTP 200</stringProp>'
        '\n          <stringProp name="Assertion.test_field">Assertion.response_code</stringProp>'
        '\n          <boolProp name="Assertion.assume_success">false</boolProp>'
        '\n          <intProp name="Assertion.test_type">8</intProp>'
        "\n        </ResponseAssertion>"
    )


def substring_assert(desc, text):
    return (
        '<ResponseAssertion guiclass="AssertionGui" testclass="ResponseAssertion" '
        f'testname="Assert {desc}" enabled="true">'
        '\n          <collectionProp name="Asserion.test_strings">'
        f'\n            <stringProp name="12345">{q(text)}</stringProp>'
        "\n          </collectionProp>"
        f'\n          <stringProp name="Assertion.custom_message">Missing expected text: {q(text)}</stringProp>'
        '\n          <stringProp name="Assertion.test_field">Assertion.response_data</stringProp>'
        '\n          <boolProp name="Assertion.assume_success">false</boolProp>'
        '\n          <intProp name="Assertion.test_type">16</intProp>'
        "\n        </ResponseAssertion>"
    )


def json_assert(desc, path, expected=None):
    if expected is None:
        validation = "false"
        expected_value = ""
    else:
        validation = "true"
        expected_value = q(expected)
    return (
        '<JSONPathAssertion guiclass="JSONPathAssertionGui" testclass="JSONPathAssertion" '
        f'testname="{q(desc)}" enabled="true">'
        f'\n          <stringProp name="JSON_PATH">{q(path)}</stringProp>'
        f'\n          <stringProp name="EXPECTED_VALUE">{expected_value}</stringProp>'
        f'\n          <boolProp name="JSONVALIDATION">{validation}</boolProp>'
        '\n          <boolProp name="EXPECT_NULL">false</boolProp>'
        '\n          <boolProp name="INVERT">false</boolProp>'
        '\n          <boolProp name="ISREGEX">false</boolProp>'
        "\n        </JSONPathAssertion>"
    )


def duration_assert(ms, desc=None):
    desc = desc or f"Duration <= {ms} ms"
    return (
        '<DurationAssertion guiclass="DurationAssertionGui" testclass="DurationAssertion" '
        f'testname="{q(desc)}" enabled="true">'
        f'\n          <stringProp name="DurationAssertion.duration">{ms}</stringProp>'
        "\n        </DurationAssertion>"
    )


def json_extractor(desc, ref, path, default=""):
    return (
        '<JSONPostProcessor guiclass="JSONPostProcessorGui" testclass="JSONPostProcessor" '
        f'testname="Extract {q(desc)}" enabled="true">'
        f'\n          <stringProp name="JSONPostProcessor.referenceNames">{ref}</stringProp>'
        f'\n          <stringProp name="JSONPostProcessor.jsonPathExprs">{q(path)}</stringProp>'
        '\n          <stringProp name="JSONPostProcessor.match_numbers">1</stringProp>'
        f'\n          <stringProp name="JSONPostProcessor.defaultValues">{q(default)}</stringProp>'
        "\n        </JSONPostProcessor>"
    )


def regex_extractor(desc, ref, regex, default=""):
    return (
        '<RegexExtractor guiclass="RegexExtractorGui" testclass="RegexExtractor" '
        f'testname="Extract {q(desc)}" enabled="true">'
        '\n          <stringProp name="RegexExtractor.useHeaders">false</stringProp>'
        f'\n          <stringProp name="RegexExtractor.refname">{ref}</stringProp>'
        f'\n          <stringProp name="RegexExtractor.regex">{q(regex)}</stringProp>'
        '\n          <stringProp name="RegexExtractor.template">$1$</stringProp>'
        f'\n          <stringProp name="RegexExtractor.default">{q(default)}</stringProp>'
        '\n          <stringProp name="RegexExtractor.match_number">1</stringProp>'
        "\n        </RegexExtractor>"
    )


def jsr223_pre(name, script):
    return (
        '<JSR223PreProcessor guiclass="TestBeanGUI" testclass="JSR223PreProcessor" '
        f'testname="{q(name)}" enabled="true">'
        '\n          <stringProp name="cacheKey">true</stringProp>'
        '\n          <stringProp name="filename"></stringProp>'
        '\n          <stringProp name="parameters"></stringProp>'
        f'\n          <stringProp name="script">{q(script)}</stringProp>'
        '\n          <stringProp name="scriptLanguage">groovy</stringProp>'
        "\n        </JSR223PreProcessor>"
    )


def sampler(name, method, path, domain=API_HOST, body=None, multipart=False,
            children=None, comment=None, follow_redirects="true"):
    if multipart:
        arg = (
            '\n            <elementProp name="userSessionToken" elementType="HTTPArgument">'
            '\n              <boolProp name="HTTPArgument.always_encode">false</boolProp>'
            '\n              <stringProp name="Argument.value">${userSessionToken}</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n              <boolProp name="HTTPArgument.use_equals">true</boolProp>'
            '\n              <stringProp name="Argument.name">userSessionToken</stringProp>'
            "\n            </elementProp>"
        )
        args_xml = arg
        do_multipart = "true"
    elif body is None:
        args_xml = ""
        do_multipart = "false"
    else:
        args_xml = (
            '\n            <elementProp name="" elementType="HTTPArgument">'
            '\n              <boolProp name="HTTPArgument.always_encode">false</boolProp>'
            f'\n              <stringProp name="Argument.value">{q(body)}</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            "\n            </elementProp>"
        )
        do_multipart = "false"

    comment_xml = f'\n        <stringProp name="TestPlan.comments">{q(comment)}</stringProp>' if comment else ""
    xml = (
        f'<HTTPSamplerProxy guiclass="HttpTestSampleGui" testclass="HTTPSamplerProxy" '
        f'testname="{q(name)}" enabled="true">{comment_xml}'
        '\n        <elementProp name="HTTPsampler.Arguments" elementType="Arguments" '
        'guiclass="HTTPArgumentsPanel" testclass="Arguments" testname="User Defined Variables" enabled="true">'
        f'\n          <collectionProp name="Arguments.arguments">{args_xml}'
        "\n          </collectionProp>"
        "\n        </elementProp>"
        f'\n        <stringProp name="HTTPSampler.domain">{q(domain)}</stringProp>'
        '\n        <stringProp name="HTTPSampler.port"></stringProp>'
        '\n        <stringProp name="HTTPSampler.protocol">https</stringProp>'
        '\n        <stringProp name="HTTPSampler.contentEncoding">UTF-8</stringProp>'
        f'\n        <stringProp name="HTTPSampler.path">{q(path)}</stringProp>'
        f'\n        <stringProp name="HTTPSampler.method">{method}</stringProp>'
        f'\n        <boolProp name="HTTPSampler.follow_redirects">{follow_redirects}</boolProp>'
        '\n        <boolProp name="HTTPSampler.auto_redirects">false</boolProp>'
        '\n        <boolProp name="HTTPSampler.use_keepalive">true</boolProp>'
        f'\n        <boolProp name="HTTPSampler.DO_MULTIPART_POST">{do_multipart}</boolProp>'
        '\n        <stringProp name="HTTPSampler.embedded_url_re"></stringProp>'
        '\n        <stringProp name="HTTPSampler.connect_timeout"></stringProp>'
        '\n        <stringProp name="HTTPSampler.response_timeout"></stringProp>'
        "\n      </HTTPSamplerProxy>"
    )
    return Node(xml, children or [])


def transaction(name, children, comment=None):
    comment_xml = f'\n        <stringProp name="TestPlan.comments">{q(comment)}</stringProp>' if comment else ""
    xml = (
        f'<TransactionController guiclass="TransactionControllerGui" testclass="TransactionController" '
        f'testname="{q(name)}" enabled="true">{comment_xml}'
        '\n        <boolProp name="TransactionController.includeTimers">false</boolProp>'
        '\n        <boolProp name="TransactionController.parent">false</boolProp>'
        "\n      </TransactionController>"
    )
    return Node(xml, children)


def if_controller(name, condition, children):
    xml = (
        f'<IfController guiclass="IfControllerPanel" testclass="IfController" '
        f'testname="{q(name)}" enabled="true">'
        f'\n        <stringProp name="IfController.condition">{q(condition)}</stringProp>'
        '\n        <boolProp name="IfController.evaluateAll">false</boolProp>'
        '\n        <boolProp name="IfController.useExpression">true</boolProp>'
        "\n      </IfController>"
    )
    return Node(xml, children)


def throughput_controller(name, percent_expr, children):
    xml = (
        f'<ThroughputController guiclass="ThroughputControllerGui" testclass="ThroughputController" '
        f'testname="{q(name)}" enabled="true">'
        '\n        <intProp name="ThroughputController.style">1</intProp>'
        '\n        <boolProp name="ThroughputController.perThread">false</boolProp>'
        '\n        <intProp name="ThroughputController.maxThroughput">1</intProp>'
        f'\n        <stringProp name="ThroughputController.percentThroughput">{q(percent_expr)}</stringProp>'
        "\n      </ThroughputController>"
    )
    return Node(xml, children)


# --------------------------------------------------------------------------
# request bodies (captured verbatim from the staging app)
# --------------------------------------------------------------------------
BODY_LOGIN = ('{"Email":"${username}","Password":"${__P(password)}",'
              '"SessionId":"","IPAddress":""}')

BODY_VALIDATE_USER = (
    '{"userId":0,"userName":"${username}","password":"${__P(password)}",'
    '"email":"${email}","BLRUserId":${blrUserId},"firstName":"${firstName}",'
    '"lastName":"${lastName}","companyName":"${companyName}",'
    '"BLRCustomerId":${blrCustomerId},"BLRParentUserId":0,'
    '"loginSession":"${loginSession}"}'
)

BODY_LOGIN_ACTIVITY = (
    '{"userId":${userId},"userName":"${username}","ipaddress":"",'
    '"loginSession":"${loginSession}","browser":"${BROWSER}",'
    '"lastLoginBy":0,"adminUserid":0,"enterpriseuserid":0,"loginStatus":"Success"}'
)

BODY_PLANS_BASE = (
    '{"isViewShared":false,"pageNumber":"1","pageSize":"20","keywordFilter":"null",'
    '"fromCreateDateFilter":"null","toCreateDateFilter":"null","toModifiedDateFilter":"null",'
    '"fromModifiedDateFilter":"null","toFinalizedDateFilter":"null","fromFinalizedDateFilter":"null",'
    '"isCustomized":"null","isUpdatesAvailable":"null","isOnlySafetyRelated":"null",'
    '"isOnlyEnviroRelated":"null","isOnlyMixedRelated":"null","isAllClients":"null",'
    '"companyCodeFilter":"","clientNameFilter":"","clientTypeFilter":"","createdByFilter":"",'
    '"loginUser":"${userId}","sortColumn":"","sortDirection":""}'
)

BODY_PLANS_SEARCH = BODY_PLANS_BASE.replace('"keywordFilter":"null"',
                                            '"keywordFilter":"${planKeyword}"')

BODY_DOCS_BASE = (
    '{"pageIndex":"1","pageSize":"20","keywordFilter":"null","fromDateFilter":"null",'
    '"toDateFilter":"null","docTypeFilter":"null","typeFilter":"null","charFilter":"null",'
    '"onlyRecommededFilter":false,"onlyCustomizedFilter":false,"onlyNewFilter":false,'
    '"updatesAvailableFilter":false,"userId":${userId},"isViewShared":false,'
    '"AllDocumentsFilter":false,"hidePlanStates":"null","sortColumn":"ModifiedDate",'
    '"sortDirection":"DESC"}'
)

BODY_DOCS_SEARCH = (BODY_DOCS_BASE
                    .replace('"keywordFilter":"null"', '"keywordFilter":"${searchKeyword}"')
                    .replace('"charFilter":"null"', '"charFilter":"All"'))

BODY_DOC_FILTER_STRING = ('{"userId":${userId},"isViewShared":false,'
                          '"AllDocumentsFilter":false}')

BODY_DOC_LOG = (
    '{"isViewShared":false,"pageNumber":1,"pageSize":20,"whereCondition":"null",'
    '"orderBy":"ModifiedDate DESC","userDocumentID":"${encryUserDocumentId}",'
    '"flag":"${docFlag}","loginUser":${userId}}'
)

BODY_DOC_USED_IN_PLAN = (
    '{"isViewShared":false,"pageNumber":20,"pageSize":20,'
    '"SortColumn":"ModifiedDate,CreatedDate","SortDirection":"DESC",'
    '"userDocumentID":"${encryUserDocumentId}","flag":"${docFlag}",'
    '"loginUser":${userId}}'
)

BODY_PLAN_DOCS = (
    '{"isViewShared":false,"pageNumber":"1","pageSize":"20","planID":"${encryPlanId}",'
    '"keywordFilter":"null","fromDateFilter":"null","toDateFilter":"null",'
    '"docTypeFilter":"null","typeFilter":"null","charFilter":"null",'
    '"onlyRecommededFilter":"false","onlyCustomizedFilter":"false","onlyNewFilter":"false",'
    '"updatesAvailableFilter":"false","loginUser":${userId},"hidePlanStates":"null",'
    '"sortColumn":"ModifiedDate","sortDirection":"DESC"}'
)

BODY_PLAN_DOCS_LINKED = (
    '{"isViewShared":false,"pageNumber":"1","pageSize":"20","planID":"${encryPlanId}",'
    '"keywordFilter":"null","fromDateFilter":"null","toDateFilter":"null",'
    '"docTypeFilter":"null","typeFilter":"null","charFilter":"null",'
    '"onlyRecommededFilter":"false","onlyCustomizedFilter":"false","onlyNewFilter":"false",'
    '"updatesAvailableFilter":"false","loginUser":${userId},'
    '"SortColumn":"ModifiedDate","SortDirection":"DESC"}'
)

LOGIN_SESSION_SCRIPT = """def chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
def rnd = new java.util.Random()
def sb = new StringBuilder()
5.times { sb.append(chars.charAt(rnd.nextInt(chars.length()))) }
vars.put('loginSession', sb.toString())
log.debug('Generated loginSession=' + vars.get('loginSession'))"""

SETUP_SCRIPT = """def scenario = props.getProperty('scenario', 'smoke')
def presets = [smoke:[1,1,60], load:[50,300,600], stress:[100,600,900], highload:[250,900,1800], endurance:[100,900,28800]]
if (!presets.containsKey(scenario)) {
    log.error('Unknown scenario ' + scenario + ' - falling back to smoke')
    scenario = 'smoke'
}
def p = presets[scenario]
if (!props.containsKey('threads')) { props.put('threads', String.valueOf(p[0])) }
if (!props.containsKey('rampup')) { props.put('rampup', String.valueOf(p[1])) }
if (!props.containsKey('duration')) { props.put('duration', String.valueOf(p[2])) }
if (!props.getProperty('password')) {
    def envPwd = System.getenv('EHS_PASSWORD')
    if (envPwd) { props.put('password', envPwd) }
}
if (!props.getProperty('password')) {
    log.error('EHS_PASSWORD is not set. Export EHS_PASSWORD or pass -Jpassword=...')
    throw new IllegalStateException('EHS_PASSWORD is not set')
}
props.put('scenario.effective', scenario)
log.info('EHS Plan Builder perf run: scenario=' + scenario + ' threads=' + props.getProperty('threads') + ' rampup=' + props.getProperty('rampup') + ' duration=' + props.getProperty('duration'))"""

TEARDOWN_SCRIPT = """log.info('EHS Plan Builder performance run finished. scenario=' + props.getProperty('scenario.effective', 'unknown'))"""

# --------------------------------------------------------------------------
# transaction definitions
# --------------------------------------------------------------------------
TX = []

# TX 00 - optional SPA shell
TX.append(if_controller(
    "If - include SPA shell",
    "${__P(include.shell,false)}",
    [transaction("00 - Application Shell", [
        header_manager("Shell headers", [("Accept", "text/html,application/xhtml+xml")]),
        sampler("GET / (SPA shell)", "GET", "/", domain=UI_HOST,
                comment="Optional: loads index.html + 4.9 MB main.js. Off by default "
                        "(-Jinclude.shell=true) because it dominates response time."),
    ])]
))

# TX 01 - login
TX.append(transaction("01 - Login", [
    header_manager("Login headers", JSON_HEADERS),
    sampler(
        "POST /api/BLRAuth/GetBLRAuth", "POST", "/api/BLRAuth/GetBLRAuth",
        body=BODY_LOGIN,
        comment="Credential exchange. SessionId is intentionally empty: the SSO "
                "redirect normally supplies an ssoSessionId, but the API accepts an "
                "empty value for direct (non-SSO) authentication. Verified live.",
        children=[
            jsr223_pre("Generate loginSession", LOGIN_SESSION_SCRIPT),
            json_extractor("BLR user id", "blrUserId", "$.userModel.id", "0"),
            json_extractor("BLR customer id", "blrCustomerId", "$.userModel.blrCustomerId", "0"),
            json_extractor("subscription id", "subId", "$.userModel.subscriptionID", "3"),
            json_extractor("subscription start", "subStartDate", "$.userModel.subStartDate", "2019-10-08"),
            json_extractor("subscription end", "subEndDate", "$.userModel.subEndDate", "2029-09-30"),
            json_extractor("email", "email", "$.userModel.email", "manish@aceinfoway.com"),
            json_extractor("first name", "firstName", "$.userModel.firstName", "MANISH"),
            json_extractor("last name", "lastName", "$.userModel.lastName", "VARSANI"),
            json_extractor("company name", "companyName", "$.userModel.companyName", "ACE INFOWAY"),
            code_assert(),
            json_assert("Login status is Success", "$.status", "Success"),
            json_assert("User id present", "$.userModel.id"),
            duration_assert(8000),
        ]),
    sampler(
        "POST /api/UserMaster/GetUserMasterFindByBLRUserID", "POST",
        "/api/UserMaster/GetUserMasterFindByBLRUserID/",
        body=BODY_VALIDATE_USER,
        comment="Resolves the Plan Builder user and issues the userSessionToken.",
        children=[
            json_extractor("Plan Builder user id", "userId", "$.userMaster[0].userId", "16"),
            json_extractor("user session token", "userSessionToken", "$.sessionToken", ""),
            json_extractor("user type", "userType", "$.userMaster[0].userType", "33"),
            code_assert(),
            json_assert("User lookup status is Success", "$.status", "Success"),
            json_assert("userSessionToken present", "$.sessionToken"),
            duration_assert(8000),
        ]),
]))

# TX 02 - JWT
TX.append(transaction("02 - Session Token (JWT)", [
    header_manager("JWT headers", []),
    sampler(
        "POST /api/CompanyInformation/Authentication", "POST",
        "/api/CompanyInformation/Authentication",
        multipart=True,
        comment="multipart/form-data with userSessionToken. Returns the JWT used as "
                "Authorization: Bearer for every subsequent call (expires in 120 min).",
        children=[
            json_extractor("JWT bearer token", "authToken", "$.tokenDetail.token", ""),
            json_extractor("token status", "tokenStatus", "$.tokenDetail.status", ""),
            regex_extractor("token expiry (minutes)", "tokenExpiry", '"tokenExpiry":(\\d+)', "120"),
            code_assert(),
            json_assert("Token is Authorized", "$.tokenDetail.status", "Authorized"),
            json_assert("JWT present", "$.tokenDetail.token"),
            duration_assert(8000),
        ]),
]))

# TX 03 - session bootstrap
TX.append(transaction("03 - Session Bootstrap", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler(
        "POST /api/UserMaster/AddUserSubscriptionDetails", "POST",
        "/api/UserMaster/AddUserSubscriptionDetails/${blrUserId}/${subId}/${subStartDate}/${subEndDate}",
        body="${blrUserId}/${subId}/${subStartDate}/${subEndDate}",
        comment="Raw path values repeated in the body, exactly as the SPA sends them.",
        children=[
            code_assert(),
            json_assert("Subscription call Success", "$.status", "Success"),
            duration_assert(8000),
        ]),
    sampler(
        "POST /api/UserMaster/AddLoginActivity", "POST",
        "/api/UserMaster/AddLoginActivity",
        body=BODY_LOGIN_ACTIVITY,
        children=[
            code_assert(),
            json_assert("Login activity Success", "$.status", "Success"),
            duration_assert(8000),
        ]),
    sampler(
        "GET /api/UserMaster/GetUserMasterFindByUserID", "GET",
        "/api/UserMaster/GetUserMasterFindByUserID/${userId}",
        comment="Current user profile used by the header and dashboard.",
        children=[
            code_assert(),
            json_assert("Profile lookup Success", "$.status", "Success"),
            json_assert("Profile user id matches", "$.userMaster[0].userId", "${userId}"),
            duration_assert(8000),
        ]),
]))

# TX 04 - dashboard
TX.append(transaction("04 - Dashboard", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/PlanDocument/GetPlanDocumentStatisticsCount", "GET",
            "/api/PlanDocument/GetPlanDocumentStatisticsCount/${userId}/false",
            children=[
                code_assert(),
                json_assert("Statistics Success", "$.status", "Success"),
                json_assert("planDocumentStatistics present", "$.planDocumentStatistics"),
                duration_assert(8000),
            ]),
    sampler("GET /api/UserDocument/GetRecentDocumentUpdateFindByUserID", "GET",
            "/api/UserDocument/GetRecentDocumentUpdateFindByUserID/${userId}/false",
            children=[
                code_assert(),
                json_assert("Recent document updates Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
    sampler("GET /api/Plan/GetRecentPlanFindByUserID", "GET",
            "/api/Plan/GetRecentPlanFindByUserID/${userId}/false",
            children=[
                code_assert(),
                json_assert("Recent plans Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
]))

# TX 05 - my plans
TX.append(transaction("05 - My Company / Custom Plans", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/UserMaster/CheckIsAssosiateUser", "GET",
            "/api/UserMaster/CheckIsAssosiateUser?userId=${userId}",
            children=[
                code_assert(),
                json_assert("Associate check Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
    sampler("GET /api/Plan/GetUniqueMetadataClientType", "GET",
            "/api/Plan/GetUniqueMetadataClientType",
            children=[
                code_assert(),
                json_assert("Client types Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
    sampler("POST /api/Plan/GetPlanWithPages", "POST", "/api/Plan/GetPlanWithPages",
            body=BODY_PLANS_BASE,
            comment="Plan list. Extracts the first plan for the plan-detail journey.",
            children=[
                json_extractor("plan id", "planId", "$.plan[0].planId", "${PLAN_FALLBACK_ID}"),
                json_extractor("encrypted plan id", "encryPlanId", "$.plan[0].encryPlanId",
                               "${PLAN_FALLBACK_ENC}"),
                code_assert(),
                json_assert("Plan list Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
]))

# TX 06 - documents library
TX.append(transaction("06 - Documents Library", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/Documents/GetLookupData/HideStatePlan", "GET",
            "/api/Documents/GetLookupData/HideStatePlan",
            children=[code_assert(), json_assert("Lookup Success", "$.status", "Success")]),
    sampler("GET /api/Documents/GetLookupData/DocumentType", "GET",
            "/api/Documents/GetLookupData/DocumentType",
            children=[code_assert(), json_assert("Document types Success", "$.status", "Success")]),
    sampler("GET /api/Documents/GetClientSideTypeWithBothOption", "GET",
            "/api/Documents/GetClientSideTypeWithBothOption/Type/${userId}/true",
            children=[code_assert(), json_assert("Client side types Success", "$.status", "Success")]),
    sampler("POST /api/Documents/GetDocumentFilterCombinedString", "POST",
            "/api/Documents/GetDocumentFilterCombinedString",
            body=BODY_DOC_FILTER_STRING,
            children=[code_assert(), json_assert("Filter string Success", "$.status", "Success")]),
    sampler("POST /api/Documents/GetDocuments", "POST", "/api/Documents/GetDocuments",
            body=BODY_DOCS_BASE,
            comment="Document library page 1. Extracts a document + flag for the "
                    "view/download journey.",
            children=[
                json_extractor("encrypted document id", "encryUserDocumentId",
                               "$.lookup[0].encryUserDocumentId", "${DOC_FALLBACK_ID}"),
                json_extractor("document flag", "docFlag", "$.lookup[0].flag",
                               "${DOC_FALLBACK_FLAG}"),
                json_extractor("document id", "userDocumentId", "$.lookup[0].userDocumentId", "318"),
                code_assert(),
                json_assert("Document list Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
]))

# TX 07 - document view
TX.append(transaction("07 - Document View / Manage", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("POST /api/Documents/GetDocumentsLog", "POST", "/api/Documents/GetDocumentsLog",
            body=BODY_DOC_LOG,
            comment="Returns status=Failure by design even on success (verified live), "
                    "so only HTTP 200 + payload presence is asserted.",
            children=[
                code_assert(),
                json_assert("documentLogs present", "$.documentLogs"),
                duration_assert(8000),
            ]),
    sampler("GET /api/Documents/GetUserDocumentFindByUserDocumentId", "GET",
            "/api/Documents/GetUserDocumentFindByUserDocumentId/${encryUserDocumentId}/${docFlag}/${userId}",
            children=[
                code_assert(),
                json_assert("Document detail Success", "$.status", "Success"),
                json_assert("userDocument present", "$.userDocument"),
                duration_assert(8000),
            ]),
    sampler("GET /api/Documents/UserPreference", "GET",
            "/api/Documents/UserPreference/${userId}",
            children=[code_assert(), json_assert("User preference Success", "$.status", "Success")]),
    sampler("POST /api/Documents/GetDocumentsUsedinPlan", "POST",
            "/api/Documents/GetDocumentsUsedinPlan",
            body=BODY_DOC_USED_IN_PLAN,
            children=[code_assert(), json_assert("Used-in-plan Success", "$.status", "Success")]),
    sampler("GET /api/Documents/getTopicForDocumentEdit", "GET",
            "/api/Documents/getTopicForDocumentEdit/${encryUserDocumentId}/0/${docFlag}",
            children=[
                code_assert(),
                json_assert("Topic master Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
]))

# TX 08 - document download (optional, weighted)
TX.append(if_controller(
    "If - include document download",
    "${__P(include.download,false)}",
    [throughput_controller(
        "Download sampling (percent of iterations)",
        "20",
        [transaction("08 - Document Download (PDF)", [
            sampler(
                "POST CreateSingleDocument (PDF)", "POST",
                "/api/GenerateDocument/CreateSingleDocument?PlanDocumentId=${encryUserDocumentId}"
                "&Flag=${docFlag}&UserID=${userId}&Token=${authToken}&isPdf=true",
                domain=UTIL_HOST,
                comment="Binary PDF stream from the SpireDoc utility service. Heavy: "
                        "disabled by default, enable with -Jinclude.download=true.",
                children=[
                    code_assert(),
                    duration_assert(60000),
                ]),
        ])],
    )],
))

# TX 09 - document updates
TX.append(transaction("09 - Document Updates", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/Plan/GetDocumentUpdateList", "GET",
            "/api/Plan/GetDocumentUpdateList/1/5/null/ModifiedDate%20DESC/${userId}/false",
            children=[
                code_assert(),
                json_assert("Document updates Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
]))

# TX 10 - preferences
TX.append(transaction("10 - Preferences", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/CompanyInformation/GetCompanyInformationFindByUserId", "GET",
            "/api/CompanyInformation/GetCompanyInformationFindByUserId/${userId}",
            children=[code_assert(), json_assert("Company info Success", "$.status", "Success")]),
    sampler("GET /api/UserLocation/GetUserLocation", "GET",
            "/api/UserLocation/GetUserLocation/${userId}/false",
            children=[code_assert(), json_assert("Locations Success", "$.status", "Success")]),
    sampler("GET /api/QuestionMaster/GetQuestionMaster", "GET",
            "/api/QuestionMaster/GetQuestionMaster/null/1/${userId}/false",
            children=[code_assert(), json_assert("Questions Success", "$.status", "Success")]),
    sampler("GET /api/InductryMaster/GetInductryMaster", "GET",
            "/api/InductryMaster/GetInductryMaster",
            children=[code_assert(), json_assert("Industries Success", "$.status", "Success")]),
    sampler("GET /api/HazardMaster/GetHazardMasterFindByUserID", "GET",
            "/api/HazardMaster/GetHazardMasterFindByUserID/${userId}/0",
            children=[code_assert(), json_assert("Hazards Success", "$.status", "Success")]),
]))

# TX 11 - reviewers
TX.append(transaction("11 - Manage Reviewers / Approvers", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/UserMaster/GetUserMasterFindByParentUserId", "GET",
            "/api/UserMaster/GetUserMasterFindByParentUserId/1/20/null/CreatedDate%20DESC/${userId}",
            children=[
                code_assert(),
                json_assert("Reviewers Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
]))

# TX 12 - my account
TX.append(transaction("12 - My Account", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/UserMasterAdmin/GetEnterprisedetailsid", "GET",
            "/api/UserMasterAdmin/GetEnterprisedetailsid/${userId}",
            children=[
                code_assert(),
                json_assert("Account details Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
]))

# TX 13 - plan detail
TX.append(transaction("13 - Plan Detail & Plan Documents", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/Plan/GetdecryptedID", "GET", "/api/Plan/GetdecryptedID/${encryPlanId}",
            comment="Resolves the encrypted plan id from the plan list into a numeric id.",
            children=[
                json_extractor("numeric plan id", "planIdNumeric", "$.id", "${PLAN_FALLBACK_ID}"),
                code_assert(),
                json_assert("Decrypt Success", "$.status", "Success"),
            ]),
    sampler("GET /api/Plan/GetPlanFindByID", "GET", "/api/Plan/GetPlanFindByID/${planIdNumeric}",
            children=[
                code_assert(),
                json_assert("Plan detail Success", "$.status", "Success"),
                json_assert("plan present", "$.plan"),
                duration_assert(8000),
            ]),
    sampler("GET /api/PlanLocation/GetPlanLocation", "GET",
            "/api/PlanLocation/GetPlanLocation/${userId}/${planIdNumeric}/false",
            children=[code_assert(), json_assert("Plan locations Success", "$.status", "Success")]),
    sampler("POST /api/PlanDocument/GetDocuments", "POST", "/api/PlanDocument/GetDocuments",
            body=BODY_PLAN_DOCS,
            children=[
                code_assert(),
                json_assert("Plan document catalogue Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
    sampler("POST /api/PlanDocument/GetPlanDocuments", "POST", "/api/PlanDocument/GetPlanDocuments",
            body=BODY_PLAN_DOCS_LINKED,
            children=[
                code_assert(),
                json_assert("Plan documents Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
]))

# TX 14 - search & filter
TX.append(transaction("14 - Search & Filter", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("POST /api/Plan/GetPlanWithPages (keyword)", "POST", "/api/Plan/GetPlanWithPages",
            body=BODY_PLANS_SEARCH,
            comment="Plan search: keywordFilter is a CSV-driven value.",
            children=[
                code_assert(),
                json_assert("Plan search Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
    sampler("POST /api/Documents/GetDocuments (keyword)", "POST", "/api/Documents/GetDocuments",
            body=BODY_DOCS_SEARCH,
            comment="Document search: keywordFilter + charFilter=All, as sent by the UI.",
            children=[
                code_assert(),
                json_assert("Document search Success", "$.status", "Success"),
                duration_assert(10000),
            ]),
]))

# TX 15 - logout
TX.append(transaction("15 - Logout", [
    header_manager("Authenticated headers", AUTH_JSON_HEADERS),
    sampler("GET /api/UserMasterAdmin/AddUserLogoutHistory", "GET",
            "/api/UserMasterAdmin/AddUserLogoutHistory/${userId}/${loginSession}/${userSessionToken}",
            comment="Verified live. The SPA itself redirects to accounts.blr.com on logout; "
                    "this is the API-level logout audit call.",
            children=[
                code_assert(),
                json_assert("Logout Success", "$.status", "Success"),
                duration_assert(8000),
            ]),
    Node(
        '<JSR223Sampler guiclass="TestBeanGUI" testclass="JSR223Sampler" '
        'testname="Clear session variables" enabled="true">'
        '\n        <stringProp name="cacheKey">true</stringProp>'
        '\n        <stringProp name="filename"></stringProp>'
        '\n        <stringProp name="parameters"></stringProp>'
        '\n        <stringProp name="script">vars.remove(\'authToken\')\nvars.remove(\'userSessionToken\')\n'
        'vars.remove(\'loginSession\')</stringProp>'
        '\n        <stringProp name="scriptLanguage">groovy</stringProp>'
        "\n      </JSR223Sampler>"
    ),
]))

# --------------------------------------------------------------------------
# thread groups / test plan scaffolding
# --------------------------------------------------------------------------
setup_tg = Node(
    '<SetupThreadGroup guiclass="SetupThreadGroupGui" testclass="SetupThreadGroup" '
    'testname="00 - Scenario Setup" enabled="true">'
    '\n      <stringProp name="ThreadGroup.on_sample_error">stoptest</stringProp>'
    '\n      <elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
    'guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller" enabled="true">'
    '\n        <boolProp name="LoopController.continue_forever">false</boolProp>'
    '\n        <stringProp name="LoopController.loops">1</stringProp>'
    '\n      </elementProp>'
    '\n      <stringProp name="ThreadGroup.num_threads">1</stringProp>'
    '\n      <stringProp name="ThreadGroup.ramp_time">1</stringProp>'
    '\n      <boolProp name="ThreadGroup.scheduler">false</boolProp>'
    '\n      <stringProp name="ThreadGroup.duration"></stringProp>'
    '\n      <stringProp name="ThreadGroup.delay"></stringProp>'
    "\n    </SetupThreadGroup>",
    [Node(
        '<JSR223Sampler guiclass="TestBeanGUI" testclass="JSR223Sampler" '
        'testname="Resolve scenario, threads, ramp-up, duration" enabled="true">'
        '\n        <stringProp name="cacheKey">true</stringProp>'
        '\n        <stringProp name="filename"></stringProp>'
        '\n        <stringProp name="parameters"></stringProp>'
        f'\n        <stringProp name="script">{q(SETUP_SCRIPT)}</stringProp>'
        '\n        <stringProp name="scriptLanguage">groovy</stringProp>'
        "\n      </JSR223Sampler>"
    )],
)

main_tg = Node(
    '<ThreadGroup guiclass="ThreadGroupGui" testclass="ThreadGroup" '
    'testname="01 - EHS Plan Builder User Journey" enabled="true">'
    '\n      <stringProp name="ThreadGroup.on_sample_error">continue</stringProp>'
    '\n      <elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
    'guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller" enabled="true">'
    '\n        <boolProp name="LoopController.continue_forever">true</boolProp>'
    '\n        <stringProp name="LoopController.loops">-1</stringProp>'
    '\n      </elementProp>'
    '\n      <stringProp name="ThreadGroup.num_threads">${__P(threads,1)}</stringProp>'
    '\n      <stringProp name="ThreadGroup.ramp_time">${__P(rampup,1)}</stringProp>'
    '\n      <boolProp name="ThreadGroup.scheduler">true</boolProp>'
    '\n      <stringProp name="ThreadGroup.duration">${__P(duration,60)}</stringProp>'
    '\n      <stringProp name="ThreadGroup.delay">0</stringProp>'
    '\n      <boolProp name="ThreadGroup.same_user_on_next_iteration">true</boolProp>'
    "\n    </ThreadGroup>",
    [
        Node(
            '<CSVDataSet guiclass="TestBeanGUI" testclass="CSVDataSet" '
            'testname="CSV Data Set - testdata.csv" enabled="true">'
            '\n        <stringProp name="filename">${__P(data.dir,.)}/testdata.csv</stringProp>'
            '\n        <stringProp name="fileEncoding">UTF-8</stringProp>'
            '\n        <stringProp name="variableNames">username,searchKeyword,planKeyword</stringProp>'
            '\n        <boolProp name="ignoreFirstLine">false</boolProp>'
            '\n        <stringProp name="delimiter">,</stringProp>'
            '\n        <boolProp name="quotedData">false</boolProp>'
            '\n        <boolProp name="recycle">true</boolProp>'
            '\n        <boolProp name="stopThread">false</boolProp>'
            '\n        <stringProp name="shareMode">shareMode.group</stringProp>'
            "\n      </CSVDataSet>"
        ),
        Node(
            '<ConfigTestElement guiclass="HttpDefaultsGui" testclass="ConfigTestElement" '
            'testname="HTTP Request Defaults" enabled="true">'
            '\n        <elementProp name="HTTPsampler.Arguments" elementType="Arguments" '
            'guiclass="HTTPArgumentsPanel" testclass="Arguments" testname="User Defined Variables" enabled="true">'
            '\n          <collectionProp name="Arguments.arguments"/>'
            '\n        </elementProp>'
            '\n        <stringProp name="HTTPSampler.domain"></stringProp>'
            '\n        <stringProp name="HTTPSampler.port"></stringProp>'
            '\n        <stringProp name="HTTPSampler.protocol">https</stringProp>'
            '\n        <stringProp name="HTTPSampler.contentEncoding">UTF-8</stringProp>'
            '\n        <stringProp name="HTTPSampler.path"></stringProp>'
            '\n        <stringProp name="HTTPSampler.concurrentPool">6</stringProp>'
            '\n        <stringProp name="HTTPSampler.connect_timeout"></stringProp>'
            '\n        <stringProp name="HTTPSampler.response_timeout"></stringProp>'
            "\n      </ConfigTestElement>"
        ),
        Node(
            '<CookieManager guiclass="CookiePanel" testclass="CookieManager" '
            'testname="HTTP Cookie Manager" enabled="true">'
            '\n        <collectionProp name="CookieManager.cookies"/>'
            '\n        <boolProp name="CookieManager.clearEachIteration">false</boolProp>'
            '\n        <boolProp name="CookieManager.controlledByThreadGroup">false</boolProp>'
            "\n      </CookieManager>"
        ),
        Node(
            '<CacheManager guiclass="CacheManagerGui" testclass="CacheManager" '
            'testname="HTTP Cache Manager" enabled="true">'
            '\n        <boolProp name="clearEachIteration">false</boolProp>'
            '\n        <boolProp name="useExpires">true</boolProp>'
            '\n        <boolProp name="CacheManager.controlledByThreadGroup">false</boolProp>'
            "\n      </CacheManager>"
        ),
        Node(header_manager("HTTP Header Manager", GLOBAL_HEADERS)),
        Node(
            '<UniformRandomTimer guiclass="UniformRandomTimerGui" testclass="UniformRandomTimer" '
            'testname="Think Time" enabled="true">'
            '\n        <stringProp name="ConstantTimer.delay">200</stringProp>'
            '\n        <stringProp name="RandomTimer.range">500</stringProp>'
            "\n      </UniformRandomTimer>"
        ),
    ] + TX,
)

teardown_tg = Node(
    '<PostThreadGroup guiclass="PostThreadGroupGui" testclass="PostThreadGroup" '
    'testname="99 - Teardown" enabled="true">'
    '\n      <stringProp name="ThreadGroup.on_sample_error">continue</stringProp>'
    '\n      <elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
    'guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller" enabled="true">'
    '\n        <boolProp name="LoopController.continue_forever">false</boolProp>'
    '\n        <stringProp name="LoopController.loops">1</stringProp>'
    '\n      </elementProp>'
    '\n      <stringProp name="ThreadGroup.num_threads">1</stringProp>'
    '\n      <stringProp name="ThreadGroup.ramp_time">1</stringProp>'
    '\n      <boolProp name="ThreadGroup.scheduler">false</boolProp>'
    '\n      <stringProp name="ThreadGroup.duration"></stringProp>'
    '\n      <stringProp name="ThreadGroup.delay"></stringProp>'
    "\n    </PostThreadGroup>",
    [Node(
        '<JSR223Sampler guiclass="TestBeanGUI" testclass="JSR223Sampler" '
        'testname="Log run summary" enabled="true">'
        '\n        <stringProp name="cacheKey">true</stringProp>'
        '\n        <stringProp name="filename"></stringProp>'
        '\n        <stringProp name="parameters"></stringProp>'
        f'\n        <stringProp name="script">{q(TEARDOWN_SCRIPT)}</stringProp>'
        '\n        <stringProp name="scriptLanguage">groovy</stringProp>'
        "\n      </JSR223Sampler>"
    )],
)

UDVS = [
    ("API_HOST", "${__P(api.host,stage.api.ehsplanbuilder.blr.com)}"),
    ("UI_HOST", "${__P(ui.host,stage.ehsplanbuilder.blr.com)}"),
    ("UTILITY_HOST", "${__P(utility.host,stage.utility.ehsplanbuilder.blr.com)}"),
    ("ORIGIN", "${__P(origin,https://stage.ehsplanbuilder.blr.com)}"),
    ("USER_AGENT", "${__P(user.agent,EHSPlanBuilder-PerfTest/1.0)}"),
    ("BROWSER", "${__P(browser,Chrome 152.0.7977.167)}"),
    ("DOC_FALLBACK_ID", "${__P(doc.fallback.id,MzE4)}"),
    ("DOC_FALLBACK_FLAG", "${__P(doc.fallback.flag,TQ==)}"),
    ("PLAN_FALLBACK_ID", "${__P(plan.fallback.id,2455)}"),
    ("PLAN_FALLBACK_ENC", "${__P(plan.fallback.enc,MjQ1NQ==)}"),
]

udv_items = "".join(
    '\n          <elementProp name="%s" elementType="Argument">'
    '\n            <stringProp name="Argument.name">%s</stringProp>'
    '\n            <stringProp name="Argument.value">%s</stringProp>'
    '\n            <stringProp name="Argument.metadata">=</stringProp>'
    "\n          </elementProp>" % (q(k), q(k), q(v))
    for k, v in UDVS
)

test_plan = Node(
    '<TestPlan guiclass="TestPlanGui" testclass="TestPlan" '
    'testname="EHS Plan Builder - Performance Test Plan" enabled="true">'
    '\n      <stringProp name="TestPlan.comments">Target: https://stage.ehsplanbuilder.blr.com  |  '
    'API: https://stage.api.ehsplanbuilder.blr.com  |  Captured live on 2026-12-07.  '
    'Password is never stored in this file: it is read from EHS_PASSWORD (or -Jpassword).  '
    'Scenarios: smoke | load | stress | highload | endurance (see README.md).</stringProp>'
    '\n      <boolProp name="TestPlan.functional_mode">false</boolProp>'
    '\n      <boolProp name="TestPlan.serialize_threadgroups">false</boolProp>'
    '\n      <elementProp name="TestPlan.user_defined_variables" elementType="Arguments" '
    'guiclass="ArgumentsPanel" testclass="Arguments" testname="User Defined Variables" enabled="true">'
    f'\n        <collectionProp name="Arguments.arguments">{udv_items}'
    '\n        </collectionProp>'
    '\n      </elementProp>'
    '\n      <stringProp name="TestPlan.user_define_classpath"></stringProp>'
    "\n    </TestPlan>",
    [
        setup_tg,
        main_tg,
        teardown_tg,
        Node(
            '<BackendListener guiclass="BackendListenerGui" testclass="BackendListener" '
            'testname="Backend Listener (InfluxDB / Grafana)" enabled="false">'
            '\n        <elementProp name="arguments" elementType="Arguments" '
            'guiclass="ArgumentsPanel" testclass="Arguments" enabled="true">'
            '\n          <collectionProp name="Arguments.arguments">'
            '\n            <elementProp name="influxdbMetricsSender" elementType="Argument">'
            '\n              <stringProp name="Argument.name">influxdbMetricsSender</stringProp>'
            '\n              <stringProp name="Argument.value">org.apache.jmeter.visualizers.backend.influxdb.HttpMetricsSender</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="influxdbUrl" elementType="Argument">'
            '\n              <stringProp name="Argument.name">influxdbUrl</stringProp>'
            '\n              <stringProp name="Argument.value">${__P(influx.url,http://localhost:8086/write?db=jmeter)}</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="application" elementType="Argument">'
            '\n              <stringProp name="Argument.name">application</stringProp>'
            '\n              <stringProp name="Argument.value">EHSPlanBuilder</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="measurement" elementType="Argument">'
            '\n              <stringProp name="Argument.name">measurement</stringProp>'
            '\n              <stringProp name="Argument.value">jmeter</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="summaryOnly" elementType="Argument">'
            '\n              <stringProp name="Argument.name">summaryOnly</stringProp>'
            '\n              <stringProp name="Argument.value">false</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="samplersList" elementType="Argument">'
            '\n              <stringProp name="Argument.name">samplersList</stringProp>'
            '\n              <stringProp name="Argument.value">.*</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="useRegexForSamplerList" elementType="Argument">'
            '\n              <stringProp name="Argument.name">useRegexForSamplerList</stringProp>'
            '\n              <stringProp name="Argument.value">true</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="testTitle" elementType="Argument">'
            '\n              <stringProp name="Argument.name">testTitle</stringProp>'
            '\n              <stringProp name="Argument.value">EHS Plan Builder ${__P(scenario,smoke)}</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n            <elementProp name="percentiles" elementType="Argument">'
            '\n              <stringProp name="Argument.name">percentiles</stringProp>'
            '\n              <stringProp name="Argument.value">90;95;99</stringProp>'
            '\n              <stringProp name="Argument.metadata">=</stringProp>'
            '\n            </elementProp>'
            '\n          </collectionProp>'
            '\n        </elementProp>'
            '\n        <stringProp name="classname">org.apache.jmeter.visualizers.backend.influxdb.InfluxdbBackendListenerClient</stringProp>'
            "\n      </BackendListener>"
        ),
        Node(
            '<ResultCollector guiclass="SummaryReport" testclass="ResultCollector" '
            'testname="Summary Report" enabled="true">'
            '\n        <boolProp name="ResultCollector.error_logging">false</boolProp>'
            '\n        <objProp>'
            '\n          <name>saveConfig</name>'
            '\n          <value class="SampleSaveConfiguration">'
            '\n            <time>true</time><latency>true</latency><timestamp>true</timestamp>'
            '\n            <success>true</success><label>true</label><code>true</code>'
            '\n            <message>true</message><threadName>true</threadName>'
            '\n            <dataType>true</dataType><encoding>false</encoding>'
            '\n            <assertions>true</assertions><subresults>true</subresults>'
            '\n            <responseData>false</responseData><samplerData>false</samplerData>'
            '\n            <xml>false</xml><fieldNames>true</fieldNames>'
            '\n            <responseHeaders>false</responseHeaders>'
            '\n            <requestHeaders>false</requestHeaders>'
            '\n            <responseDataOnError>false</responseDataOnError>'
            '\n            <saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>'
            '\n            <assertionsResultsToSave>0</assertionsResultsToSave>'
            '\n            <bytes>true</bytes><sentBytes>true</sentBytes>'
            '\n            <url>true</url><threadCounts>true</threadCounts>'
            '\n            <idleTime>true</idleTime><connectTime>true</connectTime>'
            '\n          </value>'
            '\n        </objProp>'
            '\n        <stringProp name="filename"></stringProp>'
            "\n      </ResultCollector>"
        ),
    ],
)

lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<jmeterTestPlan version="1.2" properties="5.0" jmeter="5.6.3">',
         '  <hashTree>']
lines.extend(render([test_plan], 2))
lines.append('  </hashTree>')
lines.append('</jmeterTestPlan>')

with open(OUT_FILE, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines) + "\n")

print("written:", OUT_FILE)
print("lines:", len(lines))
