from psycopg.types.json import Jsonb
from app.database import get_connection


def create_claim(user_id: str, claim):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO career_claims (
                    user_id, claim_type, statement,
                    org, title, start_date, end_date, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'provisional')
                RETURNING claim_id, claim_type, statement, status, version;
                """,
                (
                    user_id,
                    claim.type,
                    claim.statement,
                    claim.org,
                    claim.title,
                    claim.start_date,
                    claim.end_date,
                ),
            )

            result = cur.fetchone()
            claim_id = result[0]

            cur.execute(
                """
                INSERT INTO evidence_sources (
                    user_id, document_id, span_start, span_end, quote
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING evidence_id;
                """,
                (
                    user_id,
                    claim.source.document_id,
                    claim.source.span_start,
                    claim.source.span_end,
                    claim.source.quote,
                ),
            )

            evidence_id = cur.fetchone()[0]

            cur.execute(
                """
                INSERT INTO claim_evidence (
                    claim_id, evidence_id, user_id
                )
                VALUES (%s, %s, %s);
                """,
                (claim_id, evidence_id, user_id),
            )

        conn.commit()

    return {
        "claim_id": str(claim_id),
        "evidence_id": str(evidence_id),
        "type": result[1],
        "statement": result[2],
        "status": result[3],
        "version": result[4],
    }


def get_claims(user_id: str, status: str | None = None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            query = """
                SELECT
                    claim_id, claim_type, statement,
                    org, title, start_date, end_date,
                    proficiency, status, version,
                    created_at, updated_at
                FROM career_claims
                WHERE user_id = %s
            """

            params = [user_id]

            if status is not None:
                query += " AND status = %s"
                params.append(status)

            query += " ORDER BY created_at DESC"
            cur.execute(query, params)
            rows = cur.fetchall()

    return [
        {
            "claim_id": str(row[0]),
            "type": row[1],
            "statement": row[2],
            "org": row[3],
            "title": row[4],
            "start_date": row[5],
            "end_date": row[6],
            "proficiency": row[7],
            "status": row[8],
            "version": row[9],
            "created_at": row[10].isoformat() if row[10] else None,
            "updated_at": row[11].isoformat() if row[11] else None,
        }
        for row in rows
    ]

from psycopg.types.json import Jsonb


def edit_claim(
    claim_id: str,
    user_id: str,
    changed_by: str,
    changes: dict,
    change_reason: str | None = None,
):
    allowed_fields = {
        "statement",
        "org",
        "title",
        "start_date",
        "end_date",
        "proficiency",
    }

    updates = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not updates:
        return {"error": "No editable fields provided"}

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
                claim_type, old_statement, old_org, old_title,
                old_start_date, old_end_date, old_proficiency,
                current_status, current_version
            ) = claim

            # 2. Apply only supplied fields
            updated = {
                "statement": old_statement,
                "org": old_org,
                "title": old_title,
                "start_date": old_start_date,
                "end_date": old_end_date,
                "proficiency": old_proficiency,
            }
            updated.update(updates)

            new_version = current_version + 1

            # 3. Update the claim
            cur.execute(
                """
                UPDATE career_claims
                SET statement = %s,
                    org = %s,
                    title = %s,
                    start_date = %s,
                    end_date = %s,
                    proficiency = %s,
                    version = %s,
                    updated_at = NOW()
                WHERE claim_id = %s AND user_id = %s;
                """,
                (
                    updated["statement"],
                    updated["org"],
                    updated["title"],
                    updated["start_date"],
                    updated["end_date"],
                    updated["proficiency"],
                    new_version,
                    claim_id,
                    user_id,
                ),
            )

            # 4. Save the new revision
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
                    claim_id,
                    user_id,
                    new_version,
                    claim_type,
                    updated["statement"],
                    updated["org"],
                    updated["title"],
                    updated["start_date"],
                    updated["end_date"],
                    updated["proficiency"],
                    current_status,
                    changed_by,
                    change_reason,
                ),
            )

            # 5. Record the change event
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
                        "status": current_status,
                        "version": new_version,
                        "change": "edited",
                    }),
                ),
            )

        conn.commit()

    return {
        "claim_id": str(claim_id),
        "user_id": user_id,
        "status": current_status,
        "version": new_version,
        "updated_fields": list(updates.keys()),
    }
