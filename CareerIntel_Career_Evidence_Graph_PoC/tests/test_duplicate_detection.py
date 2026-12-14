
import math
from unittest.mock import MagicMock, patch

import pytest

from app.repositories.duplicate_repository import (
    cosine_similarity,
    get_user_embeddings,
    save_claim_embedding,
    find_possible_duplicates,
)


# -------------------------------
# Cosine similarity tests
# -------------------------------

def test_identical_vectors():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)


def test_opposite_vectors():
    assert cosine_similarity([1, 0], [-1, 0]) == pytest.approx(-1.0)


def test_orthogonal_vectors():
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)


def test_dimension_mismatch():
    with pytest.raises(ValueError, match="dimensions"):
        cosine_similarity([1, 0], [1, 0, 1])


def test_empty_vectors():
    with pytest.raises(ValueError, match="empty"):
        cosine_similarity([], [])


def test_zero_magnitude_vector():
    with pytest.raises(ValueError, match="zero magnitude"):
        cosine_similarity([0, 0], [1, 1])


# -------------------------------
# Threshold validation tests
# -------------------------------

def test_invalid_threshold_above_one():
    with pytest.raises(ValueError, match="threshold"):
        find_possible_duplicates(
            "claim-id", "user_001", "test-model", 1.5
        )


def test_invalid_negative_threshold():
    with pytest.raises(ValueError, match="threshold"):
        find_possible_duplicates(
            "claim-id", "user_001", "test-model", -0.1
        )


# -------------------------------
# Embedding validation tests
# -------------------------------

def test_get_user_embeddings_requires_user_and_model():
    with pytest.raises(ValueError):
        get_user_embeddings("", "test-model")

    with pytest.raises(ValueError):
        get_user_embeddings("user_001", "")


def test_save_embedding_requires_fields():
    with pytest.raises(ValueError):
        save_claim_embedding(
            "", "user_001", [1.0, 0.0], "test-model"
        )


def test_save_embedding_rejects_empty_vector():
    with pytest.raises(ValueError, match="empty"):
        save_claim_embedding(
            "claim-001", "user_001", [], "test-model"
        )


@pytest.mark.parametrize(
    "embedding",
    [
        [math.nan, 1.0],
        [math.inf, 1.0],
        [-math.inf, 1.0],
    ],
)
def test_save_embedding_rejects_non_finite_values(embedding):
    with pytest.raises(ValueError, match="finite"):
        save_claim_embedding(
            "claim-001", "user_001", embedding, "test-model"
        )


# -------------------------------
# Duplicate insertion behavior
# -------------------------------

def test_only_new_duplicate_records_are_reported():
    mock_cursor = MagicMock()

    # First fetch: current claim embedding.
    # Second fetch: one candidate claim.
    mock_cursor.fetchone.side_effect = [
        ([1.0, 0.0], 2),
        ("new-duplicate-id",),
    ]
    mock_cursor.fetchall.return_value = [
        ("candidate-claim", [1.0, 0.0], 2)
    ]

    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

    with patch(
        "app.repositories.duplicate_repository.get_connection"
    ) as mock_get_connection:
        mock_get_connection.return_value.__enter__.return_value = (
            mock_connection
        )

        result = find_possible_duplicates(
            "current-claim",
            "user_001",
            "test-model",
            0.8,
        )

    assert result["count"] == 1
    assert result["possible_duplicates"][0]["duplicate_id"] == (
        "new-duplicate-id"
    )


def test_existing_duplicate_is_not_reported_again():
    mock_cursor = MagicMock()

    # First fetch: current claim embedding.
    # Second fetch: None means INSERT ... RETURNING inserted no row.
    mock_cursor.fetchone.side_effect = [
        ([1.0, 0.0], 2),
        None,
    ]
    mock_cursor.fetchall.return_value = [
        ("candidate-claim", [1.0, 0.0], 2)
    ]

    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

    with patch(
        "app.repositories.duplicate_repository.get_connection"
    ) as mock_get_connection:
        mock_get_connection.return_value.__enter__.return_value = (
            mock_connection
        )

        result = find_possible_duplicates(
            "current-claim",
            "user_001",
            "test-model",
            0.8,
        )

    assert result["count"] == 0
    assert result["possible_duplicates"] == []
