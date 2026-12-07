import json
import runpy
from decimal import Decimal
from pathlib import Path

import pytest

from pitchcraft.errors import ModelError
from pitchcraft.generator import generate

MODULE = runpy.run_path(str(Path(__file__).parents[1] / "evals/evaluate.py"))
arithmetic_agrees = MODULE["arithmetic_agrees"]
evaluate_case = MODULE["evaluate_case"]


@pytest.fixture
def case():
    return {
        "id": "test",
        "brief": "Landing page",
        "expected_service_ids": ["web_design", "web_development"],
        "requires_questions": True,
        "requires_unpriced": False,
        "manual_review": ["Check claims"],
    }


def test_eval_observable_results(config, adapter, case):
    row, doc = evaluate_case(case, config, adapter)
    for field in [
        "schema_valid",
        "service_exact_match",
        "pricing_agrees",
        "questions_present_when_expected",
        "unpriced_present_when_expected",
    ]:
        assert row[field] is True
    assert row["unsupported_claims_review"] is None
    assert doc is not None


@pytest.mark.parametrize("field", ["total_minimum", "priced_subtotal_maximum"])
def test_reference_detects_tampered_totals(config, adapter, field):
    doc = generate("Website", config, adapter)
    setattr(doc.quotation, field, Decimal("1"))
    assert not arithmetic_agrees(doc)


def test_reference_detects_tampered_line(config, adapter):
    doc = generate("Website", config, adapter)
    doc.quotation.lines[0].hourly_rate = Decimal(1)
    assert not arithmetic_agrees(doc)
    doc.quotation.lines.pop()
    assert not arithmetic_agrees(doc)


def test_unpriced_reference_and_labels(config, adapter, draft, case):
    draft["scope"][0]["service_id"] = "animation"
    adapter.complete.return_value = json.dumps(draft)
    case["requires_unpriced"] = True
    row, doc = evaluate_case(case, config, adapter)
    assert row["pricing_agrees"] and row["unpriced_present_when_expected"]
    assert not row["service_exact_match"]
    doc.quotation.lines[0].minimum_cost = Decimal(1)
    assert not arithmetic_agrees(doc)


def test_error_is_not_quality_measure(config, adapter, case):
    adapter.complete.side_effect = ModelError("Unavailable")
    row, doc = evaluate_case(case, config, adapter)
    assert doc is None and row["schema_valid"] is None
    assert row["generation_error"] == "Unavailable"


def test_fixture_dataset(config):
    cases = json.loads((Path(__file__).parents[1] / "evals/briefs.json").read_text())
    known = {service.id for service in config.services}
    assert len(cases) >= 25
    assert len({case["id"] for case in cases}) == len(cases)
    assert {
        "injection",
        "unsupported",
        "ambiguous",
        "conflicting",
        "broad",
        "missing_service_seo",
        "ambiguous_effort_vague_api",
        "currency_jpy",
        "zero_hour_supplied_design",
    } <= {case["id"] for case in cases}
    assert all(set(case["expected_service_ids"]) <= known for case in cases)
    assert all(len(case["brief"]) <= config.inference.max_brief_chars for case in cases)
    assert all(case["manual_review"] for case in cases)


def test_eval_case_currency_override(config, adapter, case):
    case["currency"] = "JPY"
    row, doc = evaluate_case(case, config, adapter)
    assert doc is not None
    assert doc.configuration.currency == "JPY"
    assert row["pricing_agrees"] is True
    assert row["fully_priced"] is True
    assert row["flagged_for_review"] is True


def test_reference_override_and_jpy(config, adapter):
    config.currency = "JPY"
    doc = generate("Website", config, adapter, rate=Decimal("85"))
    assert arithmetic_agrees(doc)


def test_dry_run(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["evaluate.py", "--dry-run"])
    assert MODULE["main"]() == 0
    assert "No inference" in capsys.readouterr().out


def test_missing_information_label(config, adapter, draft, case):
    draft["unanswered_questions"] = []
    adapter.complete.return_value = json.dumps(draft)
    row, _ = evaluate_case(case, config, adapter)
    assert row["questions_present_when_expected"] is False
