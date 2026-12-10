# Execution Results

All output below was captured from real runs on **2026-12-10** against a live LibreTranslate instance. Nothing is edited except where a block is explicitly marked as abbreviated.

## Environment

| Item | Value |
|---|---|
| Test runner | Python 3.14.6 (`unittest`, `urllib`; no third-party packages) |
| System under test | LibreTranslate 1.10.0 (argos-translate-lt 1.12.1, Flask 2.2.5, Werkzeug 2.3.8) |
| Server runtime | CPython 3.12.13 in a `uv` virtual environment, Windows |
| Server command | `libretranslate --host 127.0.0.1 --port 5000 --load-only en,es --update-models` (with `PYTHONUTF8=1`) |
| Base URL | `http://127.0.0.1:5000` (the default; no environment variables were set for the normal runs) |
| Credentials | None. The instance does not enforce API keys. |
| Readiness check | `GET /health` returned 200 right after the runs |

## Summary

| Run | Command | Tests | Result |
|---|---|---|---|
| 1. Contract tests | `python -m unittest tests.test_translate_contract -v` | 23 | **23 passed**, exit code 0 |
| 2. Known defects (default) | `python -m unittest tests.test_known_defects -v` | 8 | **8 expected failures** (reproduced defects), exit code 0 |
| 3. Known defects (strict) | `QE_STRICT_DEFECTS=1 python -m unittest tests.test_known_defects` | 8 | **8 FAILED**, exit code 1 (the real defect evidence) |
| 4. Full suite | `python -m unittest discover -s tests -t .` | 31 | `OK (expected failures=8)`, exit code 0 |

**How to read this:**
- "OK" in run 2 and run 4 does **not** mean the defects are absent. The 8 defect tests assert the correct behavior (HTTP 400 with an `error` JSON body). The server returns HTTP 500, and `unittest.expectedFailure` reports that as an "expected failure".
- Run 3 removes that marker. The same assertions fail with `500 != 400`.
- When the server is fixed, run 2 will report "unexpected success", the signal to remove the marker.

## Run 1: contract tests (all pass)

```
> python -m unittest tests.test_translate_contract -v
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
Ran 23 tests in 0.478s

OK
```

Exit code: 0.

## Run 2: known defects, default mode (reproduced, reported as expected failures)

```
> python -m unittest tests.test_known_defects -v
test_defect2_list_alternatives_returns_400 (tests.test_known_defects.AlternativesDefectTests.test_defect2_list_alternatives_returns_400) ... expected failure
test_defect2_null_alternatives_returns_400 (tests.test_known_defects.AlternativesDefectTests.test_defect2_null_alternatives_returns_400) ... expected failure
test_defect2_string_alternatives_returns_400 (tests.test_known_defects.AlternativesDefectTests.test_defect2_string_alternatives_returns_400) ... expected failure
test_defect1_boolean_q_returns_400 (tests.test_known_defects.NumericQDefectTests.test_defect1_boolean_q_returns_400) ... expected failure
test_defect1_list_of_numbers_q_returns_400 (tests.test_known_defects.NumericQDefectTests.test_defect1_list_of_numbers_q_returns_400) ... expected failure
test_defect1_numeric_q_float_returns_400 (tests.test_known_defects.NumericQDefectTests.test_defect1_numeric_q_float_returns_400) ... expected failure
test_defect1_numeric_q_integer_returns_400 (tests.test_known_defects.NumericQDefectTests.test_defect1_numeric_q_integer_returns_400) ... expected failure
test_defect1_object_q_returns_400 (tests.test_known_defects.NumericQDefectTests.test_defect1_object_q_returns_400) ... expected failure

----------------------------------------------------------------------
Ran 8 tests in 0.120s

OK (expected failures=8)
```

Exit code: 0.

## Run 3: known defects, strict mode (actual failures)

PowerShell:

```powershell
$env:QE_STRICT_DEFECTS = "1"
python -m unittest tests.test_known_defects
```

Abbreviated: the middle of the output is omitted, marked with `[...]`, `(...)` and `...`. All 8 failures in the full output end in `AssertionError: 500 != 400 : Expected 400, got 500` (counted in the captured file).

```
FFFFFFFF
======================================================================
FAIL: test_defect2_list_alternatives_returns_400 (tests.test_known_defects.AlternativesDefectTests.test_defect2_list_alternatives_returns_400)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\mpandrea\Documents\QE assesment\libretranslate-qe-assessment\tests\test_known_defects.py", line 65, in test_defect2_list_alternatives_returns_400
    schemas.assert_error(self, translate(valid_payload(alternatives=[1])))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\mpandrea\Documents\QE assesment\libretranslate-qe-assessment\tests\schemas.py", line 29, in assert_error
    tc.assertEqual(resp.status, status, f"Expected {status}, got {resp.status}: {resp.text[:200]}")
    ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}

[... 6 further FAIL blocks of the same form omitted ...]

======================================================================
FAIL: test_defect1_object_q_returns_400 (...)
----------------------------------------------------------------------
Traceback (most recent call last):
  ...
    schemas.assert_error(self, translate(valid_payload(q={"a": 1})))
  ...
AssertionError: 500 != 400 : Expected 400, got 500: {"error":"The server encountered an internal error and was unable to complete your request. Either the server is overloaded or there is an error in the application."}


----------------------------------------------------------------------
Ran 8 tests in 0.179s

FAILED (failures=8)
```

Exit code: 1.

The first line `FFFFFFFF`, the first failure block, the `q={"a": 1}` assertion line and the final lines come from the real output. The `(...)` and `...` markers replace traceback lines that were not copied.

## Run 4: full suite

```
> python -m unittest discover -s tests -t .
xxxxxxxx.......................
----------------------------------------------------------------------
Ran 31 tests in 0.493s

OK (expected failures=8)
```

Exit code: 0. (`x` = expected failure, `.` = pass.)

## Server-side evidence of the root causes

Exception lines from the server's own log, produced while the probe requests were sent before the tests were written:

| Request field | Server exception |
|---|---|
| `q` integer | `TypeError: 'int' object is not iterable` |
| `q` float | `TypeError: 'float' object is not iterable` |
| `q` boolean | `TypeError: 'bool' object is not iterable` |
| `q` object | `AttributeError: 'dict' object has no attribute 'split'` |
| `alternatives` string | `ValueError: invalid literal for int() with base 10: 'two'` |
| `alternatives` null | `TypeError: int() argument must be a string, a bytes-like object or a real number, not 'NoneType'` |
| `alternatives` list | `TypeError: int() argument must be a string, a bytes-like object or a real number, not 'list'` |

The server log was not re-collected after the final test runs, so this table comes from the earlier manual probes. The test runs themselves confirm only the HTTP 500 responses.

## Not verified

- Multi-replica, Kubernetes, rate-limiting and API-key behavior. The instance is a single local process with no keys.
- Behavior with languages other than `en` and `es`.
- Large payloads and character limits.
