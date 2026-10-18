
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
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VeriRide — Start Sharing</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 620px;
           margin: 35px auto; padding: 18px; line-height: 1.5; }
    button { padding: 12px 18px; margin: 8px 4px 8px 0;
             cursor: pointer; }
    #status { padding: 12px; background: #eee; border-radius: 8px; }
  </style>
</head>
<body>
  <h2>📍 VeriRide Live Location</h2>
  <p>Your location will be shared with the person who has your
     private tracking link. Start only if you consent.</p>
  <p id="status">Location sharing is stopped.</p>
  <button onclick="startTracking()">Start sharing</button>
  <button onclick="stopTracking()">Stop sharing</button>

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
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VeriRide — Live Location</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 20px; }
    #status { padding: 12px; background: #eee; border-radius: 8px; }
    iframe { width: 100%; height: 65vh; border: 0; margin-top: 12px; }
  </style>
</head>
<body>
  <h2>📍 VeriRide Live Location</h2>
  <p id="status">Waiting for the customer to share their location...</p>
  <div id="map"></div>
<script>
const token = {{ token | tojson }};
let lastCoordinates = "";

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
    document.getElementById("status").textContent =
      "Sharing active. Last update: " + data.updated_at +
      (data.accuracy ? " (accuracy approx. " +
      Math.round(data.accuracy) + " metres)" : "");

    if (coordinates !== lastCoordinates) {
      lastCoordinates = coordinates;
      document.getElementById("map").innerHTML =
        '<iframe loading="lazy" referrerpolicy="no-referrer-when-downgrade" ' +
        'src="https://maps.google.com/maps?q=' +
        encodeURIComponent(coordinates) + '&z=16&output=embed"></iframe>' +
        '<p><a target="_blank" rel="noopener" href="https://maps.google.com/?q=' +
        encodeURIComponent(coordinates) + '">Open in Google Maps</a></p>';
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
