
import re
from rapidfuzz import fuzz


def normalize_plate(plate):
    """Remove spaces and symbols and standardize the plate."""
    return re.sub(r"[^A-Z0-9]", "", plate.upper())


def verify_plate(
    expected_plate,
    detected_plate,
    ocr_confidence=None,
    min_ocr_confidence=0.50,
):
    """
    Compare the expected and OCR-detected plates.

    Low OCR confidence triggers manual review.
    The confidence threshold is configurable and should be
    validated using labelled test images.
    """
    expected = normalize_plate(expected_plate or "")
    detected = normalize_plate(detected_plate or "")

    confidence = (
        round(float(ocr_confidence), 3)
        if ocr_confidence is not None
        else None
    )

    if not expected or not detected:
        status = "Unable to Verify"
        similarity = 0

    else:
        similarity = round(fuzz.ratio(expected, detected), 2)

        if expected == detected:
            status = "Match"
        elif similarity >= 85:
            status = "Needs Manual Verification"
        else:
            status = "Mismatch"

        # Low-confidence OCR should not produce an automatic match.
        if (
            confidence is not None
            and confidence < min_ocr_confidence
        ):
            status = "Needs Manual Verification"

    return {
        "status": status,
        "similarity": similarity,
        "expected_plate": expected,
        "detected_plate": detected,
        "ocr_confidence": confidence,
    }
