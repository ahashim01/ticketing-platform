import asyncio
from collections import Counter

import httpx

from app.db import get_connection
from app.main import app


def seed_inventory(capacity):
    with get_connection() as conn:
        event_id = conn.execute(
            "INSERT INTO events (name) VALUES (%s) RETURNING id",
            ("D004 overselling experiment",),
        ).fetchone()[0]

        ticket_type_id = conn.execute(
            """
            INSERT INTO ticket_types (event_id, capacity, available)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (event_id, capacity, capacity),
        ).fetchone()[0]

    # Leaving the connection block committed both inserts.
    return ticket_type_id


async def send_batch(ticket_type_id, buyers):
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {"ticket_type_id": ticket_type_id, "quantity": 1}
        calls = [client.post("/reservations", json=payload) for _ in range(buyers)]
        return await asyncio.gather(*calls)


def test_measure_overselling():
    capacity = 100
    buyers = 200
    ticket_type_id = seed_inventory(capacity)

    responses = asyncio.run(send_batch(ticket_type_id, buyers))
    statuses = Counter(response.status_code for response in responses)

    with get_connection() as conn:
        reserved = conn.execute(
            """
            SELECT COALESCE(SUM(quantity), 0)
            FROM reservations
            WHERE ticket_type_id = %s
            """,
            (ticket_type_id,),
        ).fetchone()[0]

    oversold = max(0, reserved - capacity)
    print(
        f"HTTP={dict(statuses)}, reserved={reserved}, capacity={capacity}, oversold={oversold}"
    )

    assert len(responses) == buyers
    assert set(statuses) <= {201, 409}, f"Unexpected HTTP outcomes: {statuses}"
    assert reserved == statuses[201], (
        "Committed tickets differ from successful responses"
    )
