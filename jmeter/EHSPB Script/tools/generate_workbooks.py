"""Builds the two deliverable workbooks with the Python standard library only."""
import os
import zipfile
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def cell(ref, value, style=2):
    v = "" if value is None else str(value)
    return ('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
            % (ref, style, escape(v)))


STYLES = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="{NS}">
<fonts count="4">
<font><sz val="10"/><name val="Calibri"/></font>
<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
<font><b/><sz val="14"/><color rgb="FF1F3864"/><name val="Calibri"/></font>
<font><b/><sz val="10"/><color rgb="FF1F3864"/><name val="Calibri"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF1F3864"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"><color rgb="FFD9D9D9"/></left><right style="thin"><color rgb="FFD9D9D9"/></right><top style="thin"><color rgb="FFD9D9D9"/></top><bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="5">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''


def sheet_xml(rows, widths, freeze=True):
    """rows[0] is the header row; every row is a list of strings."""
    ncols = max(len(r) for r in rows)
    cols = "".join(
        '<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, widths[i])
        for i in range(ncols)
    )
    out = []
    for ri, row in enumerate(rows, start=1):
        cells = "".join(cell("%s%d" % (col(ci + 1), ri), val, 1 if ri == 1 else 2)
                        for ci, val in enumerate(row))
        ht = ' ht="32" customHeight="1"' if ri == 1 else ""
        out.append('<row r="%d"%s>%s</row>' % (ri, ht, cells))
    pane = ('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>') if freeze else ""
    last = "%s%d" % (col(ncols), len(rows))
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="{NS}">
<dimension ref="A1:{last}"/>
<sheetViews><sheetView tabSelected="1" workbookViewId="0">{pane}</sheetView></sheetViews>
<sheetFormatPr defaultRowHeight="14"/>
<cols>{cols}</cols>
<sheetData>{"".join(out)}</sheetData>
<autoFilter ref="A1:{last}"/>
<pageMargins left="0.4" right="0.4" top="0.6" bottom="0.6" header="0.3" footer="0.3"/>
<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/>
</worksheet>'''


def build(path, sheets, title, subject):
    """sheets: list of (name, rows, widths)"""
    n = len(sheets)
    overrides = "".join(
        '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1)
        for i in range(n)
    )
    content_types = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
{overrides}
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''

    root_rels = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="{PKG}">
<Relationship Id="rId1" Type="{RNS}/officeDocument" Target="xl/workbook.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="{RNS}/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''

    sheet_entries = "".join(
        '<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(s[0]), i + 1, i + 1)
        for i, s in enumerate(sheets)
    )
    workbook = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="{NS}" xmlns:r="{RNS}">
<sheets>{sheet_entries}</sheets>
</workbook>'''

    wb_rels = "".join(
        '<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, RNS, i + 1)
        for i in range(n)
    )
    wb_rels += '<Relationship Id="rId%d" Type="%s/styles" Target="styles.xml"/>' % (n + 1, RNS)
    wb_rels = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="{PKG}">{wb_rels}</Relationships>'''

    core = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>{escape(title)}</dc:title><dc:subject>{escape(subject)}</dc:subject>
<dc:creator>Performance Engineering</dc:creator>
<cp:lastModifiedBy>Performance Engineering</cp:lastModifiedBy>
<dcterms:created xsi:type="dcterms:W3CDTF">2026-12-07T00:00:00Z</dcterms:created>
</cp:coreProperties>'''

    app = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
<Application>Microsoft Excel</Application></Properties>'''

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/styles.xml", STYLES)
        z.writestr("docProps/core.xml", core)
        z.writestr("docProps/app.xml", app)
        for i, (name, rows, widths) in enumerate(sheets):
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), sheet_xml(rows, widths))
    print("written:", path)


# ---------------------------------------------------------------------------
# API_Endpoints_Documentation.xlsx
# ---------------------------------------------------------------------------
api_rows = [[
    "#", "Module", "Workflow step", "Method", "Endpoint", "Host", "Auth",
    "Request payload / parameters", "Key response fields", "Correlation", "Status",
]]

api = [
    ("Login", "SSO entry (browser only)", "GET", "https://stage.accounts.blr.com/auth/fetch?token={token}", "accounts", "None", "token query parameter", "HTTP 302 to /#/login?auth_token={token}", "auth_token", "Verified - not used by JMeter"),
    ("Login", "SSO session exchange (browser only)", "POST", "/api/BLRSSO/PostSSOSession/{sessiontoken}/{authToken}", "api", "None", "Path only, body repeats the path", "status, ssoSessionId", "ssoSessionId", "Verified - not used by JMeter"),
    ("Login", "Credential exchange", "POST", "/api/BLRAuth/GetBLRAuth", "api", "None", '{"Email","Password","SessionId":"","IPAddress":""}', "status, userModel.id, userModel.blrCustomerId, userModel.subscriptionID, subStartDate, subEndDate, email, firstName, lastName, companyName", "blrUserId, blrCustomerId, subId, dates, names", "Verified"),
    ("Login", "Resolve Plan Builder user + userSessionToken", "POST", "/api/UserMaster/GetUserMasterFindByBLRUserID/", "api", "None", '{"userId":0,"userName","password","email","BLRUserId","firstName","lastName","companyName","BLRCustomerId","BLRParentUserId","loginSession"}', "status, userMaster[0].userId, sessionToken", "userId, userSessionToken", "Verified"),
    ("Login", "Issue JWT bearer token", "POST", "/api/CompanyInformation/Authentication", "api", "None", "multipart/form-data: userSessionToken", "tokenDetail.token, tokenDetail.status, tokenDetail.tokenExpiry", "authToken, tokenExpiry", "Verified"),
    ("Session", "Subscription audit", "POST", "/api/UserMaster/AddUserSubscriptionDetails/{blrUserId}/{subId}/{start}/{end}", "api", "Bearer JWT", "Raw path string repeated in body", "status, userID", "-", "Verified"),
    ("Session", "Login activity", "POST", "/api/UserMaster/AddLoginActivity", "api", "Bearer JWT", '{"userId","userName","ipaddress","loginSession","browser","lastLoginBy","adminUserid","enterpriseuserid","loginStatus"}', "status, id", "userId, loginSession", "Verified"),
    ("Session", "Current user profile", "GET", "/api/UserMaster/GetUserMasterFindByUserID/{userId}", "api", "Bearer JWT", "Path parameter", "status, userMaster[0]", "userId", "Verified"),
    ("Dashboard", "Plan statistics counters", "GET", "/api/PlanDocument/GetPlanDocumentStatisticsCount/{userId}/false", "api", "Bearer JWT", "Path parameters", "status, planDocumentStatistics.enviro/safety/mixed", "userId", "Verified"),
    ("Dashboard", "Recent document updates", "GET", "/api/UserDocument/GetRecentDocumentUpdateFindByUserID/{userId}/false", "api", "Bearer JWT", "Path parameters", "status, userDocument", "userId", "Verified"),
    ("Dashboard", "Recent plans", "GET", "/api/Plan/GetRecentPlanFindByUserID/{userId}/false", "api", "Bearer JWT", "Path parameters", "status, recentPlan[]", "userId", "Verified"),
    ("Dashboard", "Plan chart data", "GET", "/api/Plan/GeneratePlanChartByUserID/{userId}", "api", "Bearer JWT", "Path parameter", "status, planChart", "userId", "Verified - optional"),
    ("My Plans", "Associate user check", "GET", "/api/UserMaster/CheckIsAssosiateUser?userId={userId}", "api", "Bearer JWT", "Query parameter", "status, result", "userId", "Verified"),
    ("My Plans", "Client type metadata", "GET", "/api/Plan/GetUniqueMetadataClientType", "api", "Bearer JWT", "None", "status, clientTypes", "-", "Verified"),
    ("My Plans", "Plan list + search", "POST", "/api/Plan/GetPlanWithPages", "api", "Bearer JWT", "JSON: pageNumber, pageSize, keywordFilter, date filters, isCustomized, loginUser, sort", "status, plan[] (planId, encryPlanId, planTitle, statusName)", "planId, encryPlanId", "Verified"),
    ("Documents", "Hide-state-plan lookup", "GET", "/api/Documents/GetLookupData/HideStatePlan", "api", "Bearer JWT", "None", "status, lookup[]", "-", "Verified"),
    ("Documents", "Document type lookup", "GET", "/api/Documents/GetLookupData/DocumentType", "api", "Bearer JWT", "None", "status, lookup[]", "-", "Verified"),
    ("Documents", "Client side types", "GET", "/api/Documents/GetClientSideTypeWithBothOption/Type/{userId}/true", "api", "Bearer JWT", "Path parameters", "status, lookup[]", "userId", "Verified"),
    ("Documents", "Alphabet filter string", "POST", "/api/Documents/GetDocumentFilterCombinedString", "api", "Bearer JWT", '{"userId","isViewShared","AllDocumentsFilter"}', "status, combinedString", "userId", "Verified"),
    ("Documents", "Document library list + search", "POST", "/api/Documents/GetDocuments", "api", "Bearer JWT", "JSON: pageIndex, pageSize, keywordFilter, date filters, docTypeFilter, charFilter, loginUser, sort", "status, lookup[] (userDocumentId, encryUserDocumentId, flag, title)", "encryUserDocumentId, docFlag, userDocumentId", "Verified"),
    ("Document view", "Document change log", "POST", "/api/Documents/GetDocumentsLog", "api", "Bearer JWT", '{"isViewShared","pageNumber","pageSize","whereCondition","orderBy","userDocumentID","flag","loginUser"}', "documentLogs[]", "encryUserDocumentId, docFlag", "Verified - returns status=Failure by design"),
    ("Document view", "Document detail", "GET", "/api/Documents/GetUserDocumentFindByUserDocumentId/{encryId}/{flag}/{userId}", "api", "Bearer JWT", "Path parameters", "status, userDocument", "encryUserDocumentId, docFlag", "Verified"),
    ("Document view", "User formatting preference", "GET", "/api/Documents/UserPreference/{userId}", "api", "Bearer JWT", "Path parameter", "status, userPreference[]", "userId", "Verified"),
    ("Document view", "Document used in plans", "POST", "/api/Documents/GetDocumentsUsedinPlan", "api", "Bearer JWT", '{"isViewShared","pageNumber","pageSize","SortColumn","SortDirection","userDocumentID","flag","loginUser"}', "status, documentUsedInPlan[]", "encryUserDocumentId, docFlag", "Verified"),
    ("Document view", "Topic tree for editor", "GET", "/api/Documents/getTopicForDocumentEdit/{encryId}/0/{flag}", "api", "Bearer JWT", "Path parameters", "status, topicMaster", "encryUserDocumentId, docFlag", "Verified"),
    ("Document download", "Generate single document (PDF)", "POST", "https://stage.utility.ehsplanbuilder.blr.com/api/GenerateDocument/CreateSingleDocument?PlanDocumentId={encryId}&Flag={flag}&UserID={userId}&Token={jwt}&isPdf=true", "utility", "Token query parameter", "Empty body", "Binary PDF stream", "encryUserDocumentId, docFlag, authToken", "Verified - disabled by default"),
    ("Document updates", "Document update list", "GET", "/api/Plan/GetDocumentUpdateList/1/5/null/ModifiedDate%20DESC/{userId}/false", "api", "Bearer JWT", "Path parameters", "status, documentUpdate", "userId", "Verified"),
    ("Preferences", "Company information", "GET", "/api/CompanyInformation/GetCompanyInformationFindByUserId/{userId}", "api", "Bearer JWT", "Path parameter", "status, companyDetails", "userId", "Verified"),
    ("Preferences", "User locations", "GET", "/api/UserLocation/GetUserLocation/{userId}/false", "api", "Bearer JWT", "Path parameters", "status, userLocation[]", "userId", "Verified"),
    ("Preferences", "Preference questions", "GET", "/api/QuestionMaster/GetQuestionMaster/null/1/{userId}/false", "api", "Bearer JWT", "Path parameters", "status, questionMaster[]", "userId", "Verified"),
    ("Preferences", "Industry master", "GET", "/api/InductryMaster/GetInductryMaster", "api", "Bearer JWT", "None", "status, inductryMaster[]", "-", "Verified"),
    ("Preferences", "Hazard master", "GET", "/api/HazardMaster/GetHazardMasterFindByUserID/{userId}/0", "api", "Bearer JWT", "Path parameters", "status, hazardMaster[]", "userId", "Verified"),
    ("Reviewers", "Reviewer / approver list", "GET", "/api/UserMaster/GetUserMasterFindByParentUserId/1/20/null/CreatedDate%20DESC/{userId}", "api", "Bearer JWT", "Path parameters", "status, userMaster[]", "userId", "Verified"),
    ("My Account", "Enterprise / account details", "GET", "/api/UserMasterAdmin/GetEnterprisedetailsid/{userId}", "api", "Bearer JWT", "Path parameter", "status, enterprisedetails", "userId", "Verified"),
    ("Plan detail", "Decrypt plan id", "GET", "/api/Plan/GetdecryptedID/{encryPlanId}", "api", "Bearer JWT", "Path parameter (base64, url-encoded)", "status, id", "planIdNumeric", "Verified"),
    ("Plan detail", "Plan by id", "GET", "/api/Plan/GetPlanFindByID/{planId}", "api", "Bearer JWT", "Path parameter", "status, plan", "planIdNumeric", "Verified"),
    ("Plan detail", "Plan locations", "GET", "/api/PlanLocation/GetPlanLocation/{userId}/{planId}/false", "api", "Bearer JWT", "Path parameters", "status, planLocation[]", "userId, planIdNumeric", "Verified"),
    ("Plan documents", "Plan document catalogue", "POST", "/api/PlanDocument/GetDocuments", "api", "Bearer JWT", "JSON: planID (encrypted), filters, loginUser, sort", "status, planDocuments[]", "encryPlanId", "Verified"),
    ("Plan documents", "Plan linked documents", "POST", "/api/PlanDocument/GetPlanDocuments", "api", "Bearer JWT", "JSON: planID (encrypted), filters, loginUser, SortColumn/SortDirection", "status, planDocuments[]", "encryPlanId", "Verified"),
    ("Logout", "Logout audit", "GET", "/api/UserMasterAdmin/AddUserLogoutHistory/{userId}/{loginSession}/{userSessionToken}", "api", "Bearer JWT", "Path parameters", "status, isSuccess", "userId, loginSession, userSessionToken", "Verified"),
]

for i, row in enumerate(api, start=1):
    api_rows.append([str(i)] + list(row))

auth_rows = [["Variable", "Source", "Example (redacted)", "Used by", "Notes"]]
auth_rows += [
    ["username", "testdata.csv column 1", "manish_ace", "GetBLRAuth, GetUserMasterFindByBLRUserID, AddLoginActivity", "CSV Data Set Config, recycled across threads"],
    ["password", "Environment variable EHS_PASSWORD (or -Jpassword)", "********", "GetBLRAuth, GetUserMasterFindByBLRUserID", "Never written to the JMX or CSV. Setup thread group fails fast if absent."],
    ["loginSession", "JSR223 PreProcessor (5 random alphanumerics)", "Yw9Ba", "GetUserMasterFindByBLRUserID, AddLoginActivity, AddUserLogoutHistory", "The SPA generates this client-side; the server accepts any value."],
    ["blrUserId", "JSON $.userModel.id", "4906", "AddUserSubscriptionDetails, GetUserMasterFindByBLRUserID", "BLR/CC user id, distinct from Plan Builder userId"],
    ["blrCustomerId", "JSON $.userModel.blrCustomerId", "22712", "GetUserMasterFindByBLRUserID", "Customer id"],
    ["subId", "JSON $.userModel.subscriptionID", "3", "AddUserSubscriptionDetails", "Subscription id"],
    ["subStartDate / subEndDate", "JSON $.userModel.subStartDate / subEndDate", "2019-10-08 / 2029-09-30", "AddUserSubscriptionDetails", "Subscription window"],
    ["email / firstName / lastName / companyName", "JSON $.userModel.*", "manish@aceinfoway.com", "GetUserMasterFindByBLRUserID", "Echoed back to the API as the SPA does"],
    ["userId", "JSON $.userMaster[0].userId", "16", "Almost every authenticated call", "Plan Builder user id"],
    ["userSessionToken", "JSON $.sessionToken", "ukSkbVf7...YiL4", "CompanyInformation/Authentication, AddUserLogoutHistory", "Opaque per-login token"],
    ["authToken", "JSON $.tokenDetail.token", "eyJhbGciOi...", "Authorization: Bearer on all authenticated calls, PDF download Token", "JWT, 120 minute expiry"],
    ["tokenExpiry", "Regex \"tokenExpiry\":(\\d+)", "120", "Diagnostics only", "Minutes"],
    ["encryPlanId / planId", "JSON $.plan[0].encryPlanId / planId", "MjQ1NQ== / 2455", "Plan detail, Plan documents", "Base64-encoded plan id"],
    ["planIdNumeric", "JSON $.id (GetdecryptedID)", "2455", "GetPlanFindByID, GetPlanLocation", "Decrypted from encryPlanId"],
    ["encryUserDocumentId / docFlag / userDocumentId", "JSON $.lookup[0].*", "MzE4 / TQ== / 318", "Document view, change log, PDF download", "Flag is the record version marker"],
]

limits = [["Area", "Limitation", "Reason / impact"]]
limits += [
    ["SSO redirect", "JMeter does not perform the accounts.blr.com SSO redirect (GET /auth/fetch -> POST /api/BLRSSO/PostSSOSession).", "The SSO redirect requires an interactive identity-provider session. JMeter instead uses the same credential API the SPA calls after SSO: POST /api/BLRAuth/GetBLRAuth with SessionId=\"\". Verified live to return status=Success."],
    ["Create operations", "No sampler for POST /api/Documents/CreateDocuments, POST /api/PlanTemplateMaster/, POST /api/CompanyInformation/AddCompanyInformation.", "Write operations would mutate shared staging data. Endpoints are documented but payloads were deliberately not captured, so none are invented in the JMX."],
    ["Update operations", "No sampler for POST /api/Documents/SaveCompareDocumentDetails, POST /api/UserMasterAdmin/UpdateEnterpriseDetails, POST /api/UserMasterAdmin/updateUserMyAccount.", "Same reason: shared staging data and no authorization to mutate it."],
    ["Delete operations", "No sampler for POST /api/Documents/DeleteUserDocument, GET /api/Plan/DeletePlan/{id}, POST /api/DocumentMasterAdmin/DeleteDocumentMaster/{id}.", "Destructive; not executed."],
    ["Document upload & conversion", "No user-facing upload/conversion workflow exists for this account. The Documents library only offers a rich-text editor (Create New).", "Verified: no input[type=file] on the library, create, or plan-document pages. Only the editor image upload endpoint (POST /api/Documents/UploadImageFile) and the SpireDoc export endpoints exist."],
    ["Plan publish/finalize", "Plan/Basic, Plan/Document, Plan/Review and Plan/Finalize pages were captured for reads; the finalize/publish POSTs were not submitted.", "Would change plan state on shared staging data."],
    ["Logout behaviour", "The SPA logout clears sessionStorage and redirects to accounts.blr.com/account/logout; it does not call a logout API in the browser capture.", "JMeter calls the verified API equivalent GET /api/UserMasterAdmin/AddUserLogoutHistory/{userId}/{loginSession}/{userSessionToken} and clears session variables."],
    ["PDF download", "Disabled by default.", "Binary generation is CPU heavy on the SpireDoc service. Enable with -Jinclude.download=true and a throughput percentage."],
]

env_rows = [["Item", "Value"]]
env_rows += [
    ["Application URL", "https://stage.ehsplanbuilder.blr.com/#/login"],
    ["SPA", "Angular (runtime.js, polyfills.js, scripts.js, main.js ~4.9 MB)"],
    ["API base URL", "https://stage.api.ehsplanbuilder.blr.com/"],
    ["Document service", "https://stage.utility.ehsplanbuilder.blr.com/"],
    ["Auth provider", "stage.accounts.blr.com (BLR SSO) -> direct credential API fallback"],
    ["Session storage", "Browser sessionStorage: sessiontoken, AuthToken, userSessionToken, tokenValue, UserId, LoginSession"],
    ["Cookies", "None used by the application API (no Set-Cookie observed)"],
    ["CSRF", "Not applicable - no CSRF token is issued or required; the JWT bearer is the only API credential"],
    ["JWT expiry", "120 minutes (tokenExpiry)"],
    ["Test account", "manish_ace (Plan Builder userId 16, BLR userId 4906, customer 22712, subscription 3)"],
    ["Data volume", "75 plans, 269 documents, 1 reviewer"],
    ["Runtime", "JMeter 5.6.3 on Java 17 or 21 (Java 24+ is incompatible with the bundled Groovy 3.0.20)"],
    ["Capture date", "2026-12-07"],
]

build(os.path.join(ROOT, "API_Endpoints_Documentation.xlsx"),
      [
          ("API Endpoints", api_rows, [5, 16, 30, 8, 62, 9, 14, 60, 48, 30, 30]),
          ("Auth & Correlation", auth_rows, [30, 40, 26, 46, 60]),
          ("Limitations", limits, [24, 62, 90]),
          ("Environment", env_rows, [24, 100]),
      ],
      "EHS Plan Builder - API Endpoints Documentation",
      "Captured from the live staging application")

# ---------------------------------------------------------------------------
# Performance_Test_Scenarios.xlsx
# ---------------------------------------------------------------------------
sc_rows = [["Scenario", "Virtual users", "Ramp-up (s)", "Duration (s)", "Duration", "Purpose", "JMeter properties", "Authorization"]]
sc_rows += [
    ["Smoke", "1", "1", "60", "1 minute", "Verify the full journey works end to end after any change.", "-Jscenario=smoke", "Authorized"],
    ["Load", "50", "300", "600", "10 minutes", "Expected peak concurrency; establishes the baseline percentile curve.", "-Jscenario=load", "Authorized"],
    ["Stress", "100", "600", "900", "15 minutes", "Find the knee: error rate and p95 degradation under 2x expected load.", "-Jscenario=stress", "Authorized"],
    ["High load", "250", "900", "1800", "30 minutes", "Upper-bound capacity and recovery behaviour.", "-Jscenario=highload", "Requires explicit written approval before execution"],
    ["Endurance", "100", "900", "28800", "8 hours", "Soak for memory leaks, connection-pool exhaustion and JWT expiry (120 min).", "-Jscenario=endurance", "Requires explicit written approval before execution"],
]

sla_rows = [["Transaction", "p90 (ms)", "p95 (ms)", "p99 (ms)", "Error %", "Rationale"]]
sla_rows += [
    ["01 - Login", "2500", "3500", "5000", "<= 1", "Two chained calls plus a JWT issue; the slowest transaction by design."],
    ["02 - Session Token (JWT)", "1500", "2500", "4000", "<= 1", "Single multipart call."],
    ["03 - Session Bootstrap", "2500", "3500", "5000", "<= 1", "Three sequential writes/reads."],
    ["04 - Dashboard", "2000", "3000", "4500", "<= 1", "Three parallel-friendly reads; the UI fires them together."],
    ["05 - My Company / Custom Plans", "2500", "4000", "6000", "<= 1", "Paginated plan list over 75 plans."],
    ["06 - Documents Library", "3000", "4500", "7000", "<= 1", "Five calls including a 269-row paginated list."],
    ["07 - Document View / Manage", "3000", "4500", "7000", "<= 1", "Document detail payload is ~200 KB."],
    ["08 - Document Download (PDF)", "8000", "15000", "25000", "<= 2", "Server-side document generation."],
    ["09 - Document Updates", "2000", "3000", "4500", "<= 1", "Small paginated list."],
    ["10 - Preferences", "2500", "4000", "6000", "<= 1", "Hazard master payload is ~86 KB."],
    ["11 - Manage Reviewers", "2000", "3000", "4500", "<= 1", "Paginated user list."],
    ["12 - My Account", "1500", "2500", "4000", "<= 1", "Single small read."],
    ["13 - Plan Detail & Plan Documents", "3000", "4500", "7000", "<= 1", "Five calls, two paginated."],
    ["14 - Search & Filter", "2500", "4000", "6000", "<= 1", "Two keyword searches."],
    ["15 - Logout", "1000", "1500", "2500", "<= 1", "Single audit write."],
]

metric_rows = [["Metric", "Where to read it", "Notes"]]
metric_rows += [
    ["Average response time", "Summary Report / HTML report dashboard", "Mean is skewed by outliers; always pair with percentiles."],
    ["Min / Max response time", "Summary Report table", "Max exposes cold-start and GC spikes."],
    ["90th percentile", "HTML report -> Statistics table", "Primary SLA line for interactive pages."],
    ["95th percentile", "HTML report -> Statistics table", "Primary SLA line for the overall journey."],
    ["99th percentile", "HTML report -> Statistics table", "Tail latency; the first place stress failures appear."],
    ["Throughput", "Summary Report (samples/min) and HTML report", "Requests per minute for the whole plan."],
    ["Transactions per second", "HTML report -> Transactions per Second chart", "Uses Transaction Controller samples."],
    ["Error percentage", "Summary Report / HTML report", "Driven by the Response, JSON Path and Duration assertions."],
    ["Received KB/sec", "Summary Report / HTML report", "Watch for payload growth (document detail is ~200 KB)."],
    ["Sent KB/sec", "Summary Report / HTML report", "Mostly small JSON bodies."],
    ["Concurrent users", "HTML report -> Active Threads Over Time", "Confirm the ramp reaches the configured thread count."],
    ["Response codes", "HTML report -> Response Codes per Second", "Any 4xx/5xx spike is a script or environment failure."],
]

exec_rows = [["Step", "Command / detail"]]
exec_rows += [
    ["1. Prerequisites", "Apache JMeter 5.6.3+ with Java 17 or 21. Do not use Java 24+: JMeter 5.6.3 bundles Groovy 3.0.20, which cannot read Java 24 class files (Unsupported class file major version 68), so the JSR223 elements fail. Network access to stage.ehsplanbuilder.blr.com is required."],
    ["2. Set the password", "PowerShell: $env:EHS_PASSWORD = '********'   |   CMD: set EHS_PASSWORD=********   |   bash: export EHS_PASSWORD='********'"],
    ["3. Go to the plan folder", "cd \"D:\\ACE INFOWAY\\JDM\\EHSPB Script\"  (so that data.dir=. resolves)"],
    ["4. Smoke (CLI)", "jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties -Jscenario=smoke -l results_smoke.jtl -e -o report_smoke"],
    ["5. Load (CLI)", "jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties -Jscenario=load -l results_load.jtl -e -o report_load"],
    ["6. Override any value", "jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties -Jthreads=25 -Jrampup=120 -Jduration=300 -l results_custom.jtl"],
    ["7. GUI mode (design/debug only)", "jmeter -t EHSPlanBuilder_Performance_Test.jmx -p user.properties  (set EHS_PASSWORD first)"],
    ["8. HTML report", "jmeter -g results_load.jtl -o report_load_html   (regenerate a report from an existing JTL)"],
    ["9. Enable heavy journeys", "Add -Jinclude.download=true -Jdownload.percent=10 -Jinclude.shell=true only when explicitly approved."],
    ["10. InfluxDB / Grafana", "Enable the Backend Listener in the GUI and set -Jinflux.url=http://influx-host:8086/write?db=jmeter."],
    ["11. Interpreting failures", "A 401 means the JWT expired or login correlation broke; a 404 on a correlated id means the fallback id is stale; status=Failure on GetDocumentsLog is expected."],
    ["12. Java launcher", "jmeter.bat resolves java from PATH, not JAVA_HOME. Prepend the JDK: $env:PATH = 'C:\\Program Files\\Java\\jdk-21\\bin;' + $env:PATH, then confirm with java -version (must be 17/21, not 24)."],
    ["13. Report generation", "JMeter 5.6.3 ships the APDEX thresholds commented out but referenced, which aborts -e -o with 'Cannot assign ${jmeter.reportgenerator.apdex_satisfied_threshold}'. The supplied user.properties defines both thresholds; always pass -p user.properties."],
    ["14. Result file collision", "JMeter refuses to write a non-empty -l file and -o requires a new/empty folder. Use a timestamped name: $run = Get-Date -Format 'yyyyMMdd_HHmmss'."],
]

build(os.path.join(ROOT, "Performance_Test_Scenarios.xlsx"),
      [
          ("Scenarios", sc_rows, [16, 14, 12, 13, 14, 52, 22, 34]),
          ("SLA Targets", sla_rows, [36, 11, 11, 11, 10, 66]),
          ("Metrics", metric_rows, [26, 46, 78]),
          ("Execution Guide", exec_rows, [30, 110]),
      ],
      "EHS Plan Builder - Performance Test Scenarios",
      "Scenario matrix, SLA targets, metrics and execution guide")
