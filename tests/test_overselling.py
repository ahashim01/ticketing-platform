import asyncio
from collections import Counter
from math import ceil
from time import perf_counter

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

        async def send_one():
            started = perf_counter()
            response = await client.post("/reservations", json=payload)
            return response, perf_counter() - started

        calls = [send_one() for _ in range(buyers)]
        batch_started = perf_counter()
        results = await asyncio.gather(*calls)
        wall_seconds = perf_counter() - batch_started

    responses = [response for response, _ in results]
    durations = [duration for _, duration in results]
    return responses, durations, wall_seconds


def test_measure_overselling():
    capacity = 100
    buyers = 200
    ticket_type_id = seed_inventory(capacity)

    responses, durations, wall_seconds = asyncio.run(send_batch(ticket_type_id, buyers))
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
    p95_index = ceil(0.95 * len(durations)) - 1
    p95_ms = sorted(durations)[p95_index] * 1000
    print(
        f"HTTP={dict(statuses)}, reserved={reserved}, capacity={capacity}, "
        f"oversold={oversold}, p95={p95_ms:.1f} ms, wall={wall_seconds:.3f} s"
    )

    assert len(responses) == buyers
    assert statuses[201] == 100, (
        f"Expected 100 successful reservations, got {statuses[201]}"
    )
    assert statuses[409] == 100, (
        f"Expected 100 failed reservations, got {statuses[409]}"
    )
    assert reserved == statuses[201], (
        "Committed tickets differ from successful responses"
    )
    assert reserved == capacity, (
        f"Expected reserved tickets to equal capacity ({capacity}), got {reserved}"
    )


def test_row_lock_prevents_overselling():
    ticket_type_id = seed_inventory(1)
    responses, _, _ = asyncio.run(send_batch(ticket_type_id, 2))
    statuses = Counter(response.status_code for response in responses)

    # Assert one 201 and one 409.
    assert statuses[201] == 1, (
        f"Expected one successful reservation, got {statuses[201]}"
    )
    assert statuses[409] == 1, f"Expected one failed reservation, got {statuses[409]}"
    # Read the committed reservation quantity and assert it equals 1.
    with get_connection() as conn:
        reserved = conn.execute(
            """
            SELECT COALESCE(SUM(quantity), 0)
            FROM reservations
            WHERE ticket_type_id = %s
            """,
            (ticket_type_id,),
        ).fetchone()[0]
    assert reserved == 1, f"Expected 1 reserved ticket, got {reserved}"
    # Read ticket_types.available and assert it equals 0.
    with get_connection() as conn:
        available = conn.execute(
            """
            SELECT available
            FROM ticket_types
            WHERE id = %s
            """,
            (ticket_type_id,),
        ).fetchone()[0]
    assert available == 0, f"Expected 0 available tickets, got {available}"
