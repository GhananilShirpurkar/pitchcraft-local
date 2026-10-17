"""Single Markdown presentation of the canonical, priced document."""

import html
import re

from .generator import Document


def text(value: object) -> str:
    value = html.escape(str(value), quote=False)
    return re.sub(r"([\\`*{}_\[\]()#+.!|>~-])", r"\\\1", value).replace("\n", " ")


def render(document: Document) -> str:
    p, q, c = document.proposal, document.quotation, document.configuration
    lines = [
        f"# {text(p.title)}",
        "",
        "> Draft for review: scope, schedule, effort and pricing require freelancer confirmation.",
        "",
        f"Prepared by {text(c.freelancer_name)} · {text(c.business_name)}",
    ]
    if c.contact:
        lines += [text(c.contact)]
    if p.client_name:
        lines += [f"For: {text(p.client_name)}"]
    lines += ["", "## Executive summary", "", text(p.executive_summary)]

    def section(name: str, items: list[str]) -> None:
        if items:
            lines.extend(["", f"## {name}", ""] + [f"- {text(i)}" for i in items])

    section("Objectives", p.objectives)
    lines += ["", "## Scope and deliverables", ""]
    for index, item in enumerate(p.scope, 1):
        lines += [
            f"### {index}. {text(item.description)}",
            "",
            f"Service: {text(item.service_id or 'Unmatched')} · "
            f"{item.hours.minimum}–{item.hours.maximum} hours · Confidence: {item.confidence}",
            "",
        ]
        lines += [f"- {text(d)}" for d in item.deliverables]
        lines += ["", f"Estimate basis: {text(item.rationale)}"]
        if item.review_required:
            lines += [f"Review required: {text(item.review_reason or 'Confirm scope and effort.')}"]
        lines += [""]
    section("Tentative timeline", [f"{x.name}: {x.duration}. {x.description}" for x in p.timeline])
    lines += [
        "",
        "## Pricing estimate",
        "",
        "Subject to freelancer review and confirmation.",
        "",
        f"Estimated effort: {q.estimated_hours.minimum}–{q.estimated_hours.maximum} hours.",
        "",
        "| Scope | Hours | Rate/hour | Minimum | Maximum |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    precision = 0 if q.currency == "JPY" else 2

    def money(value: object) -> str:
        return f"{q.currency} {value:,.{precision}f}" if value is not None else "Unpriced"

    for line in q.lines:
        rate = (
            f"{q.currency} {line.hourly_rate:.2f}" if line.hourly_rate is not None else "Unpriced"
        )
        lines += [
            f"| {line.scope_index + 1} | {line.hours.minimum}–{line.hours.maximum} | "
            f"{rate} | "
            f"{money(line.minimum_cost)} | {money(line.maximum_cost)} |"
        ]
    if q.complete:
        lines += ["", f"**Estimated total: {money(q.total_minimum)}–{money(q.total_maximum)}**"]
    else:
        lines += [
            "",
            "**INCOMPLETE QUOTATION — a full project price is not available.**",
            "",
            (
                f"Priced scope subtotal only: {money(q.priced_subtotal_minimum)}–"
                f"{money(q.priced_subtotal_maximum)}. Unpriced work is excluded."
            )
            if any(line.hourly_rate is not None for line in q.lines)
            else "No scope items are priced yet. Confirm the information below.",
        ]
        lines += [
            f"- Scope {line.scope_index + 1}: {text(line.missing_information)}"
            for line in q.lines
            if line.missing_information
        ]
    section("Assumptions", p.assumptions)
    section("Exclusions", p.exclusions)
    section("Risks", p.risks)
    section("Open questions", p.unanswered_questions)
    section("Human review flags", p.human_review_flags)
    section("Payment terms", [c.payment_terms])
    section("Revision policy", [c.revision_policy])
    section("Business terms", c.business_terms)
    section("Next steps", p.next_steps)
    lines += [
        "",
        "AI-generated draft: review scope, estimates, facts and terms before sending to a client.",
        "",
    ]
    return "\n".join(lines)
