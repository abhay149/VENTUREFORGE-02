
import csv
import json
import time
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parents[1]

API_URL = "https://yc-oss.github.io/api/companies/all.json"

OUTPUT_DIR = PROJECT_ROOT / "data" / "research"
RAW_PATH = OUTPUT_DIR / "yc_companies_raw.json"
CSV_PATH = OUTPUT_DIR / "yc_company_records.csv"
METADATA_PATH = OUTPUT_DIR / "yc_collection_metadata.json"

FIELDS = [
    "company_name",
    "description",
    "website",
    "batch",
    "industry",
    "status",
    "source_url",
    "collected_at",
]


def get_value(record, *keys):
    """Return the first available non-empty field."""
    for key in keys:
        value = record.get(key)

        if value is not None and value != "":
            if isinstance(value, list):
                return ", ".join(str(item) for item in value)
            if isinstance(value, dict):
                return json.dumps(value, ensure_ascii=False)
            return str(value)

    return ""


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "VentureForge-Research/1.0"},
    )

    print("Downloading public company directory...")
    print("Source:", API_URL)

    with urllib.request.urlopen(request, timeout=45) as response:
        records = json.load(response)

    if isinstance(records, dict):
        records = records.get("companies", records.get("results", []))

    if not isinstance(records, list) or not records:
        raise ValueError(
            "Unexpected or empty API response. "
            "No output CSV was written."
        )

    collected_at = datetime.now(timezone.utc).isoformat()

    # Preserve the original response for later auditing.
    RAW_PATH.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    rows = []

    for record in records:
        if not isinstance(record, dict):
            continue

        rows.append({
            "company_name": get_value(
                record, "name", "company_name", "title"
            ),
            "description": get_value(
                record, "one_liner", "description", "long_description"
            ),
            "website": get_value(
                record, "website", "url", "company_url"
            ),
            "batch": get_value(record, "batch", "yc_batch"),
            "industry": get_value(
                record, "industry", "industries", "tags"
            ),
            "status": get_value(
                record, "status", "company_status"
            ),
            "source_url": API_URL,
            "collected_at": collected_at,
        })

    rows = [
        row for row in rows
        if row["company_name"]
    ]

    if not rows:
        raise ValueError(
            "No company names were recognized. "
            "Inspect the raw JSON before proceeding."
        )

    with CSV_PATH.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "source_url": API_URL,
        "collected_at": collected_at,
        "records_saved": len(rows),
        "raw_file": str(RAW_PATH),
        "csv_file": str(CSV_PATH),
        "limitations": [
            "Directory fields may be missing or inconsistent.",
            "Company status is not a label for idea quality.",
            "Public directory coverage is not representative of all startups.",
            "Verify status and descriptions against company-level sources.",
        ],
    }

    METADATA_PATH.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    print("\nCollection complete.")
    print("Records saved:", len(rows))
    print("Raw JSON:", RAW_PATH)
    print("CSV:", CSV_PATH)
    print("Metadata:", METADATA_PATH)

    print("\nExample records:")
    for row in rows[:5]:
        print(
            f"- {row['company_name']} | "
            f"batch={row['batch']} | "
            f"status={row['status'] or 'not supplied'}"
        )

    print(
        "\nIMPORTANT: These are company records, "
        "not validated startup-idea training labels."
    )


if __name__ == "__main__":
    main()
