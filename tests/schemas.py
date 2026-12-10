"""Response contract checks. Translated text is never compared, only its shape."""

LEAK_MARKERS = ("Traceback", 'File "', "site-packages", '.py", line')


def assert_json(tc, resp):
    tc.assertIn("application/json", resp.content_type.lower(), f"Content-Type was {resp.content_type!r}")
    tc.assertIsNotNone(resp.json, f"Body is not valid JSON: {resp.text[:200]!r}")
    tc.assertIsInstance(resp.json, dict, "JSON body should be an object")
    return resp.json


def assert_translation_success(tc, resp, expect_list=False):
    tc.assertEqual(resp.status, 200, f"Expected 200, got {resp.status}: {resp.text[:200]}")
    body = assert_json(tc, resp)
    tc.assertIn("translatedText", body)
    text = body["translatedText"]
    if expect_list:
        tc.assertIsInstance(text, list)
        tc.assertTrue(all(isinstance(t, str) for t in text), "every translated item must be a string")
    else:
        tc.assertIsInstance(text, str)
        tc.assertTrue(text.strip(), "translatedText must not be empty")
    return body


def assert_error(tc, resp, status=400):
    """Validation errors: exact status, JSON body with a non-empty `error` string, no internal details."""
    tc.assertEqual(resp.status, status, f"Expected {status}, got {resp.status}: {resp.text[:200]}")
    body = assert_json(tc, resp)
    tc.assertIn("error", body)
    tc.assertIsInstance(body["error"], str)
    tc.assertTrue(body["error"].strip(), "error message must not be empty")
    for marker in LEAK_MARKERS:
        tc.assertNotIn(marker, resp.text, f"response leaks internal detail ({marker!r})")
    return body
