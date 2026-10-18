
from database.db import get_connection

with get_connection() as connection:
    rows = connection.execute(
        "SELECT * FROM verifications ORDER BY verification_id DESC"
    ).fetchall()

    if rows:
        for row in rows:
            print(dict(row))
    else:
        print("No verification records found yet.")
