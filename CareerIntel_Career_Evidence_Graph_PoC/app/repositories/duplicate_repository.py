
import math

from psycopg.types.json import Jsonb

from app.database import get_connection


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:
    """
    Calculate cosine similarity between two embedding vectors.
    Returns a value between -1 and 1.
    """

    if len(vector_a) != len(vector_b):
        raise ValueError("Embedding dimensions must match")

    if not vector_a or not vector_b:
        raise ValueError("Embedding vectors cannot be empty")

    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    if magnitude_a == 0 or magnitude_b == 0:
        raise ValueError("Embedding vectors cannot have zero magnitude")

    similarity = dot_product / (magnitude_a * magnitude_b)

    return max(-1.0, min(1.0, similarity))


def get_user_embeddings(user_id: str, model_name: str):
    """
    Retrieve stored embeddings belonging only to the requested user
    and embedding model.
    """

    if not user_id or not model_name:
        raise ValueError("user_id and model_name are required")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT claim_id, embedding, dimensions
                FROM claim_embeddings
                WHERE user_id = %s
                  AND model_name = %s
                """,
                (user_id, model_name),
            )

            rows = cur.fetchall()

    return [
        {
            "claim_id": str(row[0]),
            "embedding": row[1],
            "dimensions": row[2],
        }
        for row in rows
    ]


def save_claim_embedding(
    claim_id: str,
    user_id: str,
    embedding: list[float],
    model_name: str,
):
    if not claim_id or not user_id or not model_name:
        raise ValueError("claim_id, user_id and model_name are required")

    if not embedding:
        raise ValueError("Embedding cannot be empty")

    if not all(math.isfinite(value) for value in embedding):
        raise ValueError("Embedding must contain only finite numbers")

    dimensions = len(embedding)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT 1
                FROM career_claims
                WHERE claim_id = %s AND user_id = %s
                """,
                (claim_id, user_id),
            )

            if cur.fetchone() is None:
                raise ValueError("Claim not found for this user")

            cur.execute(
                """
                INSERT INTO claim_embeddings (
                    claim_id,
                    user_id,
                    embedding,
                    model_name,
                    dimensions
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (claim_id, model_name)
                DO UPDATE SET
                    embedding = EXCLUDED.embedding,
                    dimensions = EXCLUDED.dimensions,
                    created_at = NOW()
                RETURNING embedding_id
                """,
                (
                    claim_id,
                    user_id,
                    Jsonb(embedding),
                    model_name,
                    dimensions,
                ),
            )

            embedding_id = cur.fetchone()[0]

        conn.commit()

    return {
        "embedding_id": str(embedding_id),
        "claim_id": claim_id,
        "user_id": user_id,
        "model_name": model_name,
        "dimensions": dimensions,
    }


def find_possible_duplicates(
    claim_id: str,
    user_id: str,
    model_name: str,
    threshold: float,
):
    """
    Compare a claim with other active claims belonging to the same user.

    Store newly detected possible duplicates for human review.
    Never automatically merge claims.
    """

    if not claim_id or not user_id or not model_name:
        raise ValueError("claim_id, user_id and model_name are required")

    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT embedding, dimensions
                FROM claim_embeddings
                WHERE claim_id = %s
                  AND user_id = %s
                  AND model_name = %s
                """,
                (claim_id, user_id, model_name),
            )

            current = cur.fetchone()

            if current is None:
                raise ValueError("Embedding not found for this claim")

            current_vector = current[0]
            current_dimensions = current[1]

            cur.execute(
                """
                SELECT
                    e.claim_id,
                    e.embedding,
                    e.dimensions
                FROM claim_embeddings e
                JOIN career_claims c
                  ON c.claim_id = e.claim_id
                 AND c.user_id = e.user_id
                WHERE e.user_id = %s
                  AND e.model_name = %s
                  AND e.claim_id <> %s
                  AND c.status IN ('provisional', 'approved')
                """,
                (user_id, model_name, claim_id),
            )

            candidates = cur.fetchall()
            matches = []

            for candidate_id, candidate_vector, dimensions in candidates:

                if dimensions != current_dimensions:
                    continue

                score = cosine_similarity(
                    current_vector,
                    candidate_vector,
                )

                # Store similarity scores between 0 and 1.
                score = max(0.0, min(1.0, score))

                if score < threshold:
                    continue

                cur.execute(
                    """
                    INSERT INTO duplicate_reviews (
                        user_id,
                        claim_id,
                        possible_duplicate_claim_id,
                        similarity_score,
                        status
                    )
                    VALUES (%s, %s, %s, %s, 'pending')
                    ON CONFLICT (
                        claim_id,
                        possible_duplicate_claim_id
                    )
                    DO NOTHING
                    RETURNING duplicate_id
                    """,
                    (
                        user_id,
                        claim_id,
                        candidate_id,
                        score,
                    ),
                )

                inserted = cur.fetchone()

                # Report only newly inserted duplicate records.
                if inserted is not None:
                    matches.append(
                        {
                            "duplicate_id": str(inserted[0]),
                            "possible_duplicate_claim_id": str(candidate_id),
                            "similarity_score": round(score, 5),
                        }
                    )

        conn.commit()

    return {
        "claim_id": claim_id,
        "user_id": user_id,
        "model_name": model_name,
        "threshold": threshold,
        "possible_duplicates": matches,
        "count": len(matches),
    }


def get_duplicate_reviews(
    user_id: str,
    status: str = "pending",
):
    if not user_id:
        raise ValueError("user_id is required")

    if status not in {
        "pending",
        "confirmed_duplicate",
        "not_duplicate",
    }:
        raise ValueError("Invalid duplicate review status")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    duplicate_id,
                    claim_id,
                    possible_duplicate_claim_id,
                    similarity_score,
                    status,
                    reviewed_by,
                    reviewed_at,
                    created_at
                FROM duplicate_reviews
                WHERE user_id = %s
                  AND status = %s
                ORDER BY created_at DESC
                """,
                (user_id, status),
            )

            rows = cur.fetchall()

    return [
        {
            "duplicate_id": str(row[0]),
            "claim_id": str(row[1]),
            "possible_duplicate_claim_id": str(row[2]),
            "similarity_score": float(row[3]),
            "status": row[4],
            "reviewed_by": row[5],
            "reviewed_at": row[6].isoformat() if row[6] else None,
            "created_at": row[7].isoformat(),
        }
        for row in rows
    ]


def review_duplicate(
    duplicate_id: str,
    user_id: str,
    reviewed_by: str,
    decision: str,
):
    if not all([duplicate_id, user_id, reviewed_by]):
        raise ValueError(
            "duplicate_id, user_id and reviewed_by are required"
        )

    if decision not in {
        "confirmed_duplicate",
        "not_duplicate",
    }:
        raise ValueError("Invalid duplicate review decision")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE duplicate_reviews
                SET status = %s,
                    reviewed_by = %s,
                    reviewed_at = NOW()
                WHERE duplicate_id = %s
                  AND user_id = %s
                  AND status = 'pending'
                RETURNING
                    duplicate_id,
                    status,
                    reviewed_by,
                    reviewed_at
                """,
                (
                    decision,
                    reviewed_by,
                    duplicate_id,
                    user_id,
                ),
            )

            row = cur.fetchone()

        conn.commit()

    if row is None:
        return {
            "error": "Pending duplicate review not found"
        }

    return {
        "duplicate_id": str(row[0]),
        "status": row[1],
        "reviewed_by": row[2],
        "reviewed_at": row[3].isoformat(),
    }
