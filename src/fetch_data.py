# fetch_data.py - pulls 311 service request data from NYC Open Data
# Uses the SODA API: https://data.cityofnewyork.us/resource/erm2-nwe9.json

import requests
import csv
import os
import time

API_URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
OUT_FILE = os.path.join(OUT_DIR, "nyc_311_service_requests.csv")

# these are the columns we actually need (skipped the computed/duplicate geo ones)
COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "agency",
    "agency_name",
    "complaint_type",
    "descriptor",
    "descriptor_2",
    "location_type",
    "incident_zip",
    "incident_address",
    "street_name",
    "cross_street_1",
    "cross_street_2",
    "address_type",
    "city",
    "facility_type",
    "status",
    "due_date",
    "resolution_description",
    "resolution_action_updated_date",
    "community_board",
    "borough",
    "open_data_channel_type",
    "park_facility_name",
    "park_borough",
    "latitude",
    "longitude",
]

BATCH_SIZE = 50000
TARGET_ROWS = 150000


def fetch_batch(offset, limit):
    params = {
        "$select": ",".join(COLUMNS),
        "$limit": limit,
        "$offset": offset,
        "$order": "created_date DESC",
        "$where": "created_date >= '2024-01-01T00:00:00'",
    }
    resp = requests.get(API_URL, params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    print(f"Pulling {TARGET_ROWS} rows from NYC 311 API...")
    print(f"Saving to: {OUT_FILE}\n")

    all_rows = []
    offset = 0

    while len(all_rows) < TARGET_ROWS:
        batch_limit = min(BATCH_SIZE, TARGET_ROWS - len(all_rows))
        print(f"  offset={offset}, limit={batch_limit}...", end=" ")

        batch = fetch_batch(offset, batch_limit)
        if not batch:
            print("nothing returned, stopping")
            break

        all_rows.extend(batch)
        print(f"got {len(batch)} (total so far: {len(all_rows)})")

        offset += batch_limit
        time.sleep(1)  # don't spam the API

    # dump to csv
    print(f"\nWriting {len(all_rows)} rows to CSV...")
    with open(OUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for rec in all_rows:
            writer.writerow({col: rec.get(col, "") for col in COLUMNS})

    sz = os.path.getsize(OUT_FILE) / (1024 * 1024)
    print(f"Done - {len(all_rows)} records, {sz:.1f} MB")


if __name__ == "__main__":
    main()
