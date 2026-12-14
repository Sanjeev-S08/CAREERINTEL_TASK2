from unittest.mock import MagicMock

import pytest

import app.repositories.review_repository as review_repository


def setup_mock_db(monkeypatch, claim):
    conn = MagicMock()
    cursor = MagicMock()

    conn.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cursor
    cursor.fetchone.return_value = claim

    monkeypatch.setattr(
        review_repository,
        "get_connection",
        lambda: conn,
    )

    return conn, cursor


@pytest.mark.parametrize(
    "current_status, decision, expected_version, event_expected",
    [
        ("provisional", "approved", 2, True),
        ("provisional", "rejected", 2, False),
        ("approved", "disputed", 3, True),
    ],
)
def test_valid_review_transitions(
    monkeypatch,
    current_status,
    decision,
    expected_version,
    event_expected,
):
    claim = (
        "skill",
        "Intermediate Python",
        None,
        None,
        None,
        None,
        None,
        current_status,
        expected_version - 1,
    )

    conn, cursor = setup_mock_db(monkeypatch, claim)

    result = review_repository.review_claim(
        claim_id="claim-001",
        user_id="user_001",
        reviewed_by="reviewer_001",
        decision=decision,
        comment="Test review",
    )

    assert result["status"] == decision
    assert result["version"] == expected_version
    conn.commit.assert_called_once()

    sql_statements = [
        call.args[0]
        for call in cursor.execute.call_args_list
    ]

    assert any("UPDATE career_claims" in sql for sql in sql_statements)
    assert any("INSERT INTO claim_reviews" in sql for sql in sql_statements)
    assert any("INSERT INTO claim_revisions" in sql for sql in sql_statements)

    event_queries = [
        sql for sql in sql_statements
        if "INSERT INTO event_outbox" in sql
    ]

    assert bool(event_queries) is event_expected


@pytest.mark.parametrize(
    "current_status, decision",
    [
        ("provisional", "disputed"),
        ("approved", "rejected"),
        ("rejected", "approved"),
        ("disputed", "approved"),
        ("rejected", "disputed"),
        ("disputed", "rejected"),
    ],
)
def test_invalid_review_transitions(
    monkeypatch,
    current_status,
    decision,
):
    claim = (
        "skill",
        "Intermediate Python",
        None,
        None,
        None,
        None,
        None,
        current_status,
        1,
    )

    conn, cursor = setup_mock_db(monkeypatch, claim)

    result = review_repository.review_claim(
        "claim-001",
        "user_001",
        "reviewer_001",
        decision,
    )

    assert "error" in result
    conn.commit.assert_not_called()

    sql_statements = [
        call.args[0]
        for call in cursor.execute.call_args_list
    ]

    assert not any("UPDATE career_claims" in sql for sql in sql_statements)
    assert not any("INSERT INTO event_outbox" in sql for sql in sql_statements)


def test_review_claim_not_found(monkeypatch):
    conn, cursor = setup_mock_db(monkeypatch, None)

    result = review_repository.review_claim(
        "missing-claim",
        "user_001",
        "reviewer_001",
        "approved",
    )

    assert result == {"error": "Claim not found"}
    conn.commit.assert_not_called()


def test_review_is_scoped_to_user(monkeypatch):
    claim = (
        "skill",
        "Intermediate Python",
        None,
        None,
        None,
        None,
        None,
        "provisional",
        1,
    )

    _, cursor = setup_mock_db(monkeypatch, claim)

    review_repository.review_claim(
        "claim-001",
        "user_001",
        "reviewer_001",
        "approved",
    )

    first_query = cursor.execute.call_args_list[0]
    assert "claim_id = %s AND user_id = %s" in first_query.args[0]
    assert first_query.args[1] == ("claim-001", "user_001")
