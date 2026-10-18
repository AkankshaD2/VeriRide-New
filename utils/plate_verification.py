
import re
from rapidfuzz import fuzz


def normalize_plate(plate):
    """Remove spaces and symbols and standardize the plate."""
    return re.sub(r"[^A-Z0-9]", "", plate.upper())


def verify_plate(expected_plate, detected_plate):
    """
    Compare the registered plate with the plate detected by OCR.
    Returns a status and similarity score.
    """
    expected = normalize_plate(expected_plate)
    detected = normalize_plate(detected_plate)

    if not expected or not detected:
        return {
            "status": "Unable to Verify",
            "similarity": 0,
            "expected_plate": expected,
            "detected_plate": detected,
        }

    similarity = fuzz.ratio(expected, detected)

    if expected == detected:
        status = "Match"
    elif similarity >= 85:
        status = "Needs Manual Verification"
    else:
        status = "Mismatch"

    return {
        "status": status,
        "similarity": round(similarity, 2),
        "expected_plate": expected,
        "detected_plate": detected,
    }
