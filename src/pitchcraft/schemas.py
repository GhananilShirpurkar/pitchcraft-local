"""Bounded, validated model output. Monetary fields never enter the draft schema."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Text = Annotated[str, Field(min_length=1, max_length=600)]
Short = Annotated[str, Field(min_length=1, max_length=160)]
Texts = Annotated[list[Text], Field(max_length=12)]
Hours = Annotated[Decimal, Field(ge=0, le=10000, max_digits=7, decimal_places=2)]
Rate = Annotated[Decimal, Field(ge=0, le=100000, max_digits=8, decimal_places=2)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, validate_assignment=True)


class HourRange(StrictModel):
    minimum: Hours
    maximum: Hours

    @model_validator(mode="after")
    def ordered(self) -> "HourRange":
        if self.minimum > self.maximum:
            raise ValueError("minimum hours must not exceed maximum hours")
        return self


class ScopeItem(StrictModel):
    description: Text
    deliverables: Annotated[list[Text], Field(min_length=1, max_length=8)]
    service_id: Annotated[str, Field(min_length=1, max_length=64)] | None
    hours: HourRange
    rationale: Text
    confidence: Literal["low", "medium", "high"]
    can_price: bool
    review_required: bool
    review_reason: Text | None

    @model_validator(mode="after")
    def review_consistency(self) -> "ScopeItem":
        if self.review_required and self.review_reason is None:
            raise ValueError("review_reason is required when review_required is true")
        return self


class Phase(StrictModel):
    name: Short
    duration: Short
    description: Text


class Proposal(StrictModel):
    title: Short
    client_name: Short | None
    executive_summary: Text
    objectives: Annotated[list[Text], Field(min_length=1, max_length=12)]
    scope: Annotated[list[ScopeItem], Field(min_length=1, max_length=16)]
    timeline: Annotated[list[Phase], Field(max_length=8)]
    assumptions: Texts
    exclusions: Texts
    risks: Texts
    unanswered_questions: Texts
    next_steps: Annotated[list[Text], Field(min_length=1, max_length=8)]
    human_review_flags: Texts

    @model_validator(mode="after")
    def total_effort_limit(self) -> "Proposal":
        if sum(item.hours.maximum for item in self.scope) > 10000:
            raise ValueError("total maximum effort cannot exceed 10000 hours")
        return self
