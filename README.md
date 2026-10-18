# VeriRide 🚗
### ANPR-Based Vehicle Verification and Live Location Sharing for Ride Safety

**Verify before you ride.**

VeriRide is a Python-based ride-safety project designed to help users verify a vehicle's number plate before boarding and share a live location link with an emergency contact.

The system combines Automatic Number Plate Recognition (ANPR), vehicle number verification, ride-booking information, and browser-based location sharing to support safer ride-hailing experiences.

## ✨ Features

- **Vehicle Number Plate Recognition:** Uses OpenCV and EasyOCR to process vehicle images and extract number-plate text.
- **Vehicle Verification:** Compares the detected number plate with the expected vehicle number to identify matches, mismatches, or uncertain results.
- **Ride Booking:** Stores and retrieves booking information using SQLite.
- **Customer and Driver Interfaces:** Provides a Streamlit interface for interacting with the system.
- **Emergency Contact Support:** Allows users to enter an emergency contact number and open a prefilled WhatsApp message.
- **Live Location Sharing:** Uses browser geolocation to share location updates through a tracking link.
- **Tracking Controls:** Supports starting and stopping location sharing.
- **Verification History:** Stores verification records for review.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | User interface |
| Flask | Live-tracking server and API |
| OpenCV | Image processing |
| EasyOCR | Number-plate text recognition |
| SQLite | Local data storage |
| RapidFuzz | Similarity comparison for number plates |
| HTML, JavaScript | Browser-based geolocation |
| Google Maps | Location display |

## 🏗️ Project Structure

```text
VeriRide-New/
├── app.py
├── tracker.py
├── database/
│   └── db.py
├── utils/
│   ├── booking_utils.py
│   ├── customer_service.py
│   ├── plate_ocr.py
│   ├── plate_verification.py
│   └── ride_service.py
├── check_database.py
├── check_db.py
├── test_booking.py
├── .gitignore
└── README.md
```

## ⚙️ Getting Started

### Prerequisites

- Python installed on your system
- Git
- A modern web browser
- Internet access for externally hosted location-sharing links

### 1. Clone the repository

```bash
git clone https://github.com/AkankshaD2/VeriRide-New.git
cd VeriRide-New
```

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt and run:

```bat
.venv\Scripts\activate.bat
```

### 3. Install dependencies

Install the packages required by the project. If a `requirements.txt` file is available, run:

```bash
pip install -r requirements.txt
```

If it is not available, install the dependencies listed in the project's imports and configuration before running the application.

### 4. Start the Streamlit application

```bash
streamlit run app.py
```

### 5. Start the live-tracking server

Open a second terminal in the project directory, activate the virtual environment, and run:

```bash
python -c "import tracker; tracker.init_tracking_tables(); tracker.app.run(host='127.0.0.1', port=5000, debug=False)"
```

The Streamlit application and tracking server run separately.

> **Note:** A locally hosted tracking server is not automatically accessible to another person's device. External access requires a properly configured public URL or secure tunnel.

## 🔄 How It Works

1. **Book or retrieve a ride:** Enter or retrieve the relevant ride information.
2. **Verify the vehicle:** Process the vehicle number plate and compare the recognized text with the expected number.
3. **Review the result:** Check whether the result is a match, mismatch, or uncertain.
4. **Share location when needed:** Use the tracking workflow to share a location link with an emergency contact through WhatsApp.
5. **Monitor or stop sharing:** Open the tracking link to view location updates and stop sharing when finished.

## 🔐 Privacy and Safety

- The local SQLite database is excluded from version control.
- Do not commit real booking records, phone numbers, API keys, passwords, or tracking tokens.
- Use test data while developing and demonstrating the project.
- Share location only with informed consent.
- Keep public tracking links private and revoke or stop sessions when they are no longer needed.
- Number-plate OCR and similarity scores can be incorrect. Always verify the vehicle independently before boarding.

**VeriRide is a prototype intended to support ride-safety checks. It does not guarantee driver identity, vehicle authenticity, or personal safety.**

## 🚧 Limitations

- OCR accuracy depends on image quality, lighting, plate visibility, and character similarity.
- A recognized number plate alone does not authenticate the driver or confirm that the vehicle belongs to a ride-hailing booking.
- Live location sharing depends on browser permissions, network availability, and access to the tracking server.
- Public tunnel URLs may be temporary and should not be treated as permanent production infrastructure.

## 🎯 Project Objective

The objective of VeriRide is to explore how number-plate recognition, booking verification, and live location sharing can be combined into a simple application that supports safer ride-hailing workflows.

## 👩‍💻 Author

**Akanksha Deshmukh**

Computer Engineering Student

GitHub: [@AkankshaD2](https://github.com/AkankshaD2)

## 📄 License

No license has been specified yet. Until a license is added to the repository, reuse and redistribution are not automatically permitted.
