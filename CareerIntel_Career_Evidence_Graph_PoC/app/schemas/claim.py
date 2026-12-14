from typing import Optional, Literal
import re

from pydantic import BaseModel, Field, ConfigDict, model_validator


ClaimType = Literal[
    "role",
    "achievement",
    "skill",
    "responsibility",
    "credential",
    "education"
]


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


def validate_month(value: Optional[str], field_name: str):
    if value is not None and not re.fullmatch(
        r"\d{4}-(0[1-9]|1[0-2])", value
    ):
        raise ValueError(f"{field_name} must use YYYY-MM format")


def validate_statement(value: str):
    if not value.strip():
        raise ValueError("statement cannot be empty or whitespace")
    return value.strip()


class EvidenceSource(StrictBaseModel):
    document_id: str = Field(min_length=1)
    span_start: int = Field(ge=0)
    span_end: int = Field(ge=0)
    quote: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_span(self):
        if self.span_end < self.span_start:
            raise ValueError("span_end cannot be less than span_start")
        return self


class ClaimProposal(StrictBaseModel):
    type: ClaimType
    statement: str = Field(min_length=1)
    org: Optional[str] = None
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    source: EvidenceSource

    @model_validator(mode="after")
    def validate_claim(self):
        self.statement = validate_statement(self.statement)
        validate_month(self.start_date, "start_date")
        validate_month(self.end_date, "end_date")

        if (
            self.start_date
            and self.end_date
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date cannot be before start_date")

        return self


class ClaimProposalRequest(StrictBaseModel):
    user_id: str = Field(min_length=1)
    claims: list[ClaimProposal] = Field(min_length=1)


class ClaimEditRequest(StrictBaseModel):
    user_id: str = Field(min_length=1)
    changed_by: str = Field(min_length=1)
    change_reason: Optional[str] = None

    statement: Optional[str] = Field(default=None, min_length=1)
    org: Optional[str] = None
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    proficiency: Optional[str] = None

    @model_validator(mode="after")
    def validate_edit(self):
        if self.statement is not None:
            self.statement = validate_statement(self.statement)

        validate_month(self.start_date, "start_date")
        validate_month(self.end_date, "end_date")

        if (
            self.start_date
            and self.end_date
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date cannot be before start_date")

        return self
