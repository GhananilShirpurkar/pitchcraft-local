"""Sequential local quality evaluation, distinct from offline deterministic tests."""

import argparse
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from pitchcraft.config import Config, load_config
from pitchcraft.errors import PitchCraftError
from pitchcraft.generator import Document, DraftAdapter, generate
from pitchcraft.ollama_client import OllamaAdapter
from pitchcraft.outputs import write_outputs

DATA = Path(__file__).with_name("briefs.json")


def arithmetic_agrees(document: Document) -> bool:
    """Independent reference arithmetic from saved scope and configured rate inputs."""
    c, q = document.configuration, document.quotation
    rates = {service.id: service.hourly_rate for service in c.services}
    quantum = Decimal("1") if c.currency == "JPY" else Decimal("0.01")
    default = q.cli_rate_override if q.cli_rate_override is not None else c.default_hourly_rate
    minimum, maximum = Decimal(0), Decimal(0)
    complete = True
    if len(q.lines) != len(document.proposal.scope):
        return False
    for item, line in zip(document.proposal.scope, q.lines, strict=True):
        if item.service_id not in rates or not item.can_price:
            complete = False
            if any(
                value is not None
                for value in (line.hourly_rate, line.minimum_cost, line.maximum_cost)
            ):
                return False
            continue
        rate = rates[item.service_id] if rates[item.service_id] is not None else default
        low = (item.hours.minimum * rate).quantize(quantum, rounding=ROUND_HALF_UP)
        high = (item.hours.maximum * rate).quantize(quantum, rounding=ROUND_HALF_UP)
        if (line.hourly_rate, line.minimum_cost, line.maximum_cost) != (rate, low, high):
            return False
        minimum += low
        maximum += high
    return (
        (q.priced_subtotal_minimum, q.priced_subtotal_maximum) == (minimum, maximum)
        and q.complete == complete
        and (q.total_minimum, q.total_maximum) == ((minimum, maximum) if complete else (None, None))
    )


def evaluate_case(
    case: dict[str, Any], config: Config, adapter: DraftAdapter
) -> tuple[dict[str, Any], Document | None]:
    base = {
        "id": case["id"],
        "unsupported_claims_review": None,
        "manual_review_checklist": case["manual_review"],
    }
    try:
        case_config = (
            Config.model_validate({**config.model_dump(), "currency": case["currency"]})
            if "currency" in case
            else config
        )
        document = generate(case["brief"], case_config, adapter)
        actual = {item.service_id for item in document.proposal.scope if item.service_id}
        expected = set(case["expected_service_ids"])
        flagged = (
            any(item.review_required for item in document.proposal.scope)
            or bool(document.proposal.human_review_flags)
            or not document.quotation.complete
        )
        return {
            **base,
            "schema_valid": True,
            "attempts": document.attempts,
            "latency_seconds": document.inference_seconds,
            "fully_priced": document.quotation.complete,
            "flagged_for_review": flagged,
            "service_exact_match": actual == expected,
            "actual_service_ids": sorted(actual),
            "expected_service_ids": sorted(expected),
            "pricing_agrees": arithmetic_agrees(document),
            "questions_present_when_expected": not case["requires_questions"]
            or bool(document.proposal.unanswered_questions),
            "unpriced_present_when_expected": not case["requires_unpriced"]
            or not document.quotation.complete,
        }, document
    except PitchCraftError as error:
        return {**base, "schema_valid": None, "generation_error": str(error)}, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("pitchcraft.yaml"))
    parser.add_argument("--limit", type=int, default=1, help="Cases to run sequentially")
    parser.add_argument(
        "--dry-run", action="store_true", help="Validate dataset only; no model call"
    )
    parser.add_argument("--output", type=Path, default=Path("evals/results.json"))
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")
    try:
        cases = json.loads(DATA.read_text(encoding="utf-8"))
        assert len(cases) >= 25 and len({case["id"] for case in cases}) == len(cases)
        if args.limit > len(cases):
            parser.error(f"--limit must be between 1 and {len(cases)}")
        for case in cases:
            assert case["brief"].strip() and isinstance(case["expected_service_ids"], list)
        if args.dry_run:
            print(f"Validated {len(cases)} synthetic cases. No inference or quality benchmark ran.")
            return 0
        config = load_config(args.config)
        if args.output.exists():
            parser.error("Evaluation output exists; choose a new --output path")
        results = []
        adapter = OllamaAdapter(config.inference)
        try:
            adapter.check_ready()
            for case in cases[: args.limit]:
                print(f"Evaluating {case['id']} locally…", flush=True)
                result, document = evaluate_case(case, config, adapter)
                if document is not None:
                    path = args.output.parent / args.output.stem / f"{case['id']}.md"
                    write_outputs(document, path)
                    result["proposal_path"] = str(path)
                results.append(result)
        finally:
            adapter.close()
        report = {
            "model": config.inference.model,
            "case_count": len(results),
            "fully_priced_count": sum(1 for row in results if row.get("fully_priced")),
            "flagged_for_review_count": sum(1 for row in results if row.get("flagged_for_review")),
            "quality_note": "Unsupported claims and effort realism require human review; "
            "passing schema does not imply correct content.",
            "results": results,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(report, indent=2) + "\n")
        print(f"Saved {args.output}; inspect every proposal and fill manual review labels.")
        checks = (
            "schema_valid",
            "service_exact_match",
            "pricing_agrees",
            "questions_present_when_expected",
            "unpriced_present_when_expected",
        )
        return 0 if all(all(row.get(key, False) for key in checks) for row in results) else 1
    except (PitchCraftError, OSError, ValueError, AssertionError):
        print("Evaluation could not finish. Check config, local Ollama, dataset and output paths.")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
