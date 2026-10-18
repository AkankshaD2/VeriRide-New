
from utils.ride_service import (
    create_booking,
    save_verification,
    get_verification_history,
)
from utils.plate_verification import verify_plate
from utils.plate_ocr import read_plate_image
from utils.customer_service import get_booking
from database.db import initialize_database, DATABASE_PATH

import streamlit as st
import urllib.parse
import os
import secrets
import sqlite3
from pathlib import Path
from datetime import datetime


# ================= PAGE CONFIGURATION =================

st.set_page_config(
    page_title="VeriRide",
    page_icon="🚗",
    layout="wide",
)


initialize_database()

DB_PATH = DATABASE_PATH

TRACKER_PUBLIC_URL = os.getenv(
    "VERIRIDE_TRACKER_PUBLIC_URL",
    "http://localhost:5000",
)


def get_or_create_tracking_token(booking_id):
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS live_tracking_sessions (
                token TEXT PRIMARY KEY,
                booking_id TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        row = conn.execute(
            """
            SELECT token
            FROM live_tracking_sessions
            WHERE booking_id = ?
            """,
            (booking_id,),
        ).fetchone()

        if row:
            return row[0]

        token = secrets.token_urlsafe(32)

        conn.execute("""
            INSERT INTO live_tracking_sessions
                (token, booking_id, active, created_at)
            VALUES (?, ?, 0, ?)
        """, (
            token,
            booking_id,
            datetime.now().isoformat(),
        ))

        return token


st.title("🚗 VeriRide")
st.caption("Verify before you ride")

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose interface",
    ["Driver Interface", "Customer Interface"],
)


# ================= DRIVER INTERFACE =================

if page == "Driver Interface":
    st.header("🚘 Driver Interface")
    st.write("Enter the ride details to create a booking.")

    with st.form("driver_booking_form"):
        driver_name = st.text_input("Driver name")
        customer_name = st.text_input("Customer name")

        customer_phone = st.text_input(
            "Customer mobile number",
            placeholder="10-digit mobile number",
        )

        expected_plate = st.text_input(
            "Vehicle registration number",
            placeholder="e.g. MH12AB1234",
        )

        submitted = st.form_submit_button(
            "Request Ride",
            type="primary",
        )

    if submitted:
        if not all([
            driver_name.strip(),
            customer_name.strip(),
            customer_phone.strip(),
            expected_plate.strip(),
        ]):
            st.error("Please fill in all fields.")

        elif not (
            customer_phone.strip().isdigit()
            and len(customer_phone.strip()) == 10
        ):
            st.error("Enter a valid 10-digit mobile number.")

        else:
            try:
                booking_id = create_booking(
                    driver_name=driver_name.strip(),
                    customer_name=customer_name.strip(),
                    customer_phone=customer_phone.strip(),
                    expected_plate=expected_plate.strip().upper(),
                )

                st.session_state["created_booking_id"] = booking_id

                st.success("Ride booked successfully!")
                st.subheader("Booking Confirmation")

                st.write("**Your Booking ID:**")
                st.code(booking_id, language=None)

                st.write(
                    f"**Vehicle:** {expected_plate.strip().upper()}"
                )
                st.write(f"**Customer:** {customer_name.strip()}")

                st.info(
                    "Save your Booking ID. The customer needs it "
                    "to find and verify this ride."
                )

            except Exception as error:
                st.error(f"Could not create booking: {error}")


# ================= CUSTOMER INTERFACE =================

elif page == "Customer Interface":
    st.header("🧍 Customer Interface")

    st.write(
        "Enter your Booking ID to view your ride details "
        "and verify the arriving vehicle."
    )

    booking_id_input = st.text_input(
        "Booking ID",
        placeholder="e.g. VR-A82F19C4",
    )

    if st.button("Find My Ride", type="primary"):
        if not booking_id_input.strip():
            st.warning("Please enter your Booking ID.")
            st.session_state.pop("customer_booking", None)

        else:
            try:
                found_booking = get_booking(
                    booking_id_input.strip().upper()
                )

                if found_booking:
                    st.session_state["customer_booking"] = found_booking
                else:
                    st.session_state.pop("customer_booking", None)
                    st.error(
                        "Booking not found. Please check your Booking ID."
                    )

            except Exception as error:
                st.error(f"Could not retrieve booking: {error}")

    booking = st.session_state.get("customer_booking")

    if booking:
        st.success("Your booking was found!")

        st.subheader("Your Ride Details")
        st.write("**Booking ID:**")
        st.code(booking["booking_id"], language=None)

        st.write(f"**Driver:** {booking['driver_name']}")
        st.write(
            f"**Registered vehicle:** {booking['expected_plate']}"
        )
        st.write(f"**Booking status:** {booking['status']}")

        # ================= EMERGENCY CONTACT =================

        st.divider()
        st.subheader("🆘 Emergency Contact")

        emergency_phone = st.text_input(
            "Trusted contact's mobile number",
            placeholder="Enter 10-digit mobile number",
            max_chars=10,
            key=f"emergency_phone_{booking['booking_id']}",
        )

        if emergency_phone:
            if (
                emergency_phone.isdigit()
                and len(emergency_phone) == 10
            ):
                st.success("Emergency contact number entered.")
            else:
                st.warning(
                    "Please enter a valid 10-digit mobile number."
                )

        # ================= LIVE LOCATION SHARING =================

        st.divider()
        st.subheader("🛰️ Live Location Sharing")

        tracking_token = get_or_create_tracking_token(
            booking["booking_id"]
        )

        tracker_base_url = TRACKER_PUBLIC_URL.rstrip("/")

        start_url = (
            f"{tracker_base_url}/start/{tracking_token}"
        )

        live_url = (
            f"{tracker_base_url}/live/{tracking_token}"
        )

        st.write(
            "Open the page below and press Start sharing. "
            "Keep that page open while sharing is active."
        )

        st.link_button(
            "▶️ Start Live Location Sharing",
            start_url,
        )

        st.caption(
            "Your trusted contact can view your location "
            "using the private tracking link."
        )

        # ================= NUMBER PLATE VERIFICATION =================

        st.divider()
        st.subheader("🔎 Verify Vehicle Number Plate")

        st.write(
            "Upload a clear photo of the arriving vehicle's "
            "number plate."
        )

        uploaded_image = st.file_uploader(
            "Upload number plate image",
            type=["jpg", "jpeg", "png"],
            key="plate_image",
        )

        if uploaded_image is not None:
            st.image(
                uploaded_image,
                caption="Uploaded vehicle image",
                use_container_width=True,
            )

            if st.button(
                "Read and Verify Plate",
                type="primary",
            ):
                try:
                    with st.spinner("Reading number plate..."):
                        ocr_result = read_plate_image(uploaded_image)

                    detected_plate = ocr_result["detected_plate"]
                    confidence = ocr_result["confidence"]

                    if not detected_plate:
                        st.warning(
                            "Unable to read the number plate. "
                            "Try a clearer, well-lit image."
                        )

                    else:
                        result = verify_plate(
                            booking["expected_plate"],
                            detected_plate,
                        )

                        save_verification(
                            booking_id=booking["booking_id"],
                            expected_plate=result["expected_plate"],
                            detected_plate=detected_plate,
                            verification_status=result["status"],
                            similarity=result["similarity"],
                            ocr_confidence=confidence,
                        )

                        st.write(
                            f"**Registered plate:** "
                            f"{result['expected_plate']}"
                        )
                        st.write(
                            f"**OCR-detected text:** {detected_plate}"
                        )
                        st.write(
                            f"**OCR confidence:** {confidence:.1%}"
                        )
                        st.write(
                            f"**Text similarity:** "
                            f"{result['similarity']}%"
                        )

                        # ---------- MATCH ----------

                        if result["status"] == "Match":
                            st.success(
                                "✅ Plate text matches the booking. "
                                "Still verify the vehicle and driver."
                            )

                        # ---------- MISMATCH ----------

                        elif result["status"] == "Mismatch":
                            st.error(
                                "🚨 Plate mismatch. Do not board until "
                                "the vehicle is independently verified."
                            )

                            if (
                                emergency_phone.isdigit()
                                and len(emergency_phone) == 10
                            ):
                                message = (
                                    "🚨 VeriRide Emergency Alert!\n"
                                    f"Booking ID: {booking['booking_id']}\n"
                                    "WARNING: The arriving vehicle's "
                                    "number plate does not match.\n"
                                    f"Expected plate: "
                                    f"{result['expected_plate']}\n"
                                    f"Detected plate: {detected_plate}\n"
                                    "\n📍 VeriRide Live Location:\n"
                                    f"{live_url}\n"
                                    "\nOpen the link to view location "
                                    "updates if live sharing is active.\n"
                                    "\nPlease contact me immediately. "
                                    "I may need assistance."
                                )

                                whatsapp_url = (
                                    "https://wa.me/91"
                                    + emergency_phone
                                    + "?text="
                                    + urllib.parse.quote(message)
                                )

                                st.warning(
                                    "Review the emergency alert and "
                                    "send it to your trusted contact."
                                )

                                st.link_button(
                                    "🆘 Open WhatsApp Emergency Alert",
                                    whatsapp_url,
                                    type="primary",
                                )

                                st.caption(
                                    "WhatsApp opens with a prefilled "
                                    "message. Review it and press Send "
                                    "yourself."
                                )

                            else:
                                st.info(
                                    "Enter a valid emergency contact "
                                    "number above to enable the alert."
                                )

                        # ---------- SIMILAR PLATE ----------

                        elif (
                            result["status"]
                            == "Needs Manual Verification"
                        ):
                            st.warning(
                                "⚠️ Similar but not identical. "
                                "Do not board until manually verified."
                            )

                        # ---------- OTHER RESULT ----------

                        else:
                            st.warning(
                                "Unable to verify. Please retry with "
                                "a clearer image."
                            )

                        st.caption(
                            "The result checks the plate text only. "
                            "It does not independently authenticate "
                            "the vehicle or driver."
                        )

                except Exception as error:
                    st.error(
                        "Could not process or save verification: "
                        f"{error}"
                    )

        # ================= VERIFICATION HISTORY =================

        st.divider()
        st.subheader("📋 Verification History")

        try:
            history = get_verification_history(
                booking["booking_id"]
            )

            if history:
                for record in history:
                    with st.expander(
                        f"Attempt {record['verification_id']} — "
                        f"{record['verification_status']} — "
                        f"{record['created_at']}"
                    ):
                        st.write(
                            f"**Expected plate:** "
                            f"{record['expected_plate']}"
                        )
                        st.write(
                            f"**Detected plate:** "
                            f"{record['detected_plate'] or 'Not detected'}"
                        )
                        st.write(
                            f"**Similarity:** {record['similarity']}%"
                        )
                        st.write(
                            f"**OCR confidence:** "
                            f"{record['ocr_confidence']:.1%}"
                        )
            else:
                st.info(
                    "No verification attempts recorded for this booking yet."
                )

        except Exception as error:
            st.error(
                f"Could not load verification history: {error}"
            )


# ================= FOOTER =================

st.divider()
st.caption("VeriRide | Vehicle Verification and Ride Safety")
