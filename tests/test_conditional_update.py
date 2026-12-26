import asyncio
from collections import Counter
from math import ceil

import psycopg
import pytest
from fastapi.testclient import TestClient
from test_overselling import seed_inventory, send_batch

from app.db import get_connection
from app.main import app
from app.routes import reservations


def inventory_state(ticket_type_id):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT t.available, COUNT(r.id), COALESCE(SUM(r.quantity), 0)
            FROM ticket_types t
            LEFT JOIN reservations r ON r.ticket_type_id = t.id
            WHERE t.id = %s
            GROUP BY t.id
            """,
            (ticket_type_id,),
        ).fetchone()


@pytest.mark.parametrize("strategy", ["row_lock", "conditional_update"])
@pytest.mark.parametrize("capacity,buyers", [(1, 2), (100, 200)])
def test_reservation_race(monkeypatch, strategy, capacity, buyers):
    monkeypatch.setattr(reservations, "strategy", strategy)
    ticket_type_id = seed_inventory(capacity)
    responses, durations, wall = asyncio.run(send_batch(ticket_type_id, buyers))
    statuses = Counter(response.status_code for response in responses)
    available, records, reserved = inventory_state(ticket_type_id)
    p95 = sorted(durations)[ceil(0.95 * buyers) - 1]
    print(
        f"{strategy} buyers={buyers} HTTP={dict(statuses)} "
        f"available={available} records={records} reserved={reserved} "
        f"oversold={max(0, reserved - capacity)} p95={p95 * 1000:.1f} ms "
        f"wall={wall:.4f} s throughput={buyers / wall:.1f} req/s"
    )
    assert statuses == {201: capacity, 409: buyers - capacity}
    assert (available, records, reserved) == (0, capacity, capacity)


def test_conditional_update_errors_and_quantity(monkeypatch):
    monkeypatch.setattr(reservations, "strategy", "conditional_update")
    ticket_type_id = seed_inventory(3)
    with TestClient(app) as client:
        payload = {"ticket_type_id": ticket_type_id, "quantity": 2}
        assert client.post("/reservations", json=payload).status_code == 201
        assert client.post("/reservations", json=payload).status_code == 409
        missing = dict(payload, ticket_type_id=-1)
        assert client.post("/reservations", json=missing).status_code == 404
    assert inventory_state(ticket_type_id) == (1, 1, 2)


def test_conditional_update_rolls_back_failed_insert(monkeypatch):
    monkeypatch.setattr(reservations, "strategy", "conditional_update")
    ticket_type_id = seed_inventory(1)
    execute = psycopg.Connection.execute
    observed = []

    def fail_insert(conn, query, params=None, **kwargs):
        if query.strip().upper().startswith("INSERT INTO RESERVATIONS"):
            observed.append(execute(
                conn,
                "SELECT available, current_setting('transaction_isolation') "
                "FROM ticket_types WHERE id = %s",
                (ticket_type_id,),
            ).fetchone())
            params = (ticket_type_id, 0)  # Trigger PostgreSQL's ck_quantity.
        return execute(conn, query, params, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(psycopg.Connection, "execute", fail_insert)
        with TestClient(app) as client, pytest.raises(psycopg.errors.CheckViolation):
            client.post(
                "/reservations", json={"ticket_type_id": ticket_type_id, "quantity": 1}
            )
    assert observed == [(0, "read committed")]
    assert inventory_state(ticket_type_id) == (1, 0, 0)


def test_unknown_strategy_fails_closed(monkeypatch):
    monkeypatch.setattr(reservations, "strategy", "typo")
    ticket_type_id = seed_inventory(1)
    with TestClient(app) as client, pytest.raises(ValueError, match="Unknown strategy"):
        client.post("/reservations", json={"ticket_type_id": ticket_type_id, "quantity": 1})
    assert inventory_state(ticket_type_id) == (1, 0, 0)
