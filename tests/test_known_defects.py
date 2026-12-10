"""Reproductions of KNOWN DEFECTS in POST /translate.

Every test asserts the CORRECT behaviour: invalid input must return HTTP 400 with a JSON
`{"error": "<message>"}` body, never HTTP 500. The server currently returns 500, so the tests
are marked `expectedFailure` and report as "expected failures" (not passes).
Assertions are never weakened. When a defect is fixed, the test reports "unexpected success",
which is the signal to remove the marker.

Run with QE_STRICT_DEFECTS=1 to drop the marker and see the raw FAIL output.

Root cause (from server logs): the handler does not type-check `q` / `alternatives`, so
unhandled TypeError / AttributeError / ValueError surface as Flask's generic HTTP 500.
"""
import unittest

from tests import client, config, schemas
from tests.client import translate, valid_payload


def setUpModule():
    client.require_service()


def known_defect(test):
    return test if config.STRICT_DEFECTS else unittest.expectedFailure(test)


class NumericQDefectTests(unittest.TestCase):
    """DEFECT-1: non-string `q` returns HTTP 500 instead of 400."""

    @known_defect
    def test_defect1_numeric_q_integer_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q=123)))

    @known_defect
    def test_defect1_numeric_q_float_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q=1.5)))

    @known_defect
    def test_defect1_boolean_q_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q=True)))

    @known_defect
    def test_defect1_object_q_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q={"a": 1})))

    @known_defect
    def test_defect1_list_of_numbers_q_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(q=[1, 2])))


class AlternativesDefectTests(unittest.TestCase):
    """DEFECT-2: non-integer `alternatives` returns HTTP 500 instead of 400."""

    @known_defect
    def test_defect2_string_alternatives_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(alternatives="two")))

    @known_defect
    def test_defect2_null_alternatives_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(alternatives=None)))

    @known_defect
    def test_defect2_list_alternatives_returns_400(self):
        schemas.assert_error(self, translate(valid_payload(alternatives=[1])))


if __name__ == "__main__":
    unittest.main()
