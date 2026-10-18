
import re

import easyocr
import numpy as np
from PIL import Image


_reader = None


def get_reader():
    global _reader

    if _reader is None:
        _reader = easyocr.Reader(["en"], gpu=False)

    return _reader


def read_plate_image(uploaded_file):
    """
    Read possible registration-number text from an uploaded image.
    Returns the detected text and OCR confidence.
    """
    image = Image.open(uploaded_file).convert("RGB")
    image_array = np.array(image)

    reader = get_reader()
    results = reader.readtext(image_array)

    candidates = []

    for _, text, confidence in results:
        cleaned = re.sub(r"[^A-Z0-9]", "", text.upper())

        if len(cleaned) >= 4:
            candidates.append({
                "text": cleaned,
                "confidence": round(float(confidence), 3),
            })

    if not candidates:
        return {
            "detected_plate": "",
            "confidence": 0.0,
        }

    best = max(candidates, key=lambda item: item["confidence"])

    return {
        "detected_plate": best["text"],
        "confidence": best["confidence"],
    }
