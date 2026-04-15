# load_warehouse.py
# reads the 311 CSV and loads it into a SQLite star schema

import csv
import sqlite3
import os
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CSV_PATH = os.path.join(DATA_DIR, "nyc_311_service_requests.csv")
DB_PATH = os.path.join(DATA_DIR, "warehouse.db")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS dim_date (
    date_key      INTEGER PRIMARY KEY,
    full_date     TEXT NOT NULL,
    year          INTEGER NOT NULL,
    quarter       INTEGER NOT NULL,
    month         INTEGER NOT NULL,
    month_name    TEXT NOT NULL,
    week_of_year  INTEGER NOT NULL,
    day_of_month  INTEGER NOT NULL,
    day_of_week   INTEGER NOT NULL,
    day_name      TEXT NOT NULL,
    is_weekend    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_agency (
    agency_key  INTEGER PRIMARY KEY AUTOINCREMENT,
    agency_code TEXT NOT NULL,
    agency_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_complaint (
    complaint_key  INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_type TEXT NOT NULL,
    descriptor     TEXT,
    descriptor_2   TEXT
);

CREATE TABLE IF NOT EXISTS dim_location (
    location_key    INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_zip    TEXT,
    city            TEXT,
    borough         TEXT,
    community_board TEXT,
    latitude        REAL,
    longitude       REAL
);

CREATE TABLE IF NOT EXISTS dim_channel (
    channel_key  INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_type TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_status (
    status_key INTEGER PRIMARY KEY AUTOINCREMENT,
    status     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_service_request (
    sr_key              INTEGER PRIMARY KEY AUTOINCREMENT,
    unique_key          TEXT NOT NULL,
    created_date_key    INTEGER NOT NULL REFERENCES dim_date(date_key),
    closed_date_key     INTEGER REFERENCES dim_date(date_key),
    due_date_key        INTEGER REFERENCES dim_date(date_key),
    agency_key          INTEGER NOT NULL REFERENCES dim_agency(agency_key),
    complaint_key       INTEGER NOT NULL REFERENCES dim_complaint(complaint_key),
    location_key        INTEGER NOT NULL REFERENCES dim_location(location_key),
    channel_key         INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    status_key          INTEGER NOT NULL REFERENCES dim_status(status_key),
    response_time_hours REAL,
    is_overdue          INTEGER
);
"""

MONTHS = ["", "January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def parse_date(s):
    """try to parse the datetime string, return None if it's empty or bad"""
    if not s:
        return None
    try:
        return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None


def make_date_key(dt):
    if dt is None:
        return None
    return int(dt.strftime("%Y%m%d"))


def add_date_if_new(conn, dt, seen_dates):
    """insert into dim_date if we haven't seen this date yet"""
    if dt is None:
        return None
    key = make_date_key(dt)
    if key in seen_dates:
        return key
    seen_dates.add(key)
    wd = dt.weekday()
    conn.execute(
        "INSERT OR IGNORE INTO dim_date VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (key, dt.strftime("%Y-%m-%d"), dt.year, (dt.month - 1) // 3 + 1,
         dt.month, MONTHS[dt.month], dt.isocalendar()[1], dt.day,
         wd, DAYS[wd], 1 if wd >= 5 else 0)
    )
    return key


def lookup_or_insert(conn, table, pk_col, fields, cache):
    """
    check if a row already exists in the dimension table.
    if yes return its key, otherwise insert and return the new key.
    uses a dict cache so we don't hit the db every time.
    """
    cache_key = (table, tuple(sorted(fields.items())))
    if cache_key in cache:
        return cache[cache_key]

    cols = list(fields.keys())
    vals = [fields[c] for c in cols]

    # build WHERE clause (need IS NULL for None values)
    conditions = []
    where_params = []
    for c, v in zip(cols, vals):
        if v is not None:
            conditions.append(f"{c} IS ?")
            where_params.append(v)
        else:
            conditions.append(f"{c} IS NULL")

    row = conn.execute(
        f"SELECT {pk_col} FROM {table} WHERE {' AND '.join(conditions)}",
        where_params
    ).fetchone()

    if row:
        cache[cache_key] = row[0]
        return row[0]

    placeholders = ",".join(["?"] * len(cols))
    cur = conn.execute(
        f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})", vals
    )
    cache[cache_key] = cur.lastrowid
    return cur.lastrowid


def main():
    # wipe old db if it exists
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_SQL)

    print(f"Loading data from {CSV_PATH}...")

    seen_dates = set()
    # caches for each dimension so we don't keep querying
    agency_c = {}
    complaint_c = {}
    loc_c = {}
    chan_c = {}
    stat_c = {}

    rows_buf = []
    total = 0

    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            created = parse_date(row.get("created_date", ""))
            closed = parse_date(row.get("closed_date", ""))
            due = parse_date(row.get("due_date", ""))

            cr_key = add_date_if_new(conn, created, seen_dates)
            cl_key = add_date_if_new(conn, closed, seen_dates)
            du_key = add_date_if_new(conn, due, seen_dates)

            if cr_key is None:
                continue  # skip rows with no created date

            ak = lookup_or_insert(conn, "dim_agency", "agency_key", {
                "agency_code": row.get("agency", "") or "UNKNOWN",
                "agency_name": row.get("agency_name", "") or "Unknown",
            }, agency_c)

            ck = lookup_or_insert(conn, "dim_complaint", "complaint_key", {
                "complaint_type": row.get("complaint_type", "") or "Unknown",
                "descriptor": row.get("descriptor", "") or None,
                "descriptor_2": row.get("descriptor_2", "") or None,
            }, complaint_c)

            lk = lookup_or_insert(conn, "dim_location", "location_key", {
                "incident_zip": row.get("incident_zip", "") or None,
                "city": row.get("city", "") or None,
                "borough": row.get("borough", "") or None,
                "community_board": row.get("community_board", "") or None,
            }, loc_c)

            chk = lookup_or_insert(conn, "dim_channel", "channel_key", {
                "channel_type": row.get("open_data_channel_type", "") or "UNKNOWN",
            }, chan_c)

            sk = lookup_or_insert(conn, "dim_status", "status_key", {
                "status": row.get("status", "") or "Unknown",
            }, stat_c)

            # calc measures
            resp_hrs = None
            if created and closed:
                resp_hrs = round((closed - created).total_seconds() / 3600, 2)

            overdue = None
            if closed and due:
                overdue = 1 if closed > due else 0

            rows_buf.append((
                row.get("unique_key", ""),
                cr_key, cl_key, du_key,
                ak, ck, lk, chk, sk,
                resp_hrs, overdue,
            ))

            # flush every 5000 rows
            if len(rows_buf) >= 5000:
                conn.executemany(
                    "INSERT INTO fact_service_request "
                    "(unique_key, created_date_key, closed_date_key, due_date_key, "
                    "agency_key, complaint_key, location_key, channel_key, status_key, "
                    "response_time_hours, is_overdue) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    rows_buf,
                )
                conn.commit()
                total += len(rows_buf)
                print(f"  {total} rows loaded...")
                rows_buf = []

    # flush remaining
    if rows_buf:
        conn.executemany(
            "INSERT INTO fact_service_request "
            "(unique_key, created_date_key, closed_date_key, due_date_key, "
            "agency_key, complaint_key, location_key, channel_key, status_key, "
            "response_time_hours, is_overdue) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            rows_buf,
        )
        conn.commit()
        total += len(rows_buf)

    print(f"\nLoaded {total} fact rows total")
    for t in ["dim_date", "dim_agency", "dim_complaint", "dim_location",
              "dim_channel", "dim_status", "fact_service_request"]:
        cnt = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t}: {cnt}")

    sz = os.path.getsize(DB_PATH) / (1024 * 1024)
    print(f"DB size: {sz:.1f} MB")
    conn.close()


if __name__ == "__main__":
    main()
