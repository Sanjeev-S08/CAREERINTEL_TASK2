import pytest

import app.events.publisher as event_publisher
import app.events.publisher as event_publisher

class MockPublisher:
    def __init__(self):
        self.events = []

    def publish(self, event):
        self.events.append(event)


def test_invalid_event_limit():
    with pytest.raises(ValueError, match="positive integer"):
        event_publisher.fetch_pending_events(0)


def test_publish_pending_events(monkeypatch):
    sample_event = {
        "event_id": "event-001",
        "user_id": "user_001",
        "claim_id": "claim-001",
        "event_type": "claim.changed",
        "payload": {"change": "approved"},
        "created_at": "2026-12-08T10:00:00",
    }

    monkeypatch.setattr(
        event_publisher,
        "fetch_pending_events",
        lambda limit: [sample_event],
    )

    marked_events = []

    def mock_mark(event_id):
        marked_events.append(event_id)
        return True

    monkeypatch.setattr(
        event_publisher,
        "mark_event_published",
        mock_mark,
    )

    mock_broker = MockPublisher()

    result = event_publisher.publish_pending_events(mock_broker)

    assert len(mock_broker.events) == 1
    assert mock_broker.events[0] == sample_event
    assert marked_events == ["event-001"]
    assert result["processed"] == 1
    assert result["results"][0]["published"] is True


def test_failed_publish_does_not_mark_event(monkeypatch):
    sample_event = {
        "event_id": "event-002",
        "user_id": "user_001",
        "claim_id": "claim-002",
        "event_type": "claim.changed",
        "payload": {"change": "edited"},
        "created_at": "2026-12-08T10:00:00",
    }

    monkeypatch.setattr(
        event_publisher,
        "fetch_pending_events",
        lambda limit: [sample_event],
    )

    marked_events = []

    monkeypatch.setattr(
        event_publisher,
        "mark_event_published",
        lambda event_id: marked_events.append(event_id),
    )

    class FailingPublisher:
        def publish(self, event):
            raise RuntimeError("Mock broker unavailable")

    with pytest.raises(RuntimeError, match="Mock broker unavailable"):
        event_publisher.publish_pending_events(FailingPublisher())

    assert marked_events == []

def test_mock_mode_does_not_mark_events(monkeypatch):
    sample_event = {
        "event_id": "event-003",
        "user_id": "user_001",
        "claim_id": "claim-003",
        "event_type": "claim.changed",
        "payload": {"change": "approved"},
        "created_at": "2026-12-08T10:00:00",
    }

    monkeypatch.setattr(
        event_publisher,
        "MOCK_MODE",
        True,
    )

    monkeypatch.setattr(
        event_publisher,
        "fetch_pending_events",
        lambda limit: [sample_event],
    )

    def should_not_mark(event_id):
        raise AssertionError("Mock mode must not update the database")

    monkeypatch.setattr(
        event_publisher,
        "mark_event_published",
        should_not_mark,
    )

    class ShouldNotPublish:
        def publish(self, event):
            raise AssertionError("Mock mode must not call the real publisher")

    result = event_publisher.publish_pending_events(ShouldNotPublish())

    assert result["mode"] == "mock"
    assert result["processed"] == 1
    assert result["results"][0]["published"] is False