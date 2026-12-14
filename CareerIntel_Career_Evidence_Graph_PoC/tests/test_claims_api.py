from fastapi.testclient import TestClient

import app.api.claims as claims_api
from app.main import app

client = TestClient(app)

CLAIM_ID = "123e4567-e89b-12d3-a456-426614174000"
DUPLICATE_ID = "123e4567-e89b-12d3-a456-426614174001"


def test_create_claim_proposal(monkeypatch):
    def mock_create(user_id, claim):
        assert user_id == "user_001"
        return {
            "claim_id": CLAIM_ID,
            "type": claim.type,
            "statement": claim.statement,
            "status": "provisional",
            "version": 1,
        }

    monkeypatch.setattr(claims_api, "create_claim", mock_create)

    response = client.post("/claims/proposals", json={
        "user_id": "user_001",
        "claims": [{
            "type": "skill",
            "statement": "Intermediate Python",
            "source": {
                "document_id": "resume_001",
                "span_start": 0,
                "span_end": 20,
                "quote": "Intermediate Python",
            },
        }],
    })

    assert response.status_code == 200
    assert response.json()["results"][0]["result"] == "created"


def test_create_claim_rejects_invalid_evidence_span():
    response = client.post("/claims/proposals", json={
        "user_id": "user_001",
        "claims": [{
            "type": "skill",
            "statement": "Python",
            "source": {
                "document_id": "resume_001",
                "span_start": 20,
                "span_end": 10,
                "quote": "Python",
            },
        }],
    })

    assert response.status_code == 422


def test_get_claims_is_scoped_to_requested_user(monkeypatch):
    def mock_get_claims(user_id, status=None):
        assert user_id == "user_002"
        return [{"claim_id": CLAIM_ID, "user_id": user_id}]

    monkeypatch.setattr(claims_api, "get_claims", mock_get_claims)

    response = client.get("/claims?user_id=user_002")

    assert response.status_code == 200
    assert response.json()["user_id"] == "user_002"
    assert response.json()["claims"][0]["user_id"] == "user_002"


def test_review_claim_success(monkeypatch):
    def mock_review(**kwargs):
        assert kwargs["user_id"] == "user_001"
        assert kwargs["decision"] == "approved"
        return {"claim_id": CLAIM_ID, "status": "approved", "version": 2}

    monkeypatch.setattr(claims_api, "review_claim", mock_review)

    response = client.post(f"/claims/{CLAIM_ID}/review", json={
        "user_id": "user_001",
        "reviewed_by": "reviewer_001",
        "decision": "approved",
    })

    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_review_claim_not_found(monkeypatch):
    monkeypatch.setattr(
        claims_api,
        "review_claim",
        lambda **kwargs: {"error": "Claim not found"},
    )

    response = client.post(f"/claims/{CLAIM_ID}/review", json={
        "user_id": "user_001",
        "reviewed_by": "reviewer_001",
        "decision": "approved",
    })

    assert response.status_code == 404


def test_batch_approve_returns_individual_results(monkeypatch):
    def mock_review(claim_id, user_id, reviewed_by, decision, comment):
        if claim_id.endswith("000"):
            return {"version": 2}
        return {"error": "Claim not found"}

    monkeypatch.setattr(claims_api, "review_claim", mock_review)

    response = client.post("/claims/batch-approve", json={
        "user_id": "user_001",
        "reviewed_by": "reviewer_001",
        "claim_ids": [CLAIM_ID, DUPLICATE_ID],
    })

    assert response.status_code == 200
    results = response.json()["results"]
    assert results[0]["result"] == "approved"
    assert results[1]["result"] == "failed"


def test_list_duplicate_reviews(monkeypatch):
    def mock_get_duplicates(user_id, status):
        assert user_id == "user_001"
        assert status == "pending"
        return [{"duplicate_id": DUPLICATE_ID}]

    monkeypatch.setattr(
        claims_api,
        "get_duplicate_reviews",
        mock_get_duplicates,
    )

    response = client.get(
        "/claims/duplicates?user_id=user_001&status=pending"
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_review_duplicate_success(monkeypatch):
    def mock_review_duplicate(
        duplicate_id, user_id, reviewed_by, decision
    ):
        assert user_id == "user_001"
        return {"duplicate_id": duplicate_id, "status": decision}

    monkeypatch.setattr(
        claims_api,
        "review_duplicate",
        mock_review_duplicate,
    )

    response = client.post(
        f"/claims/duplicates/{DUPLICATE_ID}/review",
        json={
            "user_id": "user_001",
            "reviewed_by": "reviewer_001",
            "decision": "not_duplicate",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "not_duplicate"
def test_edit_claim_success(monkeypatch):
    def mock_edit(**kwargs):
        assert kwargs["claim_id"] == CLAIM_ID
        assert kwargs["user_id"] == "user_001"
        assert kwargs["changed_by"] == "reviewer_001"
        assert kwargs["changes"] == {
            "statement": "Advanced Python"
        }

        return {
            "claim_id": CLAIM_ID,
            "user_id": "user_001",
            "status": "approved",
            "version": 3,
            "updated_fields": ["statement"],
        }

    monkeypatch.setattr(claims_api, "edit_claim", mock_edit)

    response = client.patch(
        f"/claims/{CLAIM_ID}",
        json={
            "user_id": "user_001",
            "changed_by": "reviewer_001",
            "statement": "Advanced Python",
        },
    )

    assert response.status_code == 200
    assert response.json()["version"] == 3
    assert response.json()["updated_fields"] == ["statement"]


def test_edit_claim_not_found(monkeypatch):
    monkeypatch.setattr(
        claims_api,
        "edit_claim",
        lambda **kwargs: {"error": "Claim not found"},
    )

    response = client.patch(
        f"/claims/{CLAIM_ID}",
        json={
            "user_id": "user_001",
            "changed_by": "reviewer_001",
            "statement": "Advanced Python",
        },
    )

    assert response.status_code == 404
