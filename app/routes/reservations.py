from fastapi import APIRouter, HTTPException

from app.db import get_connection
from app.schemas import ReservationCreate

router = APIRouter()

strategy = "row_lock"


@router.post("/reservations", status_code=201)
def create_reservation(payload: ReservationCreate):
    with get_connection() as conn:
        if strategy == "row_lock":
            row = conn.execute(
                "SELECT available FROM ticket_types WHERE id = %s FOR UPDATE",
                (payload.ticket_type_id,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT available FROM ticket_types WHERE id = %s",
                (payload.ticket_type_id,),
            ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Ticket type not found")
        if row[0] < payload.quantity:
            raise HTTPException(status_code=409, detail="Not enough available tickets")
        remaining = row[0] - payload.quantity
        conn.execute(
            "UPDATE ticket_types SET available =  %s WHERE id = %s",
            (remaining, payload.ticket_type_id),
        )
        inserted = conn.execute(
            "INSERT INTO reservations (ticket_type_id, quantity) VALUES (%s, %s) RETURNING id",
            (payload.ticket_type_id, payload.quantity),
        ).fetchone()
        if inserted is None:
            raise RuntimeError("INSERT ... RETURNING id returned no row")
        reservation_id = inserted[0]
        return {"reservation_id": reservation_id}
