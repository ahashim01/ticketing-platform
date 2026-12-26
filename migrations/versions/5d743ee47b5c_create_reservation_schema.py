"""create reservation schema

Revision ID: 5d743ee47b5c
Revises:
Create Date: 2026-11-29 15:05:36.405775

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5d743ee47b5c"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
    CREATE TABLE events (
        id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        name VARCHAR(255) NOT NULL
    );
    """)
    op.execute("""
    CREATE TABLE ticket_types (
        id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        event_id INTEGER NOT NULL REFERENCES events(id),
        capacity INTEGER NOT NULL,
        available INTEGER NOT NULL,

        CONSTRAINT ck_available CHECK (available <= capacity AND available >= 0)
    );
    """)
    op.execute("""
    CREATE TABLE reservations (
        id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        ticket_type_id INTEGER NOT NULL REFERENCES ticket_types(id),
        quantity INTEGER NOT NULL,

        CONSTRAINT ck_quantity CHECK (quantity >= 1)
    );
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TABLE reservations;")
    op.execute("DROP TABLE ticket_types;")
    op.execute("DROP TABLE events;")
