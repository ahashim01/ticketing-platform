import asyncio
from threading import Barrier

import psycopg
import pytest
from fastapi.testclient import TestClient
from test_conditional_update import inventory_state
from test_overselling import seed_inventory, send_batch

from app.main import app
from app.routes import reservations


@pytest.fixture
def ticket(monkeypatch):
    monkeypatch.setattr(reservations, "strategy", "serializable")
    return seed_inventory(1)


def test_last_ticket_retries_with_fresh_snapshot(ticket, monkeypatch):
    # Both buyers must see the last ticket before either can write.
    barrier = Barrier(2, timeout=10)
    execute = psycopg.Connection.execute

    def synchronize(conn, query, *args, **kwargs):
        cursor = execute(conn, query, *args, **kwargs)
        if query.startswith("SELECT available FROM") and not barrier.broken:
            assert conn.isolation_level == psycopg.IsolationLevel.SERIALIZABLE
            assert "FOR UPDATE" not in query
            if conn not in initial_connections and len(initial_connections) < 2:
                initial_connections.append(conn)
                barrier.wait()
        return cursor

    initial_connections = []
    monkeypatch.setattr(psycopg.Connection, "execute", synchronize)
    responses, _, _ = asyncio.run(send_batch(ticket, 2))
    assert sorted((r.status_code, r.headers[reservations.RETRY_HEADER]) for r in responses) == [
        (201, "0"), (409, "1")
    ]
    assert inventory_state(ticket) == (0, 1, 1)


@pytest.mark.parametrize("failures, status", [(1, 201), (4, 503)])
def test_commit_conflicts(ticket, monkeypatch, failures, status):
    commit = psycopg.Connection.commit
    attempts = []
    sleeps = []

    def conflict(conn):
        attempts.append(conn)
        if len(attempts) <= failures:
            raise psycopg.errors.SerializationFailure()
        return commit(conn)

    def wait(seconds):
        assert attempts[-1].closed
        sleeps.append(seconds)

    with monkeypatch.context() as patch:
        patch.setattr(psycopg.Connection, "commit", conflict)
        patch.setattr(reservations, "uniform", lambda low, high: high)
        patch.setattr(reservations, "sleep", wait)
        with TestClient(app) as client:
            response = client.post("/reservations", json={"ticket_type_id": ticket, "quantity": 1})
    assert response.status_code == status
    assert response.headers[reservations.RETRY_HEADER] == str(len(sleeps))
    assert sleeps == [0.01, 0.02, 0.04][:failures]
    assert len(set(attempts)) == len(attempts) == len(sleeps) + 1
    assert inventory_state(ticket) == ((0, 1, 1) if status == 201 else (1, 0, 0))


def test_insert_failure_rolls_back_without_retry(ticket, monkeypatch):
    execute = psycopg.Connection.execute

    def invalid_insert(conn, query, params=None, **kwargs):
        if query.startswith("INSERT INTO reservations"):
            params = (ticket, 0)
        return execute(conn, query, params, **kwargs)

    monkeypatch.setattr(psycopg.Connection, "execute", invalid_insert)
    monkeypatch.setattr(reservations, "sleep", lambda _: pytest.fail("unexpected retry"))
    with TestClient(app) as client, pytest.raises(psycopg.errors.CheckViolation):
        client.post("/reservations", json={"ticket_type_id": ticket, "quantity": 1})
    assert inventory_state(ticket) == (1, 0, 0)
