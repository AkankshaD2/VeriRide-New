
import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parent / "veriride.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id TEXT PRIMARY KEY,
                driver_name TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                expected_plate TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Booked',
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS verifications (
                verification_id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id TEXT NOT NULL,
                expected_plate TEXT NOT NULL,
                detected_plate TEXT,
                verification_status TEXT NOT NULL,
                similarity REAL NOT NULL,
                ocr_confidence REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (booking_id)
                    REFERENCES bookings(booking_id)
            )
        """)
