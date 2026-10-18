
from database.db import initialize_database, get_connection
from utils.ride_service import create_booking

initialize_database()

booking_id = create_booking(
    driver_name="Test Driver",
    customer_name="Test Customer",
    customer_phone="9876543210",
    expected_plate="MH12AB1234",
)

print("Booking created successfully!")
print("Booking ID:", booking_id)

with get_connection() as connection:
    booking = connection.execute(
        "SELECT * FROM bookings WHERE booking_id = ?",
        (booking_id,),
    ).fetchone()

print("Saved vehicle plate:", booking["expected_plate"])
print("Booking status:", booking["status"])
