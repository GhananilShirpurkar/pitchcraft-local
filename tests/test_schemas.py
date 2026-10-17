import pytest
from pydantic import ValidationError

from pitchcraft.schemas import HourRange, Proposal


@pytest.mark.parametrize(
    "low,high",
    [("-1", "2"), ("3", "2"), ("NaN", "2"), ("1", "Infinity"), ("0.001", "2"), ("0", "10001")],
)
def test_hour_ranges(low, high):
    with pytest.raises(ValidationError):
        HourRange(minimum=low, maximum=high)


def test_valid_draft(draft):
    assert Proposal.model_validate(draft).client_name is None
    assert "minimum_cost" not in str(Proposal.model_json_schema())


@pytest.mark.parametrize("field", ["title", "scope", "objectives", "next_steps"])
def test_missing(draft, field):
    del draft[field]
    with pytest.raises(ValidationError):
        Proposal.model_validate(draft)


def test_limits_and_review(draft):
    draft["scope"] *= 10
    with pytest.raises(ValidationError):
        Proposal.model_validate(draft)
    draft["scope"] = draft["scope"][:1]
    draft["scope"][0].update(review_required=True, review_reason=None)
    with pytest.raises(ValidationError):
        Proposal.model_validate(draft)


def test_invented_price_rejected(draft):
    draft["total_cost"] = 1
    with pytest.raises(ValidationError):
        Proposal.model_validate(draft)


def test_empty_scope_rejected(draft):
    draft["scope"] = []
    with pytest.raises(ValidationError):
        Proposal.model_validate(draft)


def test_aggregate_effort_bound(draft):
    for item in draft["scope"]:
        item["hours"] = {"minimum": "1", "maximum": "6000"}
    with pytest.raises(ValidationError):
        Proposal.model_validate(draft)
