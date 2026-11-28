"""Claims: one number, one bound fixed beforehand, three outcomes."""

import pytest

from research_loop.claims import claim, judge


def _claims():
    return [
        claim("A", "at least four", "ratio", at_least=4.0, drawn_from="the look gave 8"),
        claim("B", "at most a tenth", "gap", at_most=0.10, drawn_from="the look gave 0.03"),
        claim("C", "exactly none", "count", equals=0, drawn_from="a theorem"),
        claim(
            "D",
            "a band",
            "share",
            at_least=0.2,
            at_most=0.4,
            drawn_from="the look gave 0.3",
            needs={"measure": "cases", "at_least": 200},
        ),
    ]


def test_inside_the_bound_holds_and_the_bound_itself_is_inside():
    verdict = judge(_claims(), {"ratio": 4.0, "gap": 0.10, "count": 0, "share": 0.3, "cases": 200})
    assert (verdict["held"], verdict["failed"], verdict["not_tested"]) == (4, 0, 0)


def test_a_bound_missed_by_a_hair_fails():
    verdict = judge(
        _claims(), {"ratio": 3.9999, "gap": 0.10003, "count": 1, "share": 0.41, "cases": 500}
    )
    assert verdict["failed"] == 4 and verdict["outcomes"]["B"]["value"] == 0.10003


def test_too_little_behind_a_claim_or_no_number_is_not_tested():
    verdict = judge(_claims(), {"ratio": 5, "count": 0, "share": 0.9, "cases": 199})
    assert verdict["outcomes"]["B"]["outcome"] == "not tested"
    assert verdict["outcomes"]["D"]["outcome"] == "not tested"  # not failed: too few cases
    assert (verdict["held"], verdict["failed"], verdict["not_tested"]) == (2, 0, 2)


def test_a_claim_must_say_its_bound_and_where_it_came_from():
    with pytest.raises(ValueError):
        claim("A", "something", "m", drawn_from="a look")
    with pytest.raises(ValueError):
        claim("A", "something", "m", at_least=1, drawn_from=" ")
    with pytest.raises(ValueError):
        claim("A", "something", "m", at_least=2, at_most=1, drawn_from="a look")
    with pytest.raises(ValueError):
        judge([_claims()[0], _claims()[0]], {})
