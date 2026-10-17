"""Deterministic pricing. Decimal arithmetic; round each line, then sum lines."""

from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field, TypeAdapter

from .config import Config
from .schemas import HourRange, Proposal, Rate, StrictModel


class PriceLine(StrictModel):
    scope_index: int
    service_id: str | None
    hours: HourRange
    hourly_rate: Decimal | None
    minimum_cost: Decimal | None
    maximum_cost: Decimal | None
    missing_information: str | None


class Quotation(StrictModel):
    currency: str
    default_hourly_rate: Rate
    cli_rate_override: Rate | None
    lines: list[PriceLine]
    estimated_hours: HourRange
    complete: bool
    priced_subtotal_minimum: Decimal
    priced_subtotal_maximum: Decimal
    total_minimum: Decimal | None
    total_maximum: Decimal | None
    review_required: bool = Field(default=True)


def quote(proposal: Proposal, config: Config, override: Decimal | None = None) -> Quotation:
    override = TypeAdapter(Rate).validate_python(override) if override is not None else None
    default = config.default_hourly_rate if override is None else override
    services = {s.id: s for s in config.services}
    quantum = Decimal("1") if config.currency == "JPY" else Decimal("0.01")
    lines = []
    for index, item in enumerate(proposal.scope):
        service = services.get(item.service_id)
        rate = None
        missing = None
        if service is None:
            missing = "Match this scope to a configured service and confirm its hours and rate."
        elif not item.can_price:
            missing = (
                item.review_reason or "Confirm requirements and effort before pricing this item."
            )
        else:
            rate = service.hourly_rate if service.hourly_rate is not None else default
        lines.append(
            PriceLine(
                scope_index=index,
                service_id=service.id if service else None,
                hours=item.hours,
                hourly_rate=rate,
                minimum_cost=(item.hours.minimum * rate).quantize(quantum, rounding=ROUND_HALF_UP)
                if rate is not None
                else None,
                maximum_cost=(item.hours.maximum * rate).quantize(quantum, rounding=ROUND_HALF_UP)
                if rate is not None
                else None,
                missing_information=missing,
            )
        )
    minimum = sum(
        (line.minimum_cost for line in lines if line.minimum_cost is not None), Decimal(0)
    )
    maximum = sum(
        (line.maximum_cost for line in lines if line.maximum_cost is not None), Decimal(0)
    )
    complete = all(line.hourly_rate is not None for line in lines)
    return Quotation(
        currency=config.currency,
        default_hourly_rate=default,
        cli_rate_override=override,
        lines=lines,
        estimated_hours=HourRange(
            minimum=sum((i.hours.minimum for i in proposal.scope), Decimal(0)),
            maximum=sum((i.hours.maximum for i in proposal.scope), Decimal(0)),
        ),
        complete=complete,
        priced_subtotal_minimum=minimum,
        priced_subtotal_maximum=maximum,
        total_minimum=minimum if complete else None,
        total_maximum=maximum if complete else None,
    )
