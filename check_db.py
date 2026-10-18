import sqlite3

db = sqlite3.connect("database/veriride.db")

print("Database tables:")
print(
    db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
)

try:
    print("\nTracking sessions:")
    print(
        db.execute(
            "SELECT booking_id, active, created_at "
            "FROM live_tracking_sessions"
        ).fetchall()
    )
except sqlite3.Error as error:
    print("Tracking session error:", error)

db.close()