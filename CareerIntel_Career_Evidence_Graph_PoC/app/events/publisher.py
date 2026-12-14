from app.database import get_connection
from app.config import MOCK_MODE


def fetch_pending_events(limit: int = 100):
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("limit must be a positive integer")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    event_id,
                    user_id,
                    claim_id,
                    event_type,
                    payload,
                    created_at
                FROM event_outbox
                WHERE published = FALSE
                ORDER BY created_at ASC
                LIMIT %s
                """,
                (limit,),
            )

            rows = cur.fetchall()

    return [
        {
            "event_id": str(row[0]),
            "user_id": row[1],
            "claim_id": str(row[2]),
            "event_type": row[3],
            "payload": row[4],
            "created_at": row[5].isoformat(),
        }
        for row in rows
    ]


def mark_event_published(event_id: str):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE event_outbox
                SET published = TRUE,
                    published_at = NOW()
                WHERE event_id = %s
                  AND published = FALSE
                RETURNING event_id
                """,
                (event_id,),
            )

            updated = cur.fetchone()

        conn.commit()

    return updated is not None


def publish_pending_events(publisher=None, limit: int = 100):
    """
    Process pending events.

    Mock mode: simulate publishing without modifying the database.
    Normal mode: publish through the injected publisher and mark success.
    """

    events = fetch_pending_events(limit)
    results = []

    for event in events:

        if MOCK_MODE:
            results.append({
                "event_id": event["event_id"],
                "published": False,
                "mode": "mock",
                "message": "Publishing simulated; database unchanged",
            })
            continue

        if publisher is None:
            raise ValueError("A publisher is required when MOCK_MODE is disabled")

        publisher.publish(event)

        marked = mark_event_published(event["event_id"])

        results.append({
            "event_id": event["event_id"],
            "published": marked,
            "mode": "live",
        })

    return {
        "mode": "mock" if MOCK_MODE else "live",
        "processed": len(results),
        "results": results,
    }