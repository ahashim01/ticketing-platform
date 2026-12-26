from contextlib import closing
from random import uniform
from time import sleep

import psycopg
from fastapi import APIRouter, HTTPException, Response

from app.db import get_connection
from app.schemas import ReservationCreate

router = APIRouter()

strategy = "row_lock"
RETRY_HEADER = "X-Reservation-Retries"
BACKOFF_SECONDS = (0.010, 0.020, 0.040)


@router.post("/reservations", status_code=201)
def create_reservation(payload: ReservationCreate, response: Response):
    selected = strategy
    if selected != "serializable":
        return _reserve_once(payload, selected)

    retries = 0
    while True:
        try:
            result = _reserve_once(payload, selected)
        except psycopg.errors.SerializationFailure as exc:
            if retries == len(BACKOFF_SECONDS):
                raise HTTPException(
                    status_code=503,
                    detail="Reservation temporarily unavailable",
                    headers={RETRY_HEADER: str(retries)},
                ) from exc
            # The failed connection has already exited, even for a commit failure.
            sleep(uniform(0, BACKOFF_SECONDS[retries]))
            retries += 1
        except HTTPException as exc:
            exc.headers = {**(exc.headers or {}), RETRY_HEADER: str(retries)}
            raise
        else:
            response.headers[RETRY_HEADER] = str(retries)
            return result


def _reserve_once(payload: ReservationCreate, selected: str):
    # psycopg's context manager can exit early if commit itself raises.
    with closing(get_connection()) as conn, conn:
        if selected in ("row_lock", "serializable"):
            query = "SELECT available FROM ticket_types WHERE id = %s"
            if selected == "serializable":
                conn.isolation_level = psycopg.IsolationLevel.SERIALIZABLE
            else:
                query += " FOR UPDATE"
            row = conn.execute(
                query,
                (payload.ticket_type_id,),
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Ticket type not found")
            if row[0] < payload.quantity:
                raise HTTPException(status_code=409, detail="Not enough available tickets")
            remaining = row[0] - payload.quantity
            conn.execute(
                "UPDATE ticket_types SET available = %s WHERE id = %s",
                (remaining, payload.ticket_type_id),
            )
        elif selected == "conditional_update":
            conn.isolation_level = psycopg.IsolationLevel.READ_COMMITTED
            updated = conn.execute(
                """
                UPDATE ticket_types
                SET available = available - %s
                WHERE id = %s AND available >= %s
                RETURNING available
                """,
                (payload.quantity, payload.ticket_type_id, payload.quantity),
            ).fetchone()
            if updated is None:
                # Diagnose the miss only. This read never authorizes a reservation.
                exists = conn.execute(
                    "SELECT 1 FROM ticket_types WHERE id = %s",
                    (payload.ticket_type_id,),
                ).fetchone()
                if exists is None:
                    raise HTTPException(status_code=404, detail="Ticket type not found")
                raise HTTPException(status_code=409, detail="Not enough available tickets")
        else:
            raise ValueError(f"Unknown strategy: {selected}")

        inserted = conn.execute(
            "INSERT INTO reservations (ticket_type_id, quantity) VALUES (%s, %s) RETURNING id",
            (payload.ticket_type_id, payload.quantity),
        ).fetchone()
        if inserted is None:
            raise RuntimeError("INSERT ... RETURNING id returned no row")
        reservation_id = inserted[0]
        return {"reservation_id": reservation_id}
