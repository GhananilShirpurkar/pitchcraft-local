from decimal import Decimal

import pytest
from pydantic import ValidationError

from pitchcraft.pricing import quote
from pitchcraft.schemas import Proposal


def test_calculation_and_precedence(config, draft):
    q = quote(Proposal.model_validate(draft), config)
    assert q.total_minimum == Decimal("960.00")
    assert q.total_maximum == Decimal("1440.00")
    q = quote(Proposal.model_validate(draft), config, Decimal("85"))
    assert q.lines[0].hourly_rate == Decimal("90")
    assert q.lines[1].hourly_rate == Decimal("85")
    assert q.total_minimum == Decimal("1040.00")
    assert q.total_maximum == Decimal("1560.00")
    assert q.complete
    assert q.estimated_hours.minimum == 12


def test_decimal_and_rounding(config, draft):
    draft["scope"] = [draft["scope"][1]]
    draft["scope"][0]["hours"] = {"minimum": "0.05", "maximum": "0.15"}
    q = quote(Proposal.model_validate(draft), config, Decimal("0.10"))
    assert q.total_minimum == Decimal("0.01")
    assert q.total_maximum == Decimal("0.02")
    assert isinstance(q.total_minimum, Decimal)


def test_sum_rounded_lines(config, draft):
    draft["scope"] = [draft["scope"][1]] * 2
    for item in draft["scope"]:
        item["hours"] = {"minimum": "0.05", "maximum": "0.05"}
    q = quote(Proposal.model_validate(draft), config, Decimal("0.10"))
    assert q.total_minimum == Decimal("0.02")


@pytest.mark.parametrize(
    "service,can_price", [("unknown", True), (None, True), ("web_development", False)]
)
def test_incomplete(config, draft, service, can_price):
    draft["scope"][1].update(service_id=service, can_price=can_price)
    q = quote(Proposal.model_validate(draft), config)
    assert not q.complete
    assert q.total_minimum is None and q.total_maximum is None
    assert q.priced_subtotal_minimum == Decimal("360.00")
    assert q.lines[1].hourly_rate is None
    assert q.lines[1].missing_information


def test_zero(config, draft):
    for item in draft["scope"]:
        item["hours"] = {"minimum": 0, "maximum": 0}
    q = quote(Proposal.model_validate(draft), config, Decimal(0))
    assert q.complete and q.total_maximum == 0
    assert q.lines[1].hourly_rate == 0


@pytest.mark.parametrize("rate", ["-1", "NaN", "Infinity", "0.001", "100001"])
def test_invalid_override(config, draft, rate):
    with pytest.raises(ValidationError):
        quote(Proposal.model_validate(draft), config, Decimal(rate))


def test_jpy(config, draft):
    config.currency = "JPY"
    draft["scope"] = [draft["scope"][1]]
    draft["scope"][0]["hours"] = {"minimum": "0.05", "maximum": "0.15"}
    q = quote(Proposal.model_validate(draft), config, Decimal("10"))
    assert q.total_minimum == Decimal("1")
    assert q.total_maximum == Decimal("2")


def test_zero_hours_scope_item_with_nonzero_rate(config, draft):
    draft["scope"][0]["hours"] = {"minimum": "0", "maximum": "0"}
    q = quote(Proposal.model_validate(draft), config, Decimal("85"))
    assert q.complete
    assert q.lines[0].hourly_rate == Decimal("90.00")
    assert q.lines[0].minimum_cost == Decimal("0.00")
    assert q.lines[0].maximum_cost == Decimal("0.00")
    assert q.total_minimum == Decimal("680.00")
    assert q.total_maximum == Decimal("1020.00")


@pytest.mark.parametrize("service_id", [None, "nonexistent_service"])
def test_missing_service_id_populates_missing_information(config, draft, service_id):
    draft["scope"][1]["service_id"] = service_id
    q = quote(Proposal.model_validate(draft), config)
    line = q.lines[1]
    assert not q.complete
    assert line.service_id is None
    assert line.hourly_rate is None
    assert line.minimum_cost is None
    assert line.maximum_cost is None
    assert (
        line.missing_information
        == "Match this scope to a configured service and confirm its hours and rate."
    )


@pytest.mark.parametrize(
    ("currency", "expected_min", "expected_max"),
    [
        ("JPY", Decimal("0"), Decimal("1")),
        ("USD", Decimal("0.50"), Decimal("0.83")),
        ("EUR", Decimal("0.50"), Decimal("0.83")),
        ("INR", Decimal("0.50"), Decimal("0.83")),
    ],
)
def test_jpy_vs_non_jpy_quantum_rounding(config, draft, currency, expected_min, expected_max):
    config.currency = currency
    draft["scope"] = [draft["scope"][1]]
    draft["scope"][0]["hours"] = {"minimum": "1.50", "maximum": "2.50"}
    q = quote(Proposal.model_validate(draft), config, Decimal("0.33"))
    assert q.total_minimum == expected_min
    assert q.total_maximum == expected_max
