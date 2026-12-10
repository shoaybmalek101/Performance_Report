# EHS Plan Builder — Performance Test Suite

Apache JMeter test plan for **https://stage.ehsplanbuilder.blr.com**, built from live
network capture of the staging application on **2026-12-07**.

Everything in this suite was observed in the running application. Nothing is guessed:
each endpoint below was called by the real UI and, where noted, re-verified directly
against the API with the authenticated session before being written into the plan.

---

## 1. What was captured

| Item | Value |
|---|---|
| Application (SPA) | `https://stage.ehsplanbuilder.blr.com` — Angular, `main.js` ≈ 4.9 MB |
| API base | `https://stage.api.ehsplanbuilder.blr.com` |
| Document service | `https://stage.utility.ehsplanbuilder.blr.com` (SpireDoc PDF generation) |
| Identity provider | `https://stage.accounts.blr.com` (BLR SSO) |
| Session mechanism | **`sessionStorage`**, not cookies: `sessiontoken`, `AuthToken`, `userSessionToken`, `tokenValue`, `UserId`, `LoginSession` |
| API credential | JWT bearer, issued by `POST /api/CompanyInformation/Authentication`, **120 minute** expiry |
| CSRF | **Not applicable** — no CSRF token is issued or required |
| Cookies | None set by the API (the Cookie Manager is present for completeness) |
| Test account | `manish_ace` → Plan Builder `userId` 16, BLR `userId` 4906, customer 22712, subscription 3 |
| Data visible to the account | 75 plans, 269 documents, 1 reviewer |

### Authentication chain (as observed)

```
1. GET  stage.accounts.blr.com/auth/fetch?token=...          (SSO redirect, browser only)
2. POST /api/BLRSSO/PostSSOSession/{sessiontoken}/{authToken}  (returns ssoSessionId)
3. POST /api/BLRAuth/GetBLRAuth            {Email, Password, SessionId, IPAddress}
4. POST /api/UserMaster/GetUserMasterFindByBLRUserID/  -> userMaster[0].userId + sessionToken
5. POST /api/CompanyInformation/Authentication         -> JWT (multipart userSessionToken)
6. All further calls: Authorization: Bearer {JWT}
```

JMeter starts at step **3**. The SSO redirect in steps 1–2 requires an interactive
identity-provider session and cannot be scripted meaningfully. The credential API is the
same one the SPA calls after SSO, and it was verified live to accept
`"SessionId": ""` for direct authentication (a non-empty, unknown value such as `"0"`
is rejected — see `API_Endpoints_Documentation.xlsx`).

---

## 2. Files

| File | Purpose |
|---|---|
| `EHSPlanBuilder_Performance_Test.jmx` | The test plan (JMeter 5.6.3+) |
| `testdata.csv` | Per-thread test data: `username,searchKeyword,planKeyword` |
| `user.properties` | Scenario presets, hosts, fallbacks, report settings |
| `README.md` | This document |
| `API_Endpoints_Documentation.xlsx` | 40 endpoints, auth/correlation map, limitations, environment |
| `Performance_Test_Scenarios.xlsx` | Scenario matrix, SLA targets, metrics, execution guide |
| `tools/generate_jmx.py` | Regenerates the JMX (keeps the XML consistent) |
| `tools/generate_workbooks.py` | Regenerates both workbooks |
| `tools/validate_jmx.py` | Static validator for the JMX |
| `tools/ValidateJmx.java` | Optional: loads the plan with JMeter 5.6.3's own `SaveService`/`PreCompiler` (no requests sent) |
| `tools/GroovyParse.java` | Optional: parses the JSR223 scripts with the bundled Groovy 3.0.20 |

---

## 3. Verified workflow coverage

| # | Requested workflow | Status | Where in the plan |
|---|---|---|---|
| 1 | User login | ✅ Verified | `01 - Login`, `02 - Session Token (JWT)`, `03 - Session Bootstrap` |
| 2 | Logout | ✅ Verified | `15 - Logout` |
| 3 | Dashboard loading | ✅ Verified | `04 - Dashboard` |
| 4 | Module navigation | ✅ Verified | Transactions 04–13 |
| 5 | My Company Plans / My Custom Plans | ✅ Verified | `05 - My Company / Custom Plans` |
| 6 | Document Library | ✅ Verified | `06 - Documents Library` |
| 7 | Document upload & conversion | ❌ Not available | No upload control exists for this account (see §8) |
| 8 | Document editing | ✅ Verified (read + editor load) | `07 - Document View / Manage` |
| 9 | Document download | ✅ Verified | `08 - Document Download (PDF)` — opt-in |
| 10 | Manage documents | ✅ Verified | `07 - Document View / Manage` |
| 11 | Search and filter | ✅ Verified | `14 - Search & Filter` |
| 12 | Create / update / delete | ⚠️ Documented only | Not executed — would mutate shared staging data (§8) |
| 13 | User profile and settings | ✅ Verified | `10 - Preferences`, `12 - My Account` |

Also verified and included: `09 - Document Updates`, `11 - Manage Reviewers / Approvers`,
`13 - Plan Detail & Plan Documents`.

---

## 4. Prerequisites

* Apache JMeter **5.6.3 or later**
* **Java 17 or 21** (recommended). Do **not** use Java 24+: JMeter 5.6.3 bundles
  Groovy 3.0.20, which cannot read Java 24 class files, so every JSR223 element fails with
  `Unsupported class file major version 68`.
* The JMeter launcher resolves `java` from **`PATH`** — it does **not** read `JAVA_HOME`.
  Put JDK 17/21 first for the session and confirm it:

  ```powershell
  $env:PATH = "C:\Program Files\Java\jdk-21\bin;$env:PATH"
  java -version        # must print 21.x (or 17.x), not 24.x
  ```
* Network access to `stage.ehsplanbuilder.blr.com`, `stage.api.ehsplanbuilder.blr.com`
  and (only for downloads) `stage.utility.ehsplanbuilder.blr.com`

---

## 5. Credentials

The password is **never** stored in the JMX or the CSV. The setup thread group reads it
from the environment and aborts the run with a clear log message if it is missing.

```powershell
# PowerShell
$env:EHS_PASSWORD = "********"
```

```cmd
REM CMD
set EHS_PASSWORD=********
```

```bash
# Linux / macOS
export EHS_PASSWORD='********'
```

Alternative: pass it on the command line with `-Jpassword=********`.

> The value is interpolated into a JSON body. Avoid `"` and `\` in the password; if the
> account password contains them, move the body into the JSR223 pre-processor using
> `groovy.json.JsonOutput` instead.

---

## 6. Running

Run from this folder so that `data.dir=.` resolves to `testdata.csv`.

### Smoke (1 user, 1 minute)

```bash
jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties \
       -Jscenario=smoke -l results_smoke.jtl -e -o report_smoke
```

### Other scenarios

| Scenario | `-Jscenario` | Users | Ramp-up | Duration |
|---|---|---|---|---|
| Smoke | `smoke` | 1 | 1 s | 60 s |
| Load | `load` | 50 | 300 s | 600 s |
| Stress | `stress` | 100 | 600 s | 900 s |
| High load | `highload` | 250 | 900 s | 1800 s |
| Endurance | `endurance` | 100 | 900 s | 28800 s (8 h) |

```bash
jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties \
       -Jscenario=load -l results_load.jtl -e -o report_load
```

Any value can be overridden individually; command-line properties always win over the
preset:

```bash
jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties \
       -Jthreads=25 -Jrampup=120 -Jduration=300 -l results_custom.jtl
```

### GUI (design and debugging only)

```bash
jmeter -t EHSPlanBuilder_Performance_Test.jmx -p user.properties
```

### HTML report

Generated automatically with `-e -o <dir>`. To rebuild from an existing JTL:

```bash
jmeter -g results_load.jtl -o report_load_html
```

The HTML dashboard contains Average, Min, Max, p90/p95/p99, Throughput, Transactions per
Second, Error %, Received/Sent KB/sec and Active Threads Over Time.

`user.properties` defines `jmeter.reportgenerator.apdex_satisfied_threshold` and
`jmeter.reportgenerator.apdex_tolerated_threshold`. JMeter 5.6.3 ships those keys commented
out while still referencing them, which otherwise aborts report generation with
`Cannot assign "${jmeter.reportgenerator.apdex_satisfied_threshold}"`. Always load the
supplied `user.properties` (`-p user.properties`).

### Optional heavy journeys

| Property | Default | Effect |
|---|---|---|
| `include.download` | `false` | Enables the PDF generation transaction |
| `download.percent` | `20` | Percentage of iterations that request a PDF (Throughput Controller) |
| `include.shell` | `false` | Loads the Angular shell (index + 4.9 MB `main.js`) every iteration |

```bash
jmeter -n -t EHSPlanBuilder_Performance_Test.jmx -p user.properties \
       -Jscenario=load -Jinclude.download=true -Jdownload.percent=10 \
       -l results_load.jtl -e -o report_load
```

---

## 7. Correlation and assertions

20 JSON extractors and 1 regular-expression extractor build the session dynamically:

```
loginSession (random) ──► GetUserMasterFindByBLRUserID ──► userId, userSessionToken
userSessionToken      ──► CompanyInformation/Authentication ──► authToken (JWT)
authToken             ──► Authorization: Bearer on every authenticated call
plan list             ──► encryPlanId ──► GetdecryptedID ──► planIdNumeric
document list         ──► encryUserDocumentId + docFlag ──► document view / download
```

No token, session id or record id is hard-coded. Fallback ids exist only so a run does
not break when a list returns zero rows; they are configurable
(`doc.fallback.id`, `plan.fallback.id`, …).

Assertions applied:

* HTTP 200 on every sampler (39 Response Assertions)
* `$.status == Success` on every endpoint that returns it (45 JSON Path Assertions)
* Presence of critical fields (`$.sessionToken`, `$.tokenDetail.token`, `$.userDocument`, …)
* Duration assertions: 8 s login/default, 10 s lists, 60 s PDF download (26 total)
* `GetDocumentsLog` deliberately returns `"status":"Failure"` on success, so only HTTP 200
  and the presence of `documentLogs` are asserted there

No **Authorization Manager** is used: the API authenticates with `Authorization: Bearer
{JWT}` rather than HTTP Basic/Digest, so the token is supplied by the per-transaction
Header Managers. Cookie and Cache Managers are included for completeness even though the
application keeps its session in `sessionStorage`.

---

## 8. Documented limitations

These are real constraints, not gaps in the script. Nothing was invented to fill them.

1. **SSO redirect** — steps 1–2 of the auth chain are not scripted; JMeter uses the
   verified direct credential API instead.
2. **Create / update / delete** — `POST /api/Documents/CreateDocuments`,
   `POST /api/Documents/DeleteUserDocument`,
   `POST /api/Documents/SaveCompareDocumentDetails`,
   `POST /api/PlanTemplateMaster/`, `POST /api/CompanyInformation/AddCompanyInformation`,
   `POST /api/UserMasterAdmin/UpdateEnterpriseDetails`,
   `POST /api/UserMasterAdmin/updateUserMyAccount`, `GET /api/Plan/DeletePlan/{id}` are
   listed in the workbook but **not** included as samplers. They mutate shared staging
   data and no authorization to do so was given, so their payloads were never captured.
3. **Document upload & conversion** — no upload control exists for this account on the
   Documents Library, Create New, or plan document pages (no `input[type=file]`). Only the
   editor image endpoint and the SpireDoc export exist. The requested
   "upload → convert" workflow is therefore not testable for this user.
4. **Plan finalize / publish** — read pages were captured; the state-changing submits were
   not executed.
5. **Logout** — the SPA clears `sessionStorage` and redirects to
   `accounts.blr.com/account/logout`; it makes no logout API call. JMeter calls the
   verified audit endpoint `AddUserLogoutHistory` and then clears session variables.
6. **PDF download** — implemented and verified, but disabled by default because document
   generation is CPU-heavy on the shared utility service.

---

## 9. Interpreting failures

| Symptom | Likely cause |
|---|---|
| `401 Unauthorized` | JWT expired (120 min) or the login chain broke; check `authToken` is non-empty |
| `404` on a correlated id | Fallback id is stale, or the extracted id was empty |
| `status=Failure` on `GetDocumentsLog` | **Expected** — this endpoint always returns `Failure` |
| Login returns `status=Failure` | Wrong password, locked account, or non-empty `SessionId` |
| High error % only on `06`/`07` | Payload size (document detail ≈ 200 KB) — check bandwidth, not the app |
| `DurationAssertion` failures at 250 users | Real degradation; compare p95 against the SLA sheet |
| `Unsupported class file major version 68` | JMeter is running on Java 24+. Put JDK 17/21 first on `PATH` — setting `JAVA_HOME` alone is not enough |
| `Results file ... is not empty` | A previous run used the same `-l` path; delete it or use a timestamped name |
| `Cannot assign "${jmeter.reportgenerator...}"` | `user.properties` was not loaded; pass `-p user.properties` |

---

## 10. Validation performed

* JMX is well-formed XML and parses with a strict parser.
* Every test element is followed by its `hashTree`.
* All 30 referenced variables are defined by UDV, CSV, extractor or JSR223.
* `testdata.csv` exists at the configured path and matches the declared columns.
* The password does not appear anywhere in the JMX or CSV.
* Element counts: 40 samplers, 16 transaction controllers, 20 JSON extractors,
  1 regex extractor, 39 response assertions, 45 JSON path assertions,
  26 duration assertions.
* **Loaded with JMeter 5.6.3 itself** (`SaveService.loadTree` → `PreCompiler` →
  `TurnElementsOn`), the same path `StandardJMeterEngine` uses at start-up. This proved
  that `${__P(threads,1)}`, `${__P(rampup,1)}` and `${__P(duration,60)}` resolve inside
  Thread Group fields, including values written later by the setup thread group (verified
  with 250 / 900 / 1800).
* The CSV Data Set Config was prepared with `TestBeanHelper` and resolved to
  `./testdata.csv` with variables `username,searchKeyword,planKeyword` and
  `shareMode.group`.
* All four JSR223 Groovy scripts were parsed with the Groovy 3.0.20 bundled with
  JMeter 5.6.3.
* Every endpoint in the plan was executed successfully against the live staging API
  with an authenticated session before being written in.
* **Not executed:** the plan itself was not run against stage (per instruction), so
  throughput numbers and thread-level behaviour have not been measured.

Re-run the static checks any time with:

```bash
python tools/validate_jmx.py
```

---

## 11. Security notes

* No credentials, tokens or session ids are stored in any deliverable.
* `manish_ace` appears only as a username in `testdata.csv` and documentation.
* Tokens captured during analysis were used only to verify endpoint contracts and are not
  included in the files.
* Run high-load and endurance scenarios only with written approval from the environment
  owner.
