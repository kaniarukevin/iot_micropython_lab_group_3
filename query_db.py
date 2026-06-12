"""
ICS 4111 – Embedded Systems & IoT
SQLite Query Utility
Run this on your PC to inspect the stored sensor readings.
"""

import sqlite3
import sys

DB_PATH = "sensor_data.db"    # must be the same path used by pc_subscriber.py


def show_summary(conn: sqlite3.Connection) -> None:
    print("=" * 65)
    print("  ICS 4111 – Sensor Readings Database Summary")
    print("=" * 65)

    # Row count
    total = conn.execute("SELECT COUNT(*) FROM sensor_readings").fetchone()[0]
    print(f"  Total rows:       {total}")

    if total == 0:
        print("  No data yet – make sure pc_subscriber.py is running.")
        return

    # Time range
    first, last = conn.execute(
        "SELECT MIN(received_at), MAX(received_at) FROM sensor_readings"
    ).fetchone()
    print(f"  First reading:    {first}")
    print(f"  Latest reading:   {last}")

    # Averages
    avg_t, avg_h = conn.execute(
        "SELECT ROUND(AVG(temperature),2), ROUND(AVG(humidity),2) FROM sensor_readings"
    ).fetchone()
    print(f"  Avg temperature:  {avg_t} °C")
    print(f"  Avg humidity:     {avg_h} %")

    # Min/max
    min_t, max_t = conn.execute(
        "SELECT ROUND(MIN(temperature),2), ROUND(MAX(temperature),2) FROM sensor_readings"
    ).fetchone()
    min_h, max_h = conn.execute(
        "SELECT ROUND(MIN(humidity),2), ROUND(MAX(humidity),2) FROM sensor_readings"
    ).fetchone()
    print(f"  Temp range:       {min_t} – {max_t} °C")
    print(f"  Humidity range:   {min_h} – {max_h} %")
    print("=" * 65)


def show_recent(conn: sqlite3.Connection, n: int = 15) -> None:
    print(f"\n  Latest {n} readings")
    print("─" * 65)
    print(f"  {'ID':<5} {'Received (UTC)':<22} {'Temp (°C)':<12} {'Humidity (%)'}")
    print("─" * 65)

    rows = conn.execute(
        """
        SELECT id, received_at, temperature, humidity
        FROM   sensor_readings
        ORDER  BY id DESC
        LIMIT  ?
        """,
        (n,),
    ).fetchall()

    for row_id, received_at, temp, hum in rows:
        print(f"  {row_id:<5} {received_at:<22} {temp:<12} {hum}")

    print("─" * 65)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 15

    try:
        conn = sqlite3.connect(DB_PATH)
    except sqlite3.Error as e:
        print("Could not open database:", e)
        sys.exit(1)

    show_summary(conn)
    show_recent(conn, n)

    print("\n  Tip: pass a number to see more rows, e.g.  python query_db.py 50")
    conn.close()


if __name__ == "__main__":
    main()