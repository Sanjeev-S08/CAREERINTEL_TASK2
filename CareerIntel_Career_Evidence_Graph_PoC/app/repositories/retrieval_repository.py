import math

from app.database import get_connection
from app.repositories.duplicate_repository import cosine_similarity


def get_evidence(
    user_id: str,
    query_embedding: list[float],
    model_name: str,
    k: int = 5,
):
    """
    Retrieve the top-k approved claims and their supporting evidence.

    query_embedding must be generated using the same model as the
    stored claim embeddings.
    """

    if not user_id or not model_name:
        raise ValueError("user_id and model_name are required")

    if not isinstance(k, int) or isinstance(k, bool) or k <= 0:
        raise ValueError("k must be a positive integer")

    if not query_embedding:
        raise ValueError("Query embedding cannot be empty")

    if not all(math.isfinite(value) for value in query_embedding):
        raise ValueError("Query embedding must contain finite numbers")

    if sum(value * value for value in query_embedding) == 0:
        raise ValueError("Query embedding cannot have zero magnitude")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.claim_id,
                    c.claim_type,
                    c.statement,
                    c.status,
                    e.embedding,
                    e.dimensions,
                    es.evidence_id,
                    es.document_id,
                    es.span_start,
                    es.span_end,
                    es.quote
                FROM career_claims c
                JOIN claim_embeddings e
                  ON e.claim_id = c.claim_id
                 AND e.user_id = c.user_id
                JOIN claim_evidence ce
                  ON ce.claim_id = c.claim_id
                 AND ce.user_id = c.user_id
                JOIN evidence_sources es
                  ON es.evidence_id = ce.evidence_id
                 AND es.user_id = ce.user_id
                WHERE c.user_id = %s
                  AND c.status = 'approved'
                  AND e.model_name = %s
                """,
                (user_id, model_name),
            )

            rows = cur.fetchall()

    ranked_claims = {}

    for row in rows:
        (
            claim_id,
            claim_type,
            statement,
            status,
            stored_embedding,
            dimensions,
            evidence_id,
            document_id,
            span_start,
            span_end,
            quote,
        ) = row

        if dimensions != len(query_embedding):
            continue

        score = cosine_similarity(query_embedding, stored_embedding)
        score = max(0.0, min(1.0, score))

        key = str(claim_id)

        if key not in ranked_claims:
            ranked_claims[key] = {
                "claim_id": key,
                "type": claim_type,
                "statement": statement,
                "status": status,
                "similarity_score": round(score, 5),
                "evidence": [],
            }

        ranked_claims[key]["evidence"].append({
            "evidence_id": str(evidence_id),
            "document_id": document_id,
            "span_start": span_start,
            "span_end": span_end,
            "quote": quote,
        })

    results = sorted(
        ranked_claims.values(),
        key=lambda item: item["similarity_score"],
        reverse=True,
    )

    return results[:k]