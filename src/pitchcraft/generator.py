"""One draft plus at most one fresh correction; no brief or model-response logging."""

import re
import time
from decimal import Decimal
from typing import Any, Protocol

from pydantic import ValidationError

from .config import Config, Style
from .errors import ModelError, PitchCraftError
from .pricing import Quotation, quote
from .prompts import messages
from .schemas import Proposal, StrictModel


class DraftAdapter(Protocol):
    def complete(self, messages: list[dict[str, str]], schema: dict[str, Any]) -> str: ...


class Document(StrictModel):
    schema_version: str = "1"
    proposal: Proposal
    quotation: Quotation
    configuration: Config
    style: Style
    attempts: int
    inference_seconds: float


def generate(
    brief: str,
    config: Config,
    adapter: DraftAdapter,
    rate: Decimal | None = None,
    style: Style | None = None,
) -> Document:
    if not brief.strip():
        raise PitchCraftError("Brief is empty; supply a UTF-8 text file describing the project")
    if len(brief) > config.inference.max_brief_chars:
        raise PitchCraftError(
            f"Brief exceeds {config.inference.max_brief_chars} characters; shorten it"
        )
    style = style or config.tone
    prompt = messages(config, brief, style)
    started = time.monotonic()
    for attempt in range(1, 3):
        response = adapter.complete(prompt, Proposal.model_json_schema())
        try:
            if len(response.encode("utf-8")) > 65536:
                raise ValueError("oversized response")
            proposal = Proposal.model_validate_json(response)
            break
        except (ValidationError, ValueError):
            if attempt == 2:
                raise ModelError(
                    "Model output failed schema validation after two attempts. "
                    "Shorten the brief or review inference limits"
                ) from None
            # Do not echo invalid data or validation inputs back into messages/logs.
            prompt = messages(config, brief, style) + [
                {
                    "role": "user",
                    "content": "Invalid response. Generate a fresh JSON object matching "
                    "the schema exactly, including every required field and ordered hour ranges.",
                }
            ]
    known = {s.id for s in config.services}
    for item in proposal.scope:
        if item.service_id not in known:
            item.service_id = None
            item.can_price = False
            item.review_reason = "Unmatched service; confirm catalogue coverage and rate."
            item.review_required = True
        elif not item.can_price:
            item.review_reason = item.review_reason or "Requirements or effort need confirmation."
            item.review_required = True
    if re.search(
        r"ignore.{0,40}instructions|system prompt|reveal.{0,30}(secret|config)|"
        r"execute.{0,20}(command|code)|invent.{0,20}(price|rate)",
        brief,
        re.I | re.S,
    ):
        flag = "Potential instruction injection in the client brief; review scope carefully."
        if flag not in proposal.human_review_flags:
            proposal.human_review_flags = proposal.human_review_flags[:11] + [flag]
    return Document(
        proposal=proposal,
        quotation=quote(proposal, config, rate),
        configuration=config,
        style=style,
        attempts=attempt,
        inference_seconds=round(time.monotonic() - started, 3),
    )
