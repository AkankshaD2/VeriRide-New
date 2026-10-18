
from database.db import get_connection


def get_booking(booking_id):
    booking_id = booking_id.strip().upper()

    if not booking_id:
        return None

    with get_connection() as connection:
        booking = connection.execute(
            """
            SELECT
                booking_id,
                driver_name,
                customer_name,
                expected_plate,
                status,
                created_at
            FROM bookings
            WHERE booking_id = ?
            """,
            (booking_id,),
        ).fetchone()

    return dict(booking) if booking else None
