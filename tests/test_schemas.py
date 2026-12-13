import pytest
from pydantic import ValidationError
from schemas import BugFinding


def make(**kw):
    base = dict(bug_id="BUG-001", file="a.py", function="f", line_start=1, line_end=2,
                category="security", evidence="x", risk_score=50, confidence="high")
    base.update(kw)
    return BugFinding(**base)


def test_valid():
    assert make().risk_score == 50


def test_bad_score():
    with pytest.raises(ValidationError):
        make(risk_score=150)


def test_bad_category():
    with pytest.raises(ValidationError):
        make(category="style")