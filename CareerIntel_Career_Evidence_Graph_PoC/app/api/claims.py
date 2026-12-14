
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.schemas.claim import ClaimProposalRequest, ClaimEditRequest
from app.schemas.review import (
    ClaimReviewRequest,
    BatchClaimReviewRequest,
)

from app.repositories.claim_repository import (
    create_claim,
    get_claims,
    edit_claim,
)
from app.repositories.review_repository import review_claim


router = APIRouter(prefix="/claims", tags=["Claims"])


# Create claim proposals
@router.post("/proposals")
def create_claim_proposals(request: ClaimProposalRequest):
    results = []

    for claim in request.claims:
        try:
            saved_claim = create_claim(request.user_id, claim)
            results.append({"result": "created", **saved_claim})

        except Exception:
            raise HTTPException(
                status_code=500,
                detail="Could not save claim"
            )

    return {
        "user_id": request.user_id,
        "results": results
    }


# Review a claim
@router.post("/{claim_id}/review")
def review_claim_endpoint(
    claim_id: UUID,
    request: ClaimReviewRequest
):
    result = review_claim(
        claim_id=str(claim_id),
        user_id=request.user_id,
        reviewed_by=request.reviewed_by,
        decision=request.decision,
        comment=request.comment,
    )

    if result.get("error") == "Claim not found":
        raise HTTPException(status_code=404, detail=result["error"])

    if "error" in result:
        raise HTTPException(status_code=409, detail=result["error"])

    return result


# Retrieve claims by user and optional status
@router.get("")
def retrieve_claims(
    user_id: str = Query(min_length=1),
    status: str | None = Query(
        default=None,
        pattern="^(provisional|approved|rejected|disputed)$"
    ),
):
    claims = get_claims(user_id=user_id, status=status)

    return {
        "user_id": user_id,
        "count": len(claims),
        "claims": claims
    }
@router.patch("/{claim_id}")
def edit_claim_endpoint(claim_id: UUID, request: ClaimEditRequest):
    changes = request.model_dump(
        exclude_unset=True,
        exclude={"user_id", "changed_by", "change_reason"},
    )

    result = edit_claim(
        claim_id=str(claim_id),
        user_id=request.user_id,
        changed_by=request.changed_by,
        changes=changes,
        change_reason=request.change_reason,
    )

    if result.get("error") == "Claim not found":
        raise HTTPException(status_code=404, detail=result["error"])

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result

@router.post("/batch-approve")
def batch_approve_claims(request: BatchClaimReviewRequest):
    results = []

    for claim_id in request.claim_ids:
        try:
            parsed_id = UUID(claim_id)
        except ValueError:
            results.append({
                "claim_id": claim_id,
                "result": "failed",
                "reason": "Invalid claim ID"
            })
            continue

        result = review_claim(
            claim_id=str(parsed_id),
            user_id=request.user_id,
            reviewed_by=request.reviewed_by,
            decision="approved",
            comment=request.comment,
        )

        if "error" in result:
            results.append({
                "claim_id": claim_id,
                "result": "failed",
                "reason": result["error"]
            })
        else:
            results.append({
                "claim_id": claim_id,
                "result": "approved",
                "version": result["version"]
            })

    return {
        "user_id": request.user_id,
        "total": len(results),
        "results": results
    }
from app.schemas.review import (
    ClaimReviewRequest,
    BatchClaimReviewRequest,
    DuplicateReviewRequest,
)
from app.repositories.duplicate_repository import (
    get_duplicate_reviews,
    review_duplicate,
)
@router.get("/duplicates")
def list_duplicate_reviews(
    user_id: str = Query(min_length=1),
    status: str = Query(
        default="pending",
        pattern="^(pending|confirmed_duplicate|not_duplicate)$",
    ),
):
    records = get_duplicate_reviews(user_id, status)

    return {
        "user_id": user_id,
        "status": status,
        "count": len(records),
        "duplicates": records,
    }


@router.post("/duplicates/{duplicate_id}/review")
def review_duplicate_endpoint(
    duplicate_id: UUID,
    request: DuplicateReviewRequest,
):
    result = review_duplicate(
        str(duplicate_id),
        request.user_id,
        request.reviewed_by,
        request.decision,
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result