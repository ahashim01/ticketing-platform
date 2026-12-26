from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")


def get_connection():
    return psycopg.connect(
        host="localhost",
        port=5433,
        dbname="ticketing",
        user="ticketing",
        connect_timeout=3,
    )
