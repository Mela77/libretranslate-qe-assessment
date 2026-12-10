# libretranslate-qe-assessment

A minimal, decoupled **black-box HTTP test project** for LibreTranslate, the internal multi-tenant AI translation gateway. It uses only Python's standard library (`unittest`, `urllib`) and runs against a real LibreTranslate instance.

- Actual terminal output from the runs: [EXECUTION-RESULTS.md](EXECUTION-RESULTS.md)
- Defects found: [Discovered defects](#discovered-defects)

## Purpose

Automate verification of one critical enterprise risk through the public HTTP contract only. The tests know nothing about LibreTranslate internals, models or source code.

## Risk under test: payload validation on `POST /translate`

`POST /translate` is the shared entry point and accepts tenant-controlled input (`q`, `source`, `target`, `format`, `alternatives`, `api_key`). In a multi-tenant service, weak payload validation can cause:

| Impact | Example |
|---|---|
| **Availability** | One tenant's malformed request returns 5xx and consumes shared capacity or triggers alerts. |
| **Information disclosure** | Stack traces or paths leaked in error bodies. |
| **Contract integrity** | Clients cannot tell their own mistakes (4xx) from server faults (5xx), which breaks retry logic, alerting and SLAs. |
| **Cost / abuse** | Invalid input is processed instead of being rejected early. |

**Core invariant:** invalid input gets a deterministic **4xx** with a structured `{"error": "..."}` body. It never gets a 5xx or leaks internals. Valid input gets **200** with the documented schema.

## Testing approach and rationale

- **Black-box over HTTP.** The base URL is configurable and nothing from the system under test is imported.
- **Contract, not content.** Tests assert HTTP status, `Content-Type`, JSON shape, types of fields and absence of internal details (`Traceback`, file paths) in errors. **Translated text is never compared**, because AI output is non-deterministic and tied to a model version.
- **Independent tests.** Each test sends its own request and shares no state. The only shared step is a module-level pre-flight check (`GET /languages`) that fails with a clear message if the instance is unreachable or lacks the configured languages.
- **Known defects are kept separate.** Correct-behavior assertions for broken behavior live in `tests/test_known_defects.py`, marked `unittest.expectedFailure`. They are reported as "expected failures", never as passes, and the assertions are never weakened. `QE_STRICT_DEFECTS=1` removes the marker so the real failures show. When a defect is fixed, the test reports "unexpected success", the signal to remove the marker.
- **Why stdlib only:** zero dependencies and fast, reproducible setup. If the suite grows, `pytest` plus `httpx` would be reasonable.

### What is implemented

| Area | Tests |
|---|---|
| Successful en→es translation | 200; `translatedText` is a non-empty string; `source=auto` adds `detectedLanguage {language, confidence}`; list input returns a list of equal length; `alternatives` returns a list of strings; form-encoded request accepted |
| Missing required parameters | `q`, `source`, `target` missing; empty object; `q` null; `q` empty; form-encoded missing `q` → 400 + `error` |
| Unsupported languages | Unknown source, unknown target, `auto` as target, malformed code → 400 + `error` |
| Malformed JSON | Invalid JSON, truncated JSON, empty body, non-object JSON, JSON sent as `text/plain` → 400 + `error` |
| Invalid payload types handled correctly | Non-string `source`/`target` (number, list, object, empty), invalid `format` → 400 + `error` |
| Known defects (separate module) | Non-string `q` and non-integer `alternatives` must return 400; they currently return 500 |

### Not implemented

Oversized payload and character-limit tests, Unicode and control-character edge cases, API-key and rate-limit tests, concurrency tests, and any run against more than the `en` and `es` models.

## Project layout

```
.
├── README.md
├── EXECUTION-RESULTS.md                 # real captured output
├── .gitignore
└── tests/
    ├── config.py                        # environment-driven settings
    ├── client.py                        # urllib helper, pre-flight check
    ├── schemas.py                       # status / JSON-schema / leak assertions
    ├── test_translate_contract.py       # 23 tests that pass
    └── test_known_defects.py            # 8 reproductions of known defects
```

## Configuration

All configuration is external. No credentials are stored in the repo.

| Variable | Default | Description |
|---|---|---|
| `LIBRETRANSLATE_BASE_URL` | `http://127.0.0.1:5000` | Instance under test. |
| `LIBRETRANSLATE_API_KEY` | unset | Added to JSON payloads as `api_key` if set. Only needed if the instance enforces keys. Never commit it. |
| `LIBRETRANSLATE_TIMEOUT` | `30` | Per-request timeout in seconds. |
| `LIBRETRANSLATE_SOURCE_LANG` | `en` | Source language used by the tests. |
| `LIBRETRANSLATE_TARGET_LANG` | `es` | Target language used by the tests. |
| `QE_STRICT_DEFECTS` | unset | Set to `1` to run known-defect tests without the `expectedFailure` marker. |

## Setup: running a LibreTranslate instance on Windows (Python 3.12 and uv)

These steps were run on this machine. LibreTranslate's declared Python support stops at 3.13, and a dry-run install on Python 3.14 did not resolve, so the **server** uses Python 3.12. The **tests** run on Python 3.14 and only talk to the server over HTTP.

Prerequisite: [uv](https://docs.astral.sh/uv/) (version 0.11.15 was used). `uv` downloads CPython 3.12 into its own user-level store, so no system-wide Python is changed.

```powershell
# 1. Isolated server environment (outside the repo)
uv venv --python 3.12 "$env:USERPROFILE\libretranslate-server"

# 2. Install LibreTranslate (1.10.0 was installed)
uv pip install --python "$env:USERPROFILE\libretranslate-server\Scripts\python.exe" libretranslate

# 3. Force UTF-8 (required on Windows, see note below)
$env:PYTHONUTF8 = "1"

# 4. Start the server. --update-models downloads the en and es models on first start.
& "$env:USERPROFILE\libretranslate-server\Scripts\libretranslate.exe" --host 127.0.0.1 --port 5000 --load-only en,es --update-models
```

Notes from the actual setup:

- **UTF-8 is required.** Without `PYTHONUTF8=1`, the model download failed with `'charmap' codec can't encode character '\u2192'`. The server then started with no models and crashed with `IndexError: list index out of range`. With UTF-8 enabled it started normally.
- **Model initialization:** the first start with `--update-models` downloads the models. It took a few minutes here and was not precisely timed. `--load-only en,es` keeps the download small.
- **Readiness:** the server is ready when `GET /health` and `GET /languages` return 200. `/languages` should list `en` and `es`.
- A `RequestsDependencyWarning` about urllib3 versions is printed at startup. The server worked despite it.
- Run the server in its own terminal and leave it running.

```powershell
curl.exe -s http://127.0.0.1:5000/health
curl.exe -s http://127.0.0.1:5000/languages
```

## Running the tests

No `pip install` is needed. From the repository root, in a second terminal:

```powershell
# Optional: point at a different instance
# $env:LIBRETRANSLATE_BASE_URL = "http://127.0.0.1:5000"

# Everything (31 tests)
python -m unittest discover -s tests -t . -v

# Only the passing contract tests
python -m unittest tests.test_translate_contract -v

# Only the known-defect reproductions
python -m unittest tests.test_known_defects -v

# Known defects as real failures
$env:QE_STRICT_DEFECTS = "1"; python -m unittest tests.test_known_defects
```

Expected output on the instance described above: 23 passes and 8 expected failures (`OK (expected failures=8)`). The captured runs are in [EXECUTION-RESULTS.md](EXECUTION-RESULTS.md). The exit code is 0 while the defects stay "expected"; with `QE_STRICT_DEFECTS=1` it is 1.

## Discovered defects

Found on LibreTranslate 1.10.0, single local instance, no API-key enforcement. Both are reproduced by `tests/test_known_defects.py` (see [EXECUTION-RESULTS.md](EXECUTION-RESULTS.md), run 3).

### DEFECT-1: non-string `q` returns HTTP 500

| | |
|---|---|
| **Request** | `POST /translate` with `{"q": 123, "source": "en", "target": "es"}`. Same for `q` as float, boolean, object (`{"a": 1}`) and a list of numbers (`[1, 2]`). |
| **Expected** | HTTP 400 and `{"error": "<message>"}` saying `q` must be a string or a list of strings. |
| **Actual** | HTTP 500 and `{"error": "The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}` |
| **Root cause** (server log) | The handler does not type-check `q`: `TypeError: 'int' object is not iterable`, `'float'`, `'bool'`, and `AttributeError: 'dict' object has no attribute 'split'`. |

Reproduce by hand:

```powershell
curl.exe -s -i -X POST http://127.0.0.1:5000/translate -H "Content-Type: application/json" -d '{\"q\":123,\"source\":\"en\",\"target\":\"es\"}'
```

### DEFECT-2: non-integer `alternatives` returns HTTP 500

| | |
|---|---|
| **Request** | `alternatives` set to `"two"`, `null` or `[1]` with otherwise valid input. |
| **Expected** | HTTP 400 with an `error` message. |
| **Actual** | HTTP 500 with the same generic body as above. |
| **Root cause** (server log) | `ValueError: invalid literal for int()` and `TypeError: int() argument must be ... not 'NoneType'` / `'list'`. |

### Enterprise impact

- **Availability and noise:** any tenant, including a buggy client, can generate HTTP 500s on demand with a single field. 5xx rates trigger alerts and burn error budgets, and in a Kubernetes deployment they can skew readiness or retry behavior and hide real incidents.
- **Retry amplification:** clients and gateways typically retry 5xx. A deterministic bad payload gets replayed, which wastes shared capacity.
- **Contract and SLA:** callers cannot tell their own error from a platform fault, so support load and false escalations go up.
- **Information:** the response body is generic and does not leak a stack trace (the tests check this), but the traceback is written to the server log on every request, so log volume and cost grow with abuse.
- **Fix direction:** validate types at the boundary and return 400. Do this in the application, not by hiding 500s in a proxy.

### Other observations (manual probes only, not automated)

- `format: null` returned 200, and `alternatives: -1` returned 200 (treated as valid).
- A whitespace-only `q` returned 200. An empty `q` returns 400 with the message "missing q parameter", which is misleading.
- `GET /languages` lists each language as a target for itself (`en` → `en`).
- Malformed-JSON and empty-body errors return a generic Werkzeug message ("The browser (or proxy) sent a request that this server could not understand."), which is not helpful to API consumers.

## Kubernetes multi-replica deployment: risks and safeguards

Flag names below come from `libretranslate --help` on version 1.10.0. Behavior in a cluster has **not** been tested here.

| Risk | Why it matters | Safeguard |
|---|---|---|
| **Shared API-key state** | With `--api-keys`, keys live in a local SQLite file (`--api-keys-db-path`). Each replica would have its own copy, so a key created or revoked on one pod is unknown or still valid on others. Replicas can also fail on a read-only or ephemeral filesystem. | Use a single source of truth, `--api-keys-remote` (central key service), or a shared, backed-up store. Test key add/revoke propagation across replicas. |
| **Distributed rate limiting** | `--req-limit` uses `--req-limit-storage`, which is in-memory by default. Each pod counts separately, so the real limit becomes `limit × replicas` and shifts as the pods scale. | Point `--req-limit-storage` (and `--shared-storage`) at a shared Redis. Alternatively enforce limits at the ingress/gateway too. Test that N requests across replicas hit the limit once. |
| **Tenant isolation** | A noisy tenant can starve others: translation is CPU-heavy and shared. Per-key limits are only as good as the shared state above. Unvalidated input (DEFECT-1/2) is a cheap abuse vector. | Per-tenant keys and limits, `--char-limit` and `--batch-limit`, ingress rate limits, separate deployments or namespaces for high-value tenants, and tests that one tenant's flood does not degrade another's latency. |
| **Readiness and liveness** | A pod can listen on its port before models finish loading, and `--update-models` can download models at startup. Traffic hitting such a pod gets errors or timeouts. | Readiness probe on `GET /health` after models are loaded, a `startupProbe` with a generous timeout, and a liveness probe that does not restart pods during a normal model load. Prefer models baked in at build time (see CI/CD). |
| **Routing** | Round-robin routing sends retries to a different replica and surfaces any per-pod divergence (keys, limits, model versions). `--trust-forwarded-for` is needed to rate-limit by real client IP behind an ingress, and must only be enabled behind a trusted proxy. | Keep replicas identical (same image and model version), pin the version, configure `--trust-forwarded-for` only behind a trusted ingress, and use rolling updates with `maxUnavailable: 0`. |
| **Resource contention** | Translation is CPU- and memory-heavy, and `--threads` controls concurrency per pod. Without limits, a pod can be OOM-killed or starve its neighbors, and CPU throttling shows up as timeouts and intermittent 5xx. | Set CPU and memory requests/limits from load tests. Tune `--threads` to the CPU limit. Use HPA on CPU or latency, PodDisruptionBudgets, and `--load-only` to cut memory per pod. |

## One application code change to improve testability: request ID

**Change:** in the Flask app, add a `before_request` hook that reads `X-Request-ID` from the request or generates a UUID. Echo it as an `X-Request-ID` response header, and include it in every log line, including the traceback for unhandled exceptions.

**Rationale:**
- A black-box test that hits a 500 (like DEFECT-1) can print the response's request ID, and the engineer can find the exact server traceback in the logs with one search instead of guessing by timestamp.
- Tests can assert that every response, including 400s and 500s, carries the header. That is a cheap, deterministic, text-independent check.
- It works across replicas, since the ID travels with the request, and it is the first thing needed for the production troubleshooting below.
- It is small and low-risk: no change to the response body or existing behavior.

This is a proposal only. LibreTranslate's source was not modified.

## CI/CD: avoiding repeated model downloads

Model downloads are slow, bandwidth-heavy and depend on an external index, so they should never happen on every pipeline run or pod start.

1. **Prebuilt, versioned image (preferred).** A scheduled or on-change job builds an image: pinned `libretranslate` version, models downloaded once (`--update-models` or `--force-update-models` at build time), only the needed languages. Tag it with the LibreTranslate version and a model-set hash (for example `libretranslate:1.10.0-models-en-es-<hash>`), and push it to the internal registry. CI and Kubernetes both use this image, so test and production match.
2. **Versioned model artifacts (alternative).** Store the model files as a versioned artifact (object storage or the artifact registry), and mount or copy them at startup, for example from an init container or a read-only volume. Updating models then means publishing a new artifact version.
3. **CI cache.** If neither is available, cache the model directory keyed by the model-set hash and the LibreTranslate version.
4. **Pipeline shape:**
   1. Build or pull the pinned image (cached by tag).
   2. Start the container and poll `GET /health` until ready (with timeout).
   3. Run `python -m unittest discover -s tests -t .` with `LIBRETRANSLATE_BASE_URL` set.
   4. Publish the output as a build artifact.
   5. Tear down the container.
5. **Gating:** run the contract tests as a blocking gate. Run the known-defect module as a non-blocking report until fixed, then remove the markers so regressions block. Add a scheduled job that rebuilds the image and re-runs the suite to catch model or dependency drift.
6. **Credentials:** API keys come from the CI secret store as environment variables, never from the repo or the image.

## Production troubleshooting: intermittent HTTP 500 despite green CI

Green CI means the tested inputs, on a single instance, worked. Intermittent production 500s point to something CI does not exercise.

1. **Scope it.** Which endpoint, tenant, replica/pod, version and time window? Is it correlated with a deploy, a scale event, a model update or traffic spikes? Compare 5xx rate by pod to see whether it is one replica or all.
2. **Get a concrete request.** Take the request ID (see the code change above) or trace ID from a failed call and pull the matching server log and traceback. A `TypeError` on a specific field points at input validation (DEFECT-1/2 type). `MemoryError`, a worker kill or a timeout points at resources.
3. **Classify the cause:**
   - **Input-dependent:** the failing payloads share a shape not covered by tests, such as wrong types, large or odd Unicode, or batch size. Replay the request against a staging copy.
   - **Resource-dependent:** check pod OOMKills, restarts, CPU throttling and latency against limits. Failures that rise with load suggest contention or thread exhaustion.
   - **Replica-dependent:** check for a pod with a different image, model set or config, or one that was routed traffic before it was ready (readiness probes).
   - **Dependency-dependent:** shared Redis or key-store errors or timeouts, or a rate-limiter backend failure.
4. **Mitigate first.** Roll back, scale out or add rate limits to stop the bleeding, then fix the cause.
5. **Close the loop.** Add the failing payload to the suite (as a regression test, or a known-defect test if not yet fixed), add alerting on 5xx by pod and endpoint, and keep error logs correlated by request ID.

I did not run this against a production system; it is the proposed approach.

## Known limitations

- **Single local instance.** All results come from one LibreTranslate 1.10.0 process on Windows with only the `en` and `es` models. No multi-replica, Kubernetes, shared storage or load behavior was tested.
- **No authentication.** The instance does not enforce API keys, so key handling is untested. `LIBRETRANSLATE_API_KEY` support exists in the helper but has not been exercised.
- **Coverage is deliberately narrow:** payload validation on `/translate` only. No oversized input, character limits, Unicode edge cases, rate limits, file translation, or other endpoints.
- **Defect tests rely on `expectedFailure`.** The run exits 0 even with open defects, so the "expected failures" count must be reviewed. Use strict mode to see the failures.
- **Server runtime differs from the test runtime** (Python 3.12 vs 3.14) because LibreTranslate's dependencies do not support 3.14. This does not affect the black-box tests.
- **Public mirrors were not used.** `libretranslate.com` requires an API key. `translate.cutie.dating` timed out and `translate.fedilab.app` returned 403 when probed on 2026-12-10.
- Timing is not asserted anywhere, so slow responses would not fail a test (except by the request timeout).
