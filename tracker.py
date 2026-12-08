
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request, abort, render_template_string

app = Flask(__name__)

# IMPORTANT: this must be the SAME SQLite file used by database/db.py.
DB_PATH = Path(__file__).resolve().parent / "database" / "veriride.db"


def connect_db():
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_tracking_tables():
    DB_PATH.parent.mkdir(exist_ok=True)

    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS live_tracking_sessions (
                token TEXT PRIMARY KEY,
                booking_id TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS live_locations (
                token TEXT PRIMARY KEY,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                accuracy REAL,
                updated_at TEXT NOT NULL
            )
        """)


def valid_token(token):
    with connect_db() as conn:
        return conn.execute(
            "SELECT token, active FROM live_tracking_sessions WHERE token = ?",
            (token,),
        ).fetchone()


@app.get("/start/<token>")
def start_sharing(token):
    session = valid_token(token)
    if not session:
        abort(404)

    return render_template_string("""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VeriRide — Start Live Location Sharing</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background-color: #f8fafc;
      color: #334155;
      margin: 0;
      padding: 24px 16px;
      line-height: 1.6;
    }
    .container {
      max-width: 580px;
      margin: 30px auto;
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 14px;
      padding: 32px 28px;
      box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
    }
    .brand-badge {
      display: inline-block;
      font-size: 13px;
      font-weight: 600;
      color: #0d9488;
      background-color: #ccfbf1;
      padding: 4px 10px;
      border-radius: 20px;
      margin-bottom: 12px;
      letter-spacing: 0.3px;
    }
    h2 {
      color: #0f172a;
      font-size: 24px;
      font-weight: 700;
      margin: 0 0 10px 0;
    }
    p.lead {
      color: #475569;
      font-size: 15px;
      margin-bottom: 20px;
    }
    #status {
      padding: 14px 16px;
      background-color: #f1f5f9;
      border-left: 4px solid #0d9488;
      border-radius: 8px;
      font-weight: 500;
      font-size: 14px;
      color: #0f172a;
      margin: 18px 0;
    }
    .button-group {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 24px;
    }
    button {
      font-family: inherit;
      font-size: 14px;
      font-weight: 600;
      padding: 12px 22px;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.2s ease;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .btn-start {
      background-color: #0d9488;
      color: #ffffff;
      border: 1px solid #0d9488;
    }
    .btn-start:hover {
      background-color: #0f766e;
      border-color: #0f766e;
    }
    .btn-stop {
      background-color: #ffffff;
      color: #64748b;
      border: 1px solid #cbd5e1;
    }
    .btn-stop:hover {
      background-color: #f8fafc;
      color: #334155;
      border-color: #94a3b8;
    }
    .footer-note {
      font-size: 12px;
      color: #94a3b8;
      margin-top: 24px;
      border-top: 1px solid #f1f5f9;
      padding-top: 14px;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="brand-badge">VeriRide Safety Tracking</div>
    <h2>📍 Share Live Location</h2>
    <p class="lead">Your live GPS coordinates will be shared with the trusted contact who holds your private tracking link. Start only if you consent.</p>
    <p id="status">Location sharing is stopped.</p>
    <div class="button-group">
      <button class="btn-start" onclick="startTracking()">▶️ Start sharing</button>
      <button class="btn-stop" onclick="stopTracking()">⏹️ Stop sharing</button>
    </div>
    <div class="footer-note">
      Keep this browser tab open and active while you want your location to be broadcast.
    </div>
  </div>

<script>
const token = {{ token | tojson }};
let watchId = null;
let lastSent = 0;

function setStatus(text) {
  document.getElementById("status").textContent = text;
}

function startTracking() {
  if (!navigator.geolocation) {
    setStatus("This browser does not support geolocation.");
    return;
  }
  if (watchId !== null) return;

  watchId = navigator.geolocation.watchPosition(async position => {
    const now = Date.now();
    if (now - lastSent < 5000) return;
    lastSent = now;

    try {
      const response = await fetch("/api/location/" + token, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy
        })
      });

      if (!response.ok) throw new Error("Server rejected location");
      setStatus("Live sharing is active. Last update: " +
                new Date().toLocaleTimeString());
    } catch (error) {
      setStatus("Could not send location. Check your connection.");
    }
  }, error => {
    setStatus("Location error: " + error.message +
              ". Check browser permission and HTTPS.");
  }, {enableHighAccuracy: true, maximumAge: 3000, timeout: 15000});

  setStatus("Requesting location permission...");
}

async function stopTracking() {
  if (watchId !== null) {
    navigator.geolocation.clearWatch(watchId);
    watchId = null;
  }

  try {
    await fetch("/api/stop/" + token, {method: "POST"});
    setStatus("Location sharing stopped.");
  } catch (error) {
    setStatus("Stopped on this page; server confirmation failed.");
  }
}

window.addEventListener("pagehide", () => {
  if (watchId !== null) navigator.geolocation.clearWatch(watchId);
});
</script>
</body>
</html>
""", token=token)


@app.get("/live/<token>")
def view_live_location(token):
    if not valid_token(token):
        abort(404)

    return render_template_string("""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VeriRide — Live Location View</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background-color: #f8fafc;
      color: #334155;
      margin: 0;
      padding: 24px 16px;
      line-height: 1.6;
    }
    .container {
      max-width: 860px;
      margin: 20px auto;
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 14px;
      padding: 28px;
      box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
    }
    .brand-badge {
      display: inline-block;
      font-size: 13px;
      font-weight: 600;
      color: #0d9488;
      background-color: #ccfbf1;
      padding: 4px 10px;
      border-radius: 20px;
      margin-bottom: 12px;
      letter-spacing: 0.3px;
    }
    h2 {
      color: #0f172a;
      font-size: 24px;
      font-weight: 700;
      margin: 0 0 10px 0;
    }
    #status {
      padding: 14px 16px;
      background-color: #f1f5f9;
      border-left: 4px solid #0d9488;
      border-radius: 8px;
      font-weight: 500;
      font-size: 14px;
      color: #0f172a;
      margin: 16px 0;
    }
    #map {
      margin-top: 16px;
    }
    iframe {
      width: 100%;
      height: 65vh;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      margin-top: 8px;
    }
    .map-link {
      display: inline-block;
      margin-top: 12px;
      color: #0d9488;
      font-weight: 600;
      text-decoration: none;
      font-size: 14px;
    }
    .map-link:hover {
      color: #0f766e;
      text-decoration: underline;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="brand-badge">Emergency Contact Viewer</div>
    <h2>📍 Passenger Live Location</h2>
    <p id="status">Waiting for the customer to share their location...</p>
    <div id="map"></div>
  </div>
<script>
const token = {{ token | tojson }};
let lastCoordinates = "";
const STALE_AFTER_SECONDS = 15;

async function refreshLocation() {
  try {
    const response = await fetch("/api/location/" + token);
    if (!response.ok) throw new Error("Location unavailable");

    const data = await response.json();

    if (!data.active) {
      document.getElementById("status").textContent =
        "Sharing is stopped or not yet started.";
      return;
    }

    if (data.latitude == null || data.longitude == null) {
      document.getElementById("status").textContent =
        "Waiting for the first location update...";
      return;
    }

    const coordinates = data.latitude + "," + data.longitude;

    // Check how old the last saved location update is.
    const updatedAt = new Date(data.updated_at).getTime();
    const ageSeconds = (Date.now() - updatedAt) / 1000;
    const status = document.getElementById("status");

    if (Number.isNaN(updatedAt) || ageSeconds < 0) {
      status.textContent =
        "Location timestamp unavailable. Please check the connection.";
    } else if (ageSeconds > STALE_AFTER_SECONDS) {
      status.textContent =
        "⚠️ Location may be stale. Last update was " +
        Math.round(ageSeconds) + " seconds ago. The displayed location may be outdated.";
    } else {
      status.textContent =
        "🟢 Live location updating. Last update: " + data.updated_at +
        (data.accuracy != null
          ? " (accuracy approx. " + Math.round(data.accuracy) + " metres)"
          : "");
    }
    if (coordinates !== lastCoordinates) {
      lastCoordinates = coordinates;
      document.getElementById("map").innerHTML =
        '<iframe loading="lazy" referrerpolicy="no-referrer-when-downgrade" ' +
        'src="https://maps.google.com/maps?q=' +
        encodeURIComponent(coordinates) + '&z=16&output=embed"></iframe>' +
        '<p><a class="map-link" target="_blank" rel="noopener" href="https://maps.google.com/?q=' +
        encodeURIComponent(coordinates) + '">🗺️ Open in Google Maps</a></p>';
    }
  } catch (error) {
    document.getElementById("status").textContent =
      "Could not load location. Sharing may be stopped or connection lost.";
  }
}

refreshLocation();
setInterval(refreshLocation, 5000);
</script>
</body>
</html>
""", token=token)


@app.post("/api/location/<token>")
def update_location(token):
    session = valid_token(token)
    if not session:
        abort(404)

    data = request.get_json(silent=True) or {}

    try:
        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
        accuracy = float(data.get("accuracy", 0))
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Invalid coordinates"), 400

    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return jsonify(error="Coordinates out of range"), 400

    if not session["active"]:
        with connect_db() as conn:
            conn.execute(
                "UPDATE live_tracking_sessions SET active = 1 WHERE token = ?",
                (token,),
            )

    updated_at = datetime.now(timezone.utc).isoformat()

    with connect_db() as conn:
        conn.execute("""
            INSERT INTO live_locations
                (token, latitude, longitude, accuracy, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(token) DO UPDATE SET
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                accuracy = excluded.accuracy,
                updated_at = excluded.updated_at
        """, (token, latitude, longitude, accuracy, updated_at))

    return jsonify(ok=True)


@app.get("/api/location/<token>")
def read_location(token):
    session = valid_token(token)
    if not session:
        abort(404)

    with connect_db() as conn:
        location = conn.execute(
            "SELECT * FROM live_locations WHERE token = ?",
            (token,),
        ).fetchone()

    if not location:
        return jsonify(
            active=bool(session["active"]),
            latitude=None,
            longitude=None,
            updated_at=None,
        )

    return jsonify(
        active=bool(session["active"]),
        latitude=location["latitude"],
        longitude=location["longitude"],
        accuracy=location["accuracy"],
        updated_at=location["updated_at"],
    )


@app.post("/api/stop/<token>")
def stop_location(token):
    if not valid_token(token):
        abort(404)

    with connect_db() as conn:
        conn.execute(
            "UPDATE live_tracking_sessions SET active = 0 WHERE token = ?",
            (token,),
        )

    return jsonify(ok=True)


if __name__ == "__main__":
    init_tracking_tables()
    app.run(host="0.0.0.0", port=5000, debug=False)
