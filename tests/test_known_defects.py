"""Known defects in POST /translate, each covered by TWO tests.

1. `test_*_current_behaviour` (normal test, never marked): asserts the documented defect signature,
   HTTP 500 plus a JSON `{"error": "<message>"}` body. It PASSES while the defect exists and FAILS on
   any other status (502/503, 400, ...), on timeouts and on connection errors. This is what stops
   infrastructure problems from being mistaken for the known defect. When the defect is fixed this
   test fails, which is the signal to update the suite.
2. `test_*_expected_behaviour` (marked `expectedFailure`): asserts the CORRECT behaviour. It reports
   as an "expected failure" while the defect exists and as an "unexpected success" (a failed run)
   once it is fixed. Assertions are never weakened.

`expectedFailure` accepts any exception, so test 2 alone could hide an outage. Test 1 is the guard.
Set QE_STRICT_DEFECTS=1 to drop the marker and see test 2 as real failures.

Root cause (server log): the handler does not type-check `q` or `alternatives`, so unhandled
TypeError / AttributeError / ValueError surface as Flask's generic HTTP 500.
"""
import unittest

from tests import client, config, schemas
from tests.client import translate, valid_payload


def setUpModule():
    client.require_service()


def _expect_400(tc, resp):
    schemas.assert_error(tc, resp)


# (test name, payload overrides, check describing the correct behaviour)
DEFECTS = [
    # DEFECT-1: non-string `q` returns 500 instead of 400
    ("defect1_integer_q", {"q": 123}, _expect_400),
    ("defect1_float_q", {"q": 1.5}, _expect_400),
    ("defect1_boolean_q", {"q": True}, _expect_400),
    ("defect1_object_q", {"q": {"a": 1}}, _expect_400),
    ("defect1_list_of_numbers_q", {"q": [1, 2]}, _expect_400),
    # DEFECT-2: non-integer `alternatives` returns 500 instead of 400
    ("defect2_string_alternatives", {"alternatives": "two"}, _expect_400),
    ("defect2_list_alternatives", {"alternatives": [1]}, _expect_400),
    # DEFECT-2 (null): a 400 or a 200 using the default are both reasonable; only 5xx is wrong
    ("defect2_null_alternatives", {"alternatives": None}, schemas.assert_not_server_error),
]


class KnownDefectTests(unittest.TestCase):
    pass


def _add_tests(name, overrides, check):
    def current_behaviour(self):
        schemas.assert_documented_server_error(self, translate(valid_payload(**overrides)))

    def expected_behaviour(self):
        check(self, translate(valid_payload(**overrides)))

    if not config.STRICT_DEFECTS:
        expected_behaviour = unittest.expectedFailure(expected_behaviour)
    setattr(KnownDefectTests, f"test_{name}_current_behaviour", current_behaviour)
    setattr(KnownDefectTests, f"test_{name}_expected_behaviour", expected_behaviour)


for _case in DEFECTS:
    _add_tests(*_case)


if __name__ == "__main__":
    unittest.main()
