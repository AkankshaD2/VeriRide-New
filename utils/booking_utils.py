
import uuid


def generate_booking_id():
    unique_part = uuid.uuid4().hex[:8].upper()
    return f"VR-{unique_part}"
