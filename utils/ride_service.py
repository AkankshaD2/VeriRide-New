from datetime import datetime
from datetime import datetime
from database.db import get_connection
from utils.booking_utils import generate_booking_id


def create_booking(
    driver_name,
    customer_name,
    customer_phone,
    expected_plate,
):
    booking_id = generate_booking_id()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO bookings (
                booking_id,
                driver_name,
                customer_name,
                customer_phone,
                expected_plate,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking_id,
                driver_name.strip(),
                customer_name.strip(),
                customer_phone.strip(),
                expected_plate.strip().upper(),
                "Booked",
                datetime.now().isoformat(timespec="seconds"),
            ),
        )

    return booking_id


def save_verification(
    booking_id,
    expected_plate,
    detected_plate,
    verification_status,
    similarity,
    ocr_confidence,
):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO verifications (
                booking_id,
                expected_plate,
                detected_plate,
                verification_status,
                similarity,
                ocr_confidence,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking_id,
                expected_plate,
                detected_plate,
                verification_status,
                similarity,
                ocr_confidence,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )


def get_verification_history(booking_id):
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

        return [dict(row) for row in rows]
