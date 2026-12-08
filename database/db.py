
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


def get_verification_statistics(booking_id=None):
    """Return verification counts from the existing database."""
    query = """
        SELECT
            COUNT(*) AS total_attempts,
            SUM(CASE WHEN verification_status = 'Match'
                THEN 1 ELSE 0 END) AS matches,
            SUM(CASE WHEN verification_status = 'Mismatch'
                THEN 1 ELSE 0 END) AS mismatches,
            SUM(CASE WHEN verification_status IN (
                'Needs Manual Verification',
                'Unable to Verify'
            ) THEN 1 ELSE 0 END) AS manual_reviews
        FROM verifications
    """
    parameters = ()

    if booking_id is not None:
        query += " WHERE booking_id = ?"
        parameters = (booking_id,)

    with get_connection() as connection:
        row = connection.execute(query, parameters).fetchone()

    return {
        "total_attempts": row["total_attempts"] or 0,
        "matches": row["matches"] or 0,
        "mismatches": row["mismatches"] or 0,
        "manual_reviews": row["manual_reviews"] or 0,
    }


def get_verification_history(booking_id):
    """Return verification attempts for one booking."""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                verification_id,
                booking_id,
                expected_plate,
                detected_plate,
                verification_status,
                similarity,
                ocr_confidence,
                created_at
            FROM verifications
            WHERE booking_id = ?
            ORDER BY verification_id DESC
            """,
            (booking_id,),
        ).fetchall()

    return rows


def get_ride_timeline(booking_id):
    """Build a chronological timeline from recorded ride events."""
    events = []

    with get_connection() as connection:
        # 1. Booking creation
        booking = connection.execute(
            """
            SELECT booking_id, created_at, status
            FROM bookings
            WHERE booking_id = ?
            """,
            (booking_id,),
        ).fetchone()

        if not booking:
            return []

        events.append({
            "timestamp": booking["created_at"],
            "event": "Booking Created",
            "details": f"Booking status: {booking['status']}",
        })

        # 2. Actual vehicle verification attempts
        rows = connection.execute(
            """
            SELECT created_at, verification_status,
                   expected_plate, detected_plate, similarity
            FROM verifications
            WHERE booking_id = ?
            """,
            (booking_id,),
        ).fetchall()

        for row in rows:
            events.append({
                "timestamp": row["created_at"],
                "event": f"Vehicle Verification: {row['verification_status']}",
                "details": (
                    f"Expected: {row['expected_plate']} | "
                    f"Detected: {row['detected_plate'] or 'Not available'} | "
                    f"Similarity: {row['similarity']}%"
                ),
            })

        # 3. Tracking session creation and latest recorded location
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

        if "live_tracking_sessions" in tables:
            sessions = connection.execute(
                """
                SELECT token, created_at, active
                FROM live_tracking_sessions
                WHERE booking_id = ?
                """,
                (booking_id,),
            ).fetchall()

            for session in sessions:
                events.append({
                    "timestamp": session["created_at"],
                    "event": "Live Tracking Session Created",
                    "details": (
                        "Current session status: "
                        + ("Active" if session["active"] else "Stopped")
                    ),
                })

                if "live_locations" in tables:
                    location = connection.execute(
                        """
                        SELECT updated_at, latitude, longitude, accuracy
                        FROM live_locations
                        WHERE token = ?
                        """,
                        (session["token"],),
                    ).fetchone()

                    if location:
                        events.append({
                            "timestamp": location["updated_at"],
                            "event": "Latest Location Recorded",
                            "details": (
                                f"Coordinates: {location['latitude']}, "
                                f"{location['longitude']} | "
                                f"Accuracy: {location['accuracy']} metres"
                                if location["accuracy"] is not None
                                else (
                                    f"Coordinates: {location['latitude']}, "
                                    f"{location['longitude']}"
                                )
                            ),
                        })

    # Sort newest/oldest by timestamp; display oldest first.
    from datetime import datetime

    def parse_timestamp(event):
        try:
            return datetime.fromisoformat(
                str(event["timestamp"]).replace("Z", "+00:00")
            ).timestamp()
        except (ValueError, TypeError, OSError):
            return float("-inf")

    events.sort(key=parse_timestamp)
    return events
