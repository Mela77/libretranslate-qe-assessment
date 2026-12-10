# Execution Results

All output below was captured from real runs on **2026-12-10** against a live LibreTranslate instance. This file replaces an earlier version that had inaccuracies (see [Corrections](#corrections-to-the-earlier-version)). The only edits to captured output are the redaction of the local repository path to `<repo>` and the filtering explicitly stated for each run.

## Environment

| Item | Value |
|---|---|
| OS | Windows (NT 10.0.26100) |
| Test runner | Python 3.14.6 (`unittest`, `urllib`; no third-party packages) |
| System under test | LibreTranslate **1.10.0** (pinned in `server-requirements.txt`) |
| Key server dependencies | argos-translate-lt 1.12.1, ctranslate2 4.9.2, Flask 2.2.5, Werkzeug 2.3.8, requests 2.31.0, urllib3 2.8.0, numpy 1.26.4, waitress 2.1.2 |
| Server runtime | CPython 3.12.13 in a `uv` virtual environment |
| Server command | `libretranslate --host 127.0.0.1 --port 5000 --load-only en,es --update-models`, started with `PYTHONUTF8=1` |
| Base URL | `http://127.0.0.1:5000` (the default) |
| Environment variables on the test side | None for runs 1, 2, 4 and the fault-injection runs (except those named there). Run 3 sets `QE_STRICT_DEFECTS=1`. |
| Credentials | None. The instance does not enforce API keys. |

Server dependency versions are from `uv pip list` on the server environment used for these runs. `uv pip install --dry-run -r server-requirements.txt` against that environment reported "Would make no changes".

## Summary

| Run | Command | Tests | Result |
|---|---|---|---|
| 1. Contract tests | `python -m unittest tests.test_translate_contract -v` | 23 | **23 passed**, exit 0 |
| 2. Known defects (default) | `python -m unittest tests.test_known_defects -v` | 16 | **8 passed** (current behaviour = documented HTTP 500) and **8 expected failures** (correct behaviour not yet delivered), exit 0 |
| 3. Known defects (strict) | `$env:QE_STRICT_DEFECTS = "1"; python -m unittest tests.test_known_defects` | 16 | 8 passed, **8 FAILED** (correct-behaviour tests), exit 1 |
| 4. Full suite | `python -m unittest discover -s tests -t . -v` | 39 | `OK (expected failures=8)`, exit 0 |
| 5. Fault injection (503, connection reset, hang) | see below | 16 each | **FAILED** in all three, exit 1 |

**How to read this:**
- Each known defect has two tests. The `*_current_behaviour` test is a normal test: it passes only for the exact documented signature (HTTP 500 and a JSON body whose only key is `error`). The `*_expected_behaviour` test asserts the correct behavior and is marked as an expected failure.
- "OK (expected failures=8)" therefore means: the defects are still present exactly as documented, and nothing else is wrong. It does **not** mean the defects are fixed.
- `expectedFailure` accepts any exception, so the current-behaviour tests are what stop outages from hiding behind it. Run 5 shows this.
- When a defect is fixed, the current-behaviour test fails and the expected-behaviour test reports "unexpected success".

## Run 1: contract tests (all pass)

```powershell
python -m unittest tests.test_translate_contract -v
```

```
test_invalid_format_returns_400 (tests.test_translate_contract.InvalidPayloadTypeTests.test_invalid_format_returns_400) ... ok
test_non_string_language_codes_return_400 (tests.test_translate_contract.InvalidPayloadTypeTests.test_non_string_language_codes_return_400) ... ok
test_empty_body_returns_400 (tests.test_translate_contract.MalformedRequestTests.test_empty_body_returns_400) ... ok
test_json_sent_as_plain_text_is_rejected_as_client_error (tests.test_translate_contract.MalformedRequestTests.test_json_sent_as_plain_text_is_rejected_as_client_error) ... ok
test_malformed_json_returns_400 (tests.test_translate_contract.MalformedRequestTests.test_malformed_json_returns_400) ... ok
test_non_object_json_returns_400 (tests.test_translate_contract.MalformedRequestTests.test_non_object_json_returns_400) ... ok
test_truncated_json_returns_400 (tests.test_translate_contract.MalformedRequestTests.test_truncated_json_returns_400) ... ok
test_empty_object_returns_400 (tests.test_translate_contract.MissingParameterTests.test_empty_object_returns_400) ... ok
test_empty_q_returns_400 (tests.test_translate_contract.MissingParameterTests.test_empty_q_returns_400) ... ok
test_form_encoded_missing_q_returns_400 (tests.test_translate_contract.MissingParameterTests.test_form_encoded_missing_q_returns_400) ... ok
test_missing_q_returns_400 (tests.test_translate_contract.MissingParameterTests.test_missing_q_returns_400) ... ok
test_missing_source_returns_400 (tests.test_translate_contract.MissingParameterTests.test_missing_source_returns_400) ... ok
test_missing_target_returns_400 (tests.test_translate_contract.MissingParameterTests.test_missing_target_returns_400) ... ok
test_null_q_returns_400 (tests.test_translate_contract.MissingParameterTests.test_null_q_returns_400) ... ok
test_alternatives_returns_list_of_strings (tests.test_translate_contract.TranslateSuccessTests.test_alternatives_returns_list_of_strings) ... ok
test_english_to_spanish_returns_200_and_schema (tests.test_translate_contract.TranslateSuccessTests.test_english_to_spanish_returns_200_and_schema) ... ok
test_form_encoded_request_is_accepted (tests.test_translate_contract.TranslateSuccessTests.test_form_encoded_request_is_accepted) ... ok
test_list_input_returns_list_of_equal_length (tests.test_translate_contract.TranslateSuccessTests.test_list_input_returns_list_of_equal_length) ... ok
test_source_auto_returns_detected_language_schema (tests.test_translate_contract.TranslateSuccessTests.test_source_auto_returns_detected_language_schema) ... ok
test_auto_as_target_returns_400 (tests.test_translate_contract.UnsupportedLanguageTests.test_auto_as_target_returns_400) ... ok
test_malformed_language_code_returns_400 (tests.test_translate_contract.UnsupportedLanguageTests.test_malformed_language_code_returns_400) ... ok
test_unsupported_source_returns_400 (tests.test_translate_contract.UnsupportedLanguageTests.test_unsupported_source_returns_400) ... ok
test_unsupported_target_returns_400 (tests.test_translate_contract.UnsupportedLanguageTests.test_unsupported_target_returns_400) ... ok

----------------------------------------------------------------------
Ran 23 tests in 0.447s

OK
```

## Run 2: known defects, default mode

```powershell
python -m unittest tests.test_known_defects -v
```

```
test_defect1_boolean_q_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_boolean_q_current_behaviour) ... ok
test_defect1_boolean_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_boolean_q_expected_behaviour) ... expected failure
test_defect1_float_q_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_float_q_current_behaviour) ... ok
test_defect1_float_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_float_q_expected_behaviour) ... expected failure
test_defect1_integer_q_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_integer_q_current_behaviour) ... ok
test_defect1_integer_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_integer_q_expected_behaviour) ... expected failure
test_defect1_list_of_numbers_q_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_list_of_numbers_q_current_behaviour) ... ok
test_defect1_list_of_numbers_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_list_of_numbers_q_expected_behaviour) ... expected failure
test_defect1_object_q_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_object_q_current_behaviour) ... ok
test_defect1_object_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_object_q_expected_behaviour) ... expected failure
test_defect2_list_alternatives_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_list_alternatives_current_behaviour) ... ok
test_defect2_list_alternatives_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_list_alternatives_expected_behaviour) ... expected failure
test_defect2_null_alternatives_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_null_alternatives_current_behaviour) ... ok
test_defect2_null_alternatives_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_null_alternatives_expected_behaviour) ... expected failure
test_defect2_string_alternatives_current_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_string_alternatives_current_behaviour) ... ok
test_defect2_string_alternatives_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_string_alternatives_expected_behaviour) ... expected failure

----------------------------------------------------------------------
Ran 16 tests in 0.332s

OK (expected failures=8)
```

## Run 3: known defects, strict mode (the real defect evidence)

```powershell
$env:QE_STRICT_DEFECTS = "1"
python -m unittest tests.test_known_defects
```

Filtered for brevity with `Select-String -Pattern "^(FAIL:|AssertionError|Ran |FAILED|OK|[F.]+$)"`. The full traceback blocks are not shown. The first line is the progress string (`.` = pass, `F` = fail). Exit code 1.

```
.F.F.F.F.F.F.F.F
FAIL: test_defect1_boolean_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_boolean_q_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect1_float_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_float_q_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect1_integer_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_integer_q_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect1_list_of_numbers_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_list_of_numbers_q_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect1_object_q_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect1_object_q_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect2_list_alternatives_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_list_alternatives_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect2_null_alternatives_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_null_alternatives_expected_behaviour)
AssertionError: 500 not found in (200, 400) : Expected 200 or 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
FAIL: test_defect2_string_alternatives_expected_behaviour (tests.test_known_defects.KnownDefectTests.test_defect2_string_alternatives_expected_behaviour)
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}
Ran 16 tests in 0.293s
FAILED (failures=8)
```

`alternatives: null` is deliberately checked against "200 or 400", not "must be 400", because either is a reasonable contract. Only a 5xx is wrong.

## Run 4: full suite

```powershell
python -m unittest discover -s tests -t . -v
```

Filtered to the summary (`Get-Content | Select -Last 4`); the per-test lines are the union of runs 1 and 2. Exit code 0.

```
----------------------------------------------------------------------
Ran 39 tests in 0.635s

OK (expected failures=8)
```

## Run 5: infrastructure failures are not concealed

[tools/fault_stub.py](tools/fault_stub.py) answers `GET /languages` like a healthy instance, so the pre-flight check passes, and then breaks `POST /translate`. The known-defect module was run against it in each mode, with `LIBRETRANSLATE_BASE_URL` pointing at the stub (and `LIBRETRANSLATE_TIMEOUT=2` for `hang`). A throw-away Python driver started the stub, ran the module, stopped the stub and filtered the output to progress and summary lines. Progress characters: `F` = failure, `E` = error, `x` = expected failure.

| Stub mode | Progress | Summary | Exit | First error |
|---|---|---|---|---|
| `503` (gateway down) | `FxFxFxFxFxFxFxFx` | `FAILED (failures=8, expected failures=8)` | 1 | `AssertionError: 503 != 500 : Not the documented defect: expected 500, got 503: <html>upstream down</html>` |
| `reset` (connection closed) | `ExExExExExExExEx` | `FAILED (errors=8, expected failures=8)` | 1 | `http.client.RemoteDisconnected: Remote end closed connection without response` |
| `hang` (timeout 2s) | `ExExExExExExExEx` | `FAILED (errors=8, expected failures=8)` | 1 | `TimeoutError: timed out` |

Before the fix, the same 503 scenario ran as `OK (expected failures=8)` with exit 0, which hid the outage. That earlier result came from an inline stub in the previous review, not from a saved run, so it is not reproduced here.

The real server was still healthy afterwards (`GET /health` returned 200).

## Corrections to the earlier version

- It said no environment variables were set for the normal runs, but `PYTHONUTF8=1` had been set in that shell. The runs in this file did not set it, and the test side does not need it.
- The run 3 command was written in Bash style. It is now PowerShell.
- Local Windows paths in tracebacks were committed in the earlier version. They are replaced by `<repo>` here. The earlier commit still contains them in Git history, which was not rewritten.
- The earlier defect tests used `expectedFailure` alone and could hide an outage (shown above). They were restructured as described.
- Run 3 of the earlier version was abbreviated with placeholders. Run 3 here is filtered with a stated command instead.

## Not verified

- Multi-replica, Kubernetes, rate-limiting and API-key behavior. The instance is a single local process with no keys.
- Behavior with languages other than `en` and `es`, large payloads and character limits.
- The server-side exception table in the README comes from earlier manual probes. The server log was not re-collected for this run.
