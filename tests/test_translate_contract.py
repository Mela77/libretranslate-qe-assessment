"""Contract tests for POST /translate that currently PASS: success path and correctly handled invalid input."""
import unittest
import urllib.parse

from tests import client, schemas
from tests.client import drop, translate, valid_payload


def setUpModule():
    client.require_service()


class TranslateSuccessTests(unittest.TestCase):
    def test_english_to_spanish_returns_200_and_schema(self):
        body = schemas.assert_translation_success(self, translate(valid_payload()))
        self.assertNotIn("detectedLanguage", body)

    def test_source_auto_returns_detected_language_schema(self):
        resp = translate(valid_payload(source="auto"))
        body = schemas.assert_translation_success(self, resp)
        detected = body.get("detectedLanguage")
        self.assertIsInstance(detected, dict)
        self.assertIsInstance(detected.get("language"), str)
        self.assertIsInstance(detected.get("confidence"), (int, float))

    def test_list_input_returns_list_of_equal_length(self):
        resp = translate(valid_payload(q=["Hello", "Good morning"]))
        body = schemas.assert_translation_success(self, resp, expect_list=True)
        self.assertEqual(len(body["translatedText"]), 2)

    def test_alternatives_returns_list_of_strings(self):
        body = schemas.assert_translation_success(self, translate(valid_payload(alternatives=2)))
        self.assertIsInstance(body.get("alternatives"), list)
        self.assertTrue(all(isinstance(a, str) for a in body["alternatives"]))

    def test_form_encoded_request_is_accepted(self):
        raw = urllib.parse.urlencode(drop(valid_payload(), "format")).encode()
        resp = translate(raw=raw, content_type="application/x-www-form-urlencoded")
        schemas.assert_translation_success(self, resp)


class MissingParameterTests(unittest.TestCase):
    def test_missing_q_returns_400(self):
        schemas.assert_error(self, translate(drop(valid_payload(), "q")))

    def test_missing_source_returns_400(self):
        schemas.assert_error(self, translate(drop(valid_payload(), "source")))

    def test_missing_target_returns_400(self):
        schemas.assert_error(self, translate(drop(valid_payload(), "target")))

    def test_empty_object_returns_400(self):
        schemas.assert_error(self, translate({}))

    def test_null_q_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q=None)))

    def test_empty_q_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q="")))

    def test_form_encoded_missing_q_returns_400(self):
        raw = urllib.parse.urlencode(drop(valid_payload(), "q")).encode()
        schemas.assert_error(self, translate(raw=raw, content_type="application/x-www-form-urlencoded"))


class UnsupportedLanguageTests(unittest.TestCase):
    def test_unsupported_source_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(source="xx")))

    def test_unsupported_target_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(target="xx")))

    def test_auto_as_target_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(target="auto")))

    def test_malformed_language_code_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(target="not a language!")))


class MalformedRequestTests(unittest.TestCase):
    def test_malformed_json_returns_400(self):
        schemas.assert_error(self, translate(raw=b"{oops"))

    def test_truncated_json_returns_400(self):
        schemas.assert_error(self, translate(raw=b'{"q": "Hello", "source": "en"'))

    def test_empty_body_returns_400(self):
        schemas.assert_error(self, translate(raw=b""))

    def test_non_object_json_returns_400(self):
        for raw in (b'["a"]', b'"hello"', b"5", b"null"):
            with self.subTest(body=raw):
                schemas.assert_error(self, translate(raw=raw))

    def test_json_sent_as_plain_text_is_rejected_as_client_error(self):
        resp = translate(raw=b'{"q": "Hello", "source": "en", "target": "es"}', content_type="text/plain")
        schemas.assert_error(self, resp)


class InvalidPayloadTypeTests(unittest.TestCase):
    """Wrong-typed fields that the API already rejects cleanly with 400."""

    def test_non_string_language_codes_return_400(self):
        for field in ("source", "target"):
            for value in (1, ["es"], {}, ""):
                with self.subTest(field=field, value=value):
                    schemas.assert_error(self, translate(valid_payload(**{field: value})))

    def test_invalid_format_returns_400(self):
        for value in ("pdf", 1):
            with self.subTest(format=value):
                schemas.assert_error(self, translate(valid_payload(format=value)))


if __name__ == "__main__":
    unittest.main()
