
from typing import Literal, Optional

from pydantic import BaseModel, Field


ReviewDecision = Literal["approved", "rejected", "disputed"]


class ClaimReviewRequest(BaseModel):
    user_id: str = Field(min_length=1)
    reviewed_by: str = Field(min_length=1)
    decision: ReviewDecision
    comment: Optional[str] = None
class BatchClaimReviewRequest(BaseModel):
    user_id: str = Field(min_length=1)
    reviewed_by: str = Field(min_length=1)
    claim_ids: list[str] = Field(min_length=1)
    comment: Optional[str] = None
class DuplicateReviewRequest(BaseModel):
    user_id: str = Field(min_length=1)
    reviewed_by: str = Field(min_length=1)
    decision: Literal["confirmed_duplicate", "not_duplicate"]