from pydantic import BaseModel, Field


class ReservationCreate(BaseModel):
    ticket_type_id: int
    quantity: int = Field(ge=1)
