import pytest

from app.repositories.retrieval_repository import get_evidence


def test_invalid_k():
    with pytest.raises(ValueError, match="positive integer"):
        get_evidence("user_001", [1.0, 0.0], "test-model", 0)


def test_empty_query_embedding():
    with pytest.raises(ValueError, match="cannot be empty"):
        get_evidence("user_001", [], "test-model", 5)


def test_zero_query_embedding():
    with pytest.raises(ValueError, match="zero magnitude"):
        get_evidence("user_001", [0.0, 0.0], "test-model", 5)


def test_invalid_embedding_values():
    with pytest.raises(ValueError, match="finite numbers"):
        get_evidence("user_001", [float("nan"), 1.0], "test-model", 5)

from unittest.mock import MagicMock
from uuid import uuid4

import app.repositories.retrieval_repository as retrieval


def test_retrieval_query_filters_approved_claims(monkeypatch):
    claim_id = uuid4()

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        (
            claim_id,
            "skill",
            "Intermediate Python skills",
            "approved",
            [1.0, 0.0],
            2,
            uuid4(),
            "resume_001",
            0,
            25,
            "I have intermediate Python skills",
        )
    ]

    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor

    monkeypatch.setattr(
        retrieval,
        "get_connection",
        lambda: connection,
    )

    results = retrieval.get_evidence(
        "user_001",
        [1.0, 0.0],
        "test-model",
        5,
    )

    sql = cursor.execute.call_args[0][0]
    params = cursor.execute.call_args[0][1]

    assert "c.status = 'approved'" in sql
    assert params == ("user_001", "test-model")
    assert len(results) == 1
    assert results[0]["status"] == "approved"
    assert results[0]["similarity_score"] == 1.0

def test_disputed_claim_is_not_returned(monkeypatch):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor

    monkeypatch.setattr(
        retrieval,
        "get_connection",
        lambda: connection,
    )

    results = retrieval.get_evidence(
        "user_001",
        [1.0, 0.0],
        "test-model",
        5,
    )

    sql = cursor.execute.call_args[0][0]

    assert "c.status = 'approved'" in sql
    assert results == []