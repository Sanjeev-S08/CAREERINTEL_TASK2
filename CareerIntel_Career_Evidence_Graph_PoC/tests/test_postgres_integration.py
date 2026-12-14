
from uuid import uuid4

from app.database import get_connection
from app.schemas.claim import ClaimProposal, EvidenceSource
from app.repositories.claim_repository import (
    create_claim,
    edit_claim,
    get_claims,
)
from app.repositories.review_repository import review_claim
from app.repositories.duplicate_repository import save_claim_embedding
from app.repositories.retrieval_repository import get_evidence


def test_postgres_claim_lifecycle_and_evidence():
    user_id = f"integration_test_{uuid4().hex}"
    other_user = f"integration_other_{uuid4().hex}"
    claim_id = None

    try:
        # 1. Create a claim and its supporting evidence
        proposal = ClaimProposal(
            type="skill",
            statement="Intermediate Python programming skills",
            source=EvidenceSource(
                document_id=f"test_doc_{uuid4().hex}",
                span_start=0,
                span_end=10,
                quote="Intermediate Python programming",
            ),
        )

        created = create_claim(user_id, proposal)
        claim_id = created["claim_id"]

        assert created["status"] == "provisional"
        assert created["version"] == 1
        assert created["evidence_id"]

        print("PASS: Claim and evidence created.")

        # 2. Save a test embedding
        model_name = "integration-test-model"
        embedding = [1.0, 0.0, 0.0]

        save_claim_embedding(
            claim_id,
            user_id,
            embedding,
            model_name,
        )

        print("PASS: Embedding saved.")

        # 3. Provisional claims must not appear in retrieval
        results = get_evidence(
            user_id,
            embedding,
            model_name,
        )

        assert all(
            item["claim_id"] != claim_id for item in results
        )

        print("PASS: Provisional claim excluded from retrieval.")

        # 4. Other users must not see this claim
        assert get_claims(other_user) == []

        print("PASS: User isolation verified.")

        # 5. Approve the claim
        review = review_claim(
            claim_id=claim_id,
            user_id=user_id,
            reviewed_by="integration_tester",
            decision="approved",
            comment="Integration test approval",
        )

        assert review["status"] == "approved"
        assert review["version"] == 2

        print("PASS: Claim approved; version is 2.")

        # 6. Approved claim must now be retrievable
        results = get_evidence(
            user_id,
            embedding,
            model_name,
        )

        matching = [
            item for item in results
            if item["claim_id"] == claim_id
        ]

        assert len(matching) == 1
        assert matching[0]["status"] == "approved"
        assert len(matching[0]["evidence"]) == 1

        # Another user must not retrieve it
        other_results = get_evidence(
            other_user,
            embedding,
            model_name,
        )

        assert all(
            item["claim_id"] != claim_id
            for item in other_results
        )

        print("PASS: Approved evidence retrieval and isolation.")

        # 7. Edit the approved claim
        edited = edit_claim(
            claim_id=claim_id,
            user_id=user_id,
            changed_by="integration_tester",
            changes={
                "statement": "Intermediate Python and SQL skills"
            },
            change_reason="Integration test edit",
        )

        assert edited["version"] == 3
        assert "statement" in edited["updated_fields"]

        print("PASS: Claim edited; version is 3.")

        # 8. Verify revision, review and outbox records
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM claim_revisions
                    WHERE claim_id = %s AND user_id = %s
                    """,
                    (claim_id, user_id),
                )
                revision_count = cur.fetchone()[0]

                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM claim_reviews
                    WHERE claim_id = %s AND user_id = %s
                    """,
                    (claim_id, user_id),
                )
                review_count = cur.fetchone()[0]

                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM event_outbox
                    WHERE claim_id = %s AND user_id = %s
                      AND event_type = 'claim.changed'
                    """,
                    (claim_id, user_id),
                )
                event_count = cur.fetchone()[0]

        assert revision_count == 2
        assert review_count == 1
        assert event_count == 2

        print("PASS: Revision, review and outbox records verified.")

        # 9. Verify another user cannot edit this claim
        unauthorized = edit_claim(
            claim_id=claim_id,
            user_id=other_user,
            changed_by="other_user",
            changes={"statement": "Unauthorized change"},
        )

        assert unauthorized.get("error") == "Claim not found"

        print("PASS: Unauthorized edit blocked.")

    finally:
        # Delete only records belonging to this temporary test user
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM duplicate_reviews WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM event_outbox WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM claim_reviews WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM claim_revisions WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM claim_embeddings WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM claim_evidence WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM evidence_sources WHERE user_id = %s",
                    (user_id,),
                )
                cur.execute(
                    "DELETE FROM career_claims WHERE user_id = %s",
                    (user_id,),
                )

            conn.commit()

        print("CLEANUP: Temporary integration-test records removed.")

