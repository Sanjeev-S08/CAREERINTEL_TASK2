
from psycopg.types.json import Jsonb

from app.database import get_connection


ALLOWED_TRANSITIONS = {
    "provisional": {"approved", "rejected"},
    "approved": {"disputed"},
    "rejected": set(),
    "disputed": set(),
}


def review_claim(
    claim_id: str,
    user_id: str,
    reviewed_by: str,
    decision: str,
    comment: str | None = None,
):
    with get_connection() as conn:
        with conn.cursor() as cur:

            # 1. Lock the claim and verify ownership
            cur.execute(
                """
                SELECT
                    claim_type, statement, org, title,
                    start_date, end_date, proficiency,
                    status, version
                FROM career_claims
                WHERE claim_id = %s AND user_id = %s
                FOR UPDATE;
                """,
                (claim_id, user_id),
            )

            claim = cur.fetchone()

            if claim is None:
                return {"error": "Claim not found"}

            (
                claim_type, statement, org, title,
                start_date, end_date, proficiency,
                current_status, current_version
            ) = claim

            # 2. Validate lifecycle transition
            if decision not in ALLOWED_TRANSITIONS[current_status]:
                return {
                    "error": (
                        f"Invalid transition: "
                        f"{current_status} to {decision}"
                    )
                }

            new_version = current_version + 1

            # 3. Update claim status and version
            cur.execute(
                """
                UPDATE career_claims
                SET status = %s,
                    version = %s,
                    updated_at = NOW()
                WHERE claim_id = %s AND user_id = %s;
                """,
                (decision, new_version, claim_id, user_id),
            )

            # 4. Record review decision
            cur.execute(
                """
                INSERT INTO claim_reviews (
                    claim_id, user_id, decision,
                    reviewed_by, comment
                )
                VALUES (%s, %s, %s, %s, %s);
                """,
                (claim_id, user_id, decision, reviewed_by, comment),
            )

            # 5. Save new claim revision
            cur.execute(
                """
                INSERT INTO claim_revisions (
                    claim_id, user_id, version,
                    claim_type, statement, org, title,
                    start_date, end_date, proficiency,
                    status, changed_by, change_reason
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                );
                """,
                (
                    claim_id, user_id, new_version,
                    claim_type, statement, org, title,
                    start_date, end_date, proficiency,
                    decision, reviewed_by, comment,
                ),
            )

            # 6. Record event for approved/disputed claims
            if decision in {"approved", "disputed"}:
                cur.execute(
                    """
                    INSERT INTO event_outbox (
                        user_id, claim_id, event_type, payload
                    )
                    VALUES (%s, %s, 'claim.changed', %s);
                    """,
                    (
                        user_id,
                        claim_id,
                        Jsonb({
                            "claim_id": str(claim_id),
                            "user_id": user_id,
                            "status": decision,
                            "version": new_version,
                        }),
                    ),
                )

        conn.commit()

    return {
        "claim_id": str(claim_id),
        "user_id": user_id,
        "previous_status": current_status,
        "status": decision,
        "version": new_version,
    }
