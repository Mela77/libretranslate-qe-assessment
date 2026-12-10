# libretranslate-qe-assessment

A minimal, decoupled **black-box HTTP test project** for LibreTranslate, the internal multi-tenant AI translation gateway.

> **Status:** initial scaffold. Approach and rationale are documented here; **no tests are implemented yet** and nothing in this repository has been executed against a LibreTranslate instance.

## Purpose

Automate verification of one critical enterprise risk against a **real, running** LibreTranslate instance, using only its public HTTP contract. The tests know nothing about LibreTranslate internals, models or source code.

## Risk under test: payload validation on the translation endpoint

`POST /translate` is the gateway's main entry point and accepts tenant-controlled input (`q`, `source`, `target`, `format`, `alternatives`, `api_key`). In a multi-tenant service, weak payload validation is an enterprise risk because it can lead to:

| Impact | Example |
|---|---|
| **Availability** | One tenant's malformed or oversized request returns 5xx, crashes a worker or ties up shared capacity. |
| **Information disclosure** | Stack traces, file paths or library versions leaked in error bodies. |
| **Contract integrity** | Clients cannot distinguish their own mistakes (4xx) from server faults (5xx), which breaks retries, alerting and SLAs. |
| **Cost / abuse** | Invalid input is processed (and billed) instead of being rejected early. |

**Core invariant:** invalid input must be rejected with a deterministic **4xx** status and a structured error body. It must never produce a **5xx**, a hang, or an internal-detail leak. Valid input must return **200** with the documented response schema.

## Proposed testing approach

1. **Black-box over HTTP.** Requests are sent to a configurable base URL; no imports from or knowledge of the system under test.
2. **Assert on contract, not content.** Assertions cover:
   - HTTP status code (exact for well-defined cases, status *class* where the API does not pin it down);
   - `Content-Type` and JSON parseability;
   - response schema: success → `translatedText` is a string; error → `error` is a non-empty string; `source=auto` → `detectedLanguage` object with `language` and `confidence`;
   - absence of internal details (e.g. `Traceback`, file paths) in error bodies.

   **Translated text is never compared**, since AI output is non-deterministic.
3. **Table-driven negative cases.** One list of payload mutations drives many cases, so adding coverage means adding a row.
   - Missing required field (`q`, `source`, `target`)
   - Wrong types (`q` as number/list/null/object)
   - Unsupported or malformed language codes
   - Empty string and whitespace-only `q`
   - Invalid `format` value
   - Oversized `q` (checked against the instance's configured character limit)
   - Unicode edge cases (emoji, RTL text, control characters, null bytes)
   - Malformed JSON body, wrong `Content-Type`, empty body
   - Injection-style strings treated as plain data (HTML/script, SQL-like)
4. **Positive control.** At least one valid request per input style (JSON body, form-encoded) confirms the endpoint is healthy, so a "rejected" result is not just a down service.
5. **Dynamic discovery.** Valid language codes come from `GET /languages` at runtime instead of being hardcoded.
6. **Fail fast on environment problems.** A pre-flight check that the instance is reachable gives a clear "environment not available" failure instead of misleading test failures.
7. **Tenant credentials.** An API key is optional and read from the environment only, for deployments that enforce keys.

### Rationale

- **Why this risk:** it is high impact, cheap to automate, deterministic to assert on, and shared by every tenant.
- **Why black-box:** the tests stay valid across implementation, model and infrastructure changes, and can run against any environment.
- **Why schema/status assertions:** they are stable and meaningful. Exact translated text would make the suite flaky and tied to a model version.
- **Why standard library:** `unittest` and `urllib` give zero dependencies, fast setup and reproducibility. This is a deliberate trade-off. If the suite grows, `pytest` + `requests`/`httpx` would be reasonable additions.

### Out of scope (for this assessment)

Translation quality, performance and load testing, and full authentication and rate-limit matrices. They are valuable follow-ups but not part of this assessment.

## Configuration

All configuration comes from environment variables. Nothing is hardcoded.

| Variable | Required | Description |
|---|---|---|
| `LIBRETRANSLATE_BASE_URL` | Yes (planned default: `http://localhost:5000`) | Base URL of the instance under test, without a trailing slash. |
| `LIBRETRANSLATE_API_KEY` | No | API key, only if the instance enforces keys. Never commit it; `.env` files are git-ignored. |
| `LIBRETRANSLATE_TIMEOUT` | No (planned default: `30`) | Per-request timeout in seconds. |

## Prerequisites

- Python 3.14
- A reachable LibreTranslate instance. One option is a local container, for example:

  ```powershell
  docker run -d -p 5000:5000 libretranslate/libretranslate
  ```

  Check the [LibreTranslate documentation](https://github.com/LibreTranslate/LibreTranslate) for current image options and flags such as `--char-limit` and `--api-keys`. The first start may need time to download language models.
  *(This command is documented but has not been verified in this repository.)*

## Setup and execution

Planned commands once tests exist. No third-party dependencies are required, so no `pip install` step is needed.

```powershell
# optional isolated environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# point at the instance under test
$env:LIBRETRANSLATE_BASE_URL = "http://localhost:5000"
# $env:LIBRETRANSLATE_API_KEY = "<your-key>"   # only if required

# run the suite
python -m unittest discover -s tests -v
```

## Planned layout

```
.
├── README.md
├── .gitignore
└── tests/
    ├── config.py              # env-driven settings
    ├── client.py              # thin urllib HTTP helper
    ├── schemas.py             # response schema checks
    └── test_translate_payload_validation.py
```

## Results

No test results are available yet. This section will be updated only with verified runs.