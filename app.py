from database.db import get_ride_timeline
from utils.ride_service import (
    create_booking,
    save_verification,
    get_verification_history,
)
from utils.plate_verification import verify_plate
from utils.plate_ocr import read_plate_image
from utils.customer_service import get_booking
from database.db import (
    initialize_database,
    DATABASE_PATH,
    get_verification_statistics,
)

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


# ================= THEME & CUSTOM CSS =================

st.markdown("""
<style>
    /* Main App Light Theme */
    .stApp {
        background-color: #F8FAFC !important;
        color: #334155 !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
    }

    /* Headings */
    h1, h2, h3, h4, h5, h6 {
        color: #0F172A !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
    }

    /* Top Padding Adjustment */
    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1100px !important;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #FFFFFF !important;
        border-right: 1px solid #E2E8F0 !important;
    }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
        color: #0F172A !important;
    }

    /* Input Fields */
    .stTextInput > div > div > input {
        background-color: #FFFFFF !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
        color: #0F172A !important;
        font-size: 14px !important;
        padding: 10px 12px !important;
    }
    .stTextInput > div > div > input:focus {
        border-color: #0D9488 !important;
        box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.2) !important;
    }
    .stTextInput label, .stFileUploader label {
        color: #1E293B !important;
        font-weight: 600 !important;
        font-size: 13px !important;
    }

    /* Buttons */
    button[kind="primary"], .stFormSubmitButton > button {
        background-color: #0D9488 !important;
        color: #FFFFFF !important;
        border: 1px solid #0D9488 !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        padding: 0.5rem 1.25rem !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 1px 3px rgba(13, 148, 136, 0.2) !important;
    }
    button[kind="primary"]:hover, .stFormSubmitButton > button:hover {
        background-color: #0F766E !important;
        border-color: #0F766E !important;
        box-shadow: 0 4px 6px -1px rgba(13, 148, 136, 0.3) !important;
    }

    /* Link Buttons */
    .stLinkButton > a {
        background-color: #0D9488 !important;
        color: #FFFFFF !important;
        border: 1px solid #0D9488 !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        text-decoration: none !important;
        transition: all 0.2s ease !important;
        display: inline-flex !important;
        justify-content: center !important;
    }
    .stLinkButton > a:hover {
        background-color: #0F766E !important;
        border-color: #0F766E !important;
        color: #FFFFFF !important;
    }

    /* Metrics Cards */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 10px !important;
        padding: 14px 18px !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04) !important;
    }
    div[data-testid="stMetricLabel"] p {
        color: #64748B !important;
        font-size: 12px !important;
        font-weight: 600 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.5px !important;
    }
    div[data-testid="stMetricValue"] {
        color: #0F172A !important;
        font-weight: 700 !important;
    }

    /* Form Container */
    div[data-testid="stForm"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 12px !important;
        padding: 24px !important;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04) !important;
    }

    /* Expanders */
    .streamlit-expanderHeader {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 8px !important;
        color: #0F172A !important;
        font-weight: 600 !important;
    }
</style>
""", unsafe_allow_html=True)


# ================= BRAND HEADER =================

st.markdown("""
<div style="margin-bottom: 24px;">
  <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; border-bottom: 1px solid #E2E8F0; padding-bottom: 16px;">
    <div>
      <div style="display: flex; align-items: center; gap: 10px;">
        <span style="font-size: 30px;">🚗</span>
        <h1 style="margin: 0; font-size: 28px; color: #0F172A; font-weight: 800; display: inline;">VeriRide</h1>
        <span style="background: #CCFBF1; color: #0F766E; font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 12px; text-transform: uppercase; letter-spacing: 0.5px;">Vehicle Authentication</span>
      </div>
      <p style="margin: 4px 0 0 0; color: #64748B; font-size: 14px;">Intelligent dual-party vehicle verification & passenger safety platform</p>
    </div>
    <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 8px 14px; font-size: 12px; color: #475569; font-weight: 500; box-shadow: 0 1px 2px rgba(0,0,0,0.03);">
      🛡️ Secure Ride Verification System
    </div>
  </div>
</div>
""", unsafe_allow_html=True)


# ================= NAVIGATION SIDEBAR =================

with st.sidebar:
    st.markdown("""
    <div style="padding: 4px 0 14px 0;">
      <div style="font-size: 18px; font-weight: 800; color: #0F172A;">🚗 VeriRide Portal</div>
      <div style="font-size: 12px; color: #64748B;">Role-Based Access</div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Choose interface",
        ["Driver Interface", "Customer Interface"],
    )

    st.markdown("---")

    st.markdown("""
    <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px; font-size: 12px; color: #475569;">
      <div style="font-weight: 700; color: #0F172A; margin-bottom: 6px;">System Health</div>
      <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">
        <span style="color: #0D9488; font-size: 10px;">●</span> Database: <strong>Connected (SQLite)</strong>
      </div>
      <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">
        <span style="color: #0D9488; font-size: 10px;">●</span> OCR Engine: <strong>EasyOCR Ready</strong>
      </div>
      <div style="display: flex; align-items: center; gap: 6px;">
        <span style="color: #0D9488; font-size: 10px;">●</span> GPS Tracking: <strong>Active</strong>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ================= DRIVER INTERFACE =================

if page == "Driver Interface":
    st.markdown("""
    <div style="margin-bottom: 20px;">
      <h2 style="margin: 0; font-size: 22px; color: #0F172A;">🚘 Driver Dispatch & Booking</h2>
      <p style="margin: 4px 0 0 0; color: #64748B; font-size: 14px;">Register ride details and generate a verified Booking ID for the customer.</p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("driver_booking_form"):
        st.markdown("<div style='font-size: 14px; font-weight: 600; color: #1E293B; margin-bottom: 8px;'>Ride Registration Details</div>", unsafe_allow_html=True)
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            driver_name = st.text_input(
                "Driver name", placeholder="e.g. Ramesh Sharma")
            customer_phone = st.text_input(
                "Customer mobile number",
                placeholder="10-digit mobile number",
                max_chars=10,
            )
        with col_d2:
            customer_name = st.text_input(
                "Customer name", placeholder="e.g. Priya Patel")
            expected_plate = st.text_input(
                "Vehicle registration number",
                placeholder="e.g. MH12AB1234",
            )

        submitted = st.form_submit_button(
            "Request Ride",
            type="primary",
            use_container_width=True,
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

                st.markdown(f"""
                <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-top: 4px solid #0D9488; border-radius: 12px; padding: 22px; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05); margin-top: 20px;">
                  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; margin-bottom: 14px;">
                    <div>
                      <div style="font-size: 11px; font-weight: 700; color: #0D9488; text-transform: uppercase; letter-spacing: 0.5px;">Official Dispatch Token</div>
                      <div style="font-size: 20px; font-weight: 800; color: #0F172A; margin-top: 2px;">Booking Confirmation</div>
                    </div>
                    <span style="background: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 20px;">
                      ● Confirmed
                    </span>
                  </div>
                  <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 16px;">
                    <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px;">
                      <div style="font-size: 11px; color: #64748B; font-weight: 600; text-transform: uppercase;">Vehicle Registration</div>
                      <div style="font-size: 16px; font-weight: 800; color: #0F172A; font-family: monospace; letter-spacing: 1px; margin-top: 2px;">{expected_plate.strip().upper()}</div>
                    </div>
                    <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px;">
                      <div style="font-size: 11px; color: #64748B; font-weight: 600; text-transform: uppercase;">Customer Name</div>
                      <div style="font-size: 16px; font-weight: 700; color: #0F172A; margin-top: 2px;">{customer_name.strip()}</div>
                    </div>
                  </div>
                  <div style="font-size: 13px; color: #475569; background: #F0FDF4; border-left: 3px solid #0D9488; padding: 10px 14px; border-radius: 6px;">
                    📌 <strong>Passenger Verification:</strong> Share your Booking ID with the customer to verify before boarding.
                  </div>
                </div>
                """, unsafe_allow_html=True)

                st.write("**Your Booking ID (Click to Copy):**")
                st.code(booking_id, language=None)

            except Exception as error:
                st.error(f"Could not create booking: {error}")


# ================= CUSTOMER INTERFACE =================

elif page == "Customer Interface":
    st.markdown("""
    <div style="margin-bottom: 20px;">
      <h2 style="margin: 0; font-size: 22px; color: #0F172A;">🧍 Customer Verification Interface</h2>
      <p style="margin: 4px 0 0 0; color: #64748B; font-size: 14px;">Enter your Booking ID to inspect vehicle details, configure emergency alerts, and verify the arriving vehicle.</p>
    </div>
    """, unsafe_allow_html=True)

    col_search1, col_search2 = st.columns([3, 1])
    with col_search1:
        booking_id_input = st.text_input(
            "Booking ID",
            placeholder="e.g. VR-A82F19C4",
            help="Enter the 11-character token provided by your driver",
        )
    with col_search2:
        st.write("")
        st.write("")
        search_clicked = st.button(
            "Find My Ride", type="primary", use_container_width=True)

    if search_clicked:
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
        st.markdown(f"""
        <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 22px; box-shadow: 0 4px 10px rgba(15, 23, 42, 0.04); margin-top: 14px; margin-bottom: 24px;">
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; border-bottom: 1px solid #F1F5F9; padding-bottom: 12px; margin-bottom: 16px;">
            <div style="display: flex; align-items: center; gap: 8px;">
              <span style="font-size: 18px;">✅</span>
              <span style="font-size: 16px; font-weight: 700; color: #0F172A;">Verified Booking Record</span>
            </div>
            <span style="background: #CCFBF1; color: #0F766E; border: 1px solid #99F6E4; font-size: 12px; font-weight: 700; padding: 3px 10px; border-radius: 12px;">
              Status: {booking['status']}
            </span>
          </div>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px;">
            <div>
              <div style="font-size: 11px; color: #64748B; font-weight: 600; text-transform: uppercase;">Booking Reference</div>
              <div style="font-size: 16px; font-weight: 800; color: #0F172A; font-family: monospace; margin-top: 4px;">{booking['booking_id']}</div>
            </div>
            <div>
              <div style="font-size: 11px; color: #64748B; font-weight: 600; text-transform: uppercase;">Assigned Driver</div>
              <div style="font-size: 16px; font-weight: 700; color: #0F172A; margin-top: 4px;">{booking['driver_name']}</div>
            </div>
            <div>
              <div style="font-size: 11px; color: #64748B; font-weight: 600; text-transform: uppercase;">Registered Plate</div>
              <div style="margin-top: 4px;">
                <span style="background: #FFFFFF; color: #0F172A; border: 2px solid #0F172A; border-radius: 4px; padding: 2px 8px; font-family: monospace; font-size: 15px; font-weight: 800; letter-spacing: 1px;">
                  {booking['expected_plate']}
                </span>
              </div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("📋 Copy Booking ID Reference", expanded=False):
            st.code(booking["booking_id"], language=None)

        # ================= RIDE SAFETY TIMELINE =================
        st.divider()
        st.markdown("### 🕒 Ride Safety Timeline")
        st.caption(
            "Chronological history from recorded booking, "
            "verification, and tracking data."
        )

        timeline = get_ride_timeline(booking["booking_id"])

        if not timeline:
            st.info("No timeline events are available yet.")
        else:
            for item in timeline:
                with st.container(border=True):
                    col_icon, col_event = st.columns([1, 5])

                    event_name = item["event"].lower()

                    if "booking" in event_name:
                        icon = "📘"
                    elif "verification" in event_name:
                        icon = "🔎"
                    elif "location" in event_name:
                        icon = "📍"
                    elif "tracking" in event_name:
                        icon = "🛰️"
                    else:
                        icon = "📌"

                    with col_icon:
                        st.markdown(f"## {icon}")

                    with col_event:
                        st.markdown(f"**{item['event']}**")
                        st.caption(str(item["timestamp"]))
                        st.write(item["details"])

        # ================= PASSENGER SAFETY CENTER =================

        st.markdown("""
        <div style="margin-top: 24px; margin-bottom: 14px;">
          <h3 style="margin: 0; font-size: 18px; color: #0F172A;">🛡️ Passenger Safety Center</h3>
          <p style="margin: 2px 0 0 0; color: #64748B; font-size: 13px;">Configure your emergency broadcast channel and activate live GPS location sharing.</p>
        </div>
        """, unsafe_allow_html=True)

        col_safe1, col_safe2 = st.columns(2)

        with col_safe1:
            st.markdown("""
            <div style="font-size: 14px; font-weight: 700; color: #0F172A; margin-bottom: 6px;">
              🆘 Emergency Contact
            </div>
            <div style="font-size: 12px; color: #64748B; margin-bottom: 10px;">
              Receive instant WhatsApp alerts if vehicle plate mismatch occurs.
            </div>
            """, unsafe_allow_html=True)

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
                    st.success("Emergency contact number verified.")
                else:
                    st.warning(
                        "Please enter a valid 10-digit mobile number."
                    )

        with col_safe2:
            st.markdown("""
            <div style="font-size: 14px; font-weight: 700; color: #0F172A; margin-bottom: 6px;">
              🛰️ Live GPS Location Sharing
            </div>
            <div style="font-size: 12px; color: #64748B; margin-bottom: 10px;">
              Broadcast real-time location to your emergency contact.
            </div>
            """, unsafe_allow_html=True)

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

            st.link_button(
                "▶️ Start Live Location Sharing",
                start_url,
                use_container_width=True,
            )

            st.caption(
                "Keep the sharing page open in your browser while tracking is active."
            )

            st.divider()
            st.markdown("#### 🚨 Emergency SOS")

            st.caption(
                "Need help during your ride? Prepare an alert "
                "for your trusted emergency contact."
            )

            sos_confirmed = st.checkbox(
                "I need emergency assistance",
                key=f"sos_confirm_{booking['booking_id']}",
            )

            if st.button(
                "🆘 Prepare SOS Alert",
                type="primary",
                use_container_width=True,
                key=f"sos_button_{booking['booking_id']}",
            ):
                if not sos_confirmed:
                    st.warning(
                        "Please confirm the emergency before "
                        "preparing the SOS alert."
                    )
                elif not emergency_phone.isdigit() or len(emergency_phone) != 10:
                    st.error(
                        "Enter a valid 10-digit trusted contact "
                        "number in the Emergency Contact field."
                    )
                else:
                    sos_message = (
                        "🚨 VERIRIDE EMERGENCY SOS\n"
                        f"Booking ID: {booking['booking_id']}\n"
                        f"Registered plate: {booking['expected_plate']}\n"
                        "The passenger may need assistance.\n\n"
                        f"Live location link: {live_url}\n"
                        "Open the link if location sharing is active.\n\n"
                        "Please contact me as soon as possible."
                    )

                    sos_url = (
                        "https://wa.me/91"
                        + emergency_phone
                        + "?text="
                        + urllib.parse.quote(sos_message)
                    )

                    st.link_button(
                        "📲 Open WhatsApp SOS",
                        sos_url,
                        type="primary",
                        use_container_width=True,
                    )

                    st.info(
                        "WhatsApp will open with a prepared message. "
                        "Review it and press Send. Location sharing "
                        "must be active for the live location link "
                        "to show current coordinates."
                    )

        # ================= NUMBER PLATE VERIFICATION =================

        st.divider()
        st.markdown("""
        <div style="margin-top: 10px; margin-bottom: 14px;">
          <h3 style="margin: 0; font-size: 18px; color: #0F172A;">🔎 Vehicle Number Plate Verification</h3>
          <p style="margin: 2px 0 0 0; color: #64748B; font-size: 13px;">Upload an image of the arriving vehicle's number plate for optical character recognition and automated matching.</p>
        </div>
        """, unsafe_allow_html=True)

        uploaded_image = st.file_uploader(
            "Upload number plate image",
            type=["jpg", "jpeg", "png"],
            key="plate_image",
        )

        if uploaded_image is not None:
            st.image(
                uploaded_image,
                caption="Arriving Vehicle Image",
                use_container_width=True,
            )

            if st.button(
                "Read and Verify Plate",
                type="primary",
                use_container_width=True,
            ):
                try:
                    with st.spinner("Reading number plate with EasyOCR..."):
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
                            ocr_confidence=confidence,
                        )

                        save_verification(
                            booking_id=booking["booking_id"],
                            expected_plate=result["expected_plate"],
                            detected_plate=detected_plate,
                            verification_status=result["status"],
                            similarity=result["similarity"],
                            ocr_confidence=confidence,
                        )

                        # Display comparison metrics
                        st.markdown(
                            "<div style='margin-top: 14px; margin-bottom: 8px; font-weight: 600; color: #1E293B;'>Analysis Telemetry</div>", unsafe_allow_html=True)
                        m1, m2, m3, m4 = st.columns(4)
                        with m1:
                            st.metric("Registered Plate",
                                      result['expected_plate'])
                        with m2:
                            st.metric("Detected Plate", detected_plate)
                        with m3:
                            st.metric("OCR Confidence", f"{confidence:.1%}")
                        with m4:
                            st.metric("Similarity Score",
                                      f"{result['similarity']}%")

                        # ---------- MATCH ----------

                        if result["status"] == "Match":
                            st.markdown("""
                            <div style="background: #F0FDF4; border: 1px solid #86EFAC; border-left: 6px solid #16A34A; border-radius: 8px; padding: 16px; margin: 16px 0;">
                              <div style="display: flex; align-items: center; gap: 8px; color: #166534; font-size: 16px; font-weight: 700;">
                                <span>✅</span> Number plate matches the booking.
                              </div>
                              <div style="color: #15803D; font-size: 13px; margin-top: 6px;">
                                The arriving plate text corresponds with your booking details. Always verify the driver's identity and confirm ride details before boarding.
                              </div>
                            </div>
                            """, unsafe_allow_html=True)

                        # ---------- MISMATCH ----------
                        elif result["status"] in (
                            "Needs Manual Verification",
                            "Unable to Verify",
                        ):
                            st.warning(
                                "⚠️ Manual review required. "
                                "The plate could not be verified confidently. "
                                "Check the image and vehicle details before boarding."
                            )
                        elif result["status"] == "Mismatch":
                            st.markdown("""
                            <div style="background: #FEF2F2; border: 1px solid #FECACA; border-left: 6px solid #DC2626; border-radius: 8px; padding: 18px; margin: 16px 0;">
                              <div style="display: flex; align-items: center; gap: 8px; color: #991B1B; font-size: 16px; font-weight: 700;">
                                <span>🚨</span> Plate Mismatch Detected!
                              </div>
                              <div style="color: #B91C1C; font-size: 13px; margin-top: 6px; font-weight: 500;">
                                Plate mismatch. Do not board until the vehicle is independently verified.
                              </div>
                            </div>
                            """, unsafe_allow_html=True)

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

                                st.markdown("""
                                <div style="background: #FFFFFF; border: 1px solid #FECACA; border-radius: 8px; padding: 14px 18px; margin-bottom: 10px;">
                                  <div style="font-weight: 700; color: #991B1B; font-size: 14px;">Instant Emergency Dispatch</div>
                                  <div style="font-size: 12px; color: #64748B; margin-top: 2px;">Review the pre-filled emergency alert and dispatch it to your trusted contact via WhatsApp.</div>
                                </div>
                                """, unsafe_allow_html=True)

                                st.link_button(
                                    "🆘 Open WhatsApp Emergency Alert",
                                    whatsapp_url,
                                    type="primary",
                                    use_container_width=True,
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
                            st.markdown("""
                            <div style="background: #FFFBEB; border: 1px solid #FDE68A; border-left: 6px solid #D97706; border-radius: 8px; padding: 16px; margin: 16px 0;">
                              <div style="display: flex; align-items: center; gap: 8px; color: #92400E; font-size: 16px; font-weight: 700;">
                                <span>⚠️</span> Needs Manual Verification
                              </div>
                              <div style="color: #B45309; font-size: 13px; margin-top: 6px;">
                                Similar but not identical (similarity ≥ 85%). Potential character confusion or dirt. Do not board until manually verified.
                              </div>
                            </div>
                            """, unsafe_allow_html=True)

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
        st.markdown("""
        <div style="margin-top: 10px; margin-bottom: 14px;">
          <h3 style="margin: 0; font-size: 18px; color: #0F172A;">📋 Verification Audit History</h3>
          <p style="margin: 2px 0 0 0; color: #64748B; font-size: 13px;">Historical verification logs recorded for this booking session.</p>
        </div>
        """, unsafe_allow_html=True)

        try:
            history = get_verification_history(
                booking["booking_id"]
            )

            stats = get_verification_statistics(
                booking["booking_id"]
            )

            st.markdown("#### 📊 Verification Summary")

            metric1, metric2 = st.columns(2)
            metric3, metric4 = st.columns(2)

            with metric1:
                st.metric("Total Attempts", stats["total_attempts"])

            with metric2:
                st.metric("✅ Matches", stats["matches"])

            with metric3:
                st.metric("🚨 Mismatches", stats["mismatches"])

            with metric4:
                st.metric("⚠️ Manual Reviews", stats["manual_reviews"])

            st.divider()

            if history:
                for record in history:
                    st_val = record['verification_status']
                    icon = "✅" if st_val == "Match" else (
                        "🚨" if st_val == "Mismatch" else "⚠️")
                    with st.expander(
                        f"{icon} Attempt #{record['verification_id']} — {st_val} — {record['created_at']}"
                    ):
                        col_h1, col_h2 = st.columns(2)
                        with col_h1:
                            st.write(
                                f"**Expected plate:** `{record['expected_plate']}`"
                            )
                            st.write(
                                f"**Detected plate:** `{record['detected_plate'] or 'Not detected'}`"
                            )
                        with col_h2:
                            st.write(
                                f"**Similarity:** {record['similarity']}%"
                            )
                            st.write(
                                f"**OCR confidence:** {record['ocr_confidence']:.1%}"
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
st.markdown("""
<div style="text-align: center; padding: 10px 0 20px 0; color: #94A3B8; font-size: 12px;">
  <strong>VeriRide</strong> • Intelligent Vehicle Authentication & Passenger Safety • Final Year Computer Engineering Project
</div>
""", unsafe_allow_html=True)
