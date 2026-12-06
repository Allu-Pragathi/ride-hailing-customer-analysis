"""Export the published SubRide source table and a traceable cleaned dataset."""

from __future__ import annotations

import csv
import io
import zipfile
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
ZIP_FILE = PROJECT_DIR / "data" / "raw" / "SubRide_v2.zip"
RAW_CSV = PROJECT_DIR / "data" / "raw" / "subride_reviews_raw.csv"
CLEAN_CSV = PROJECT_DIR / "data" / "processed" / "ride_hailing_reviews.csv"
SOURCE_FIELDS = ["score", "app", "review", "translated_review", "label"]
CLEAN_FIELDS = [
    "source_record_number",
    "app",
    "rating",
    "review_original",
    "review_english",
    "subjectivity",
]


def main() -> None:
    if not ZIP_FILE.exists():
        raise SystemExit("Dataset archive missing. Run `python download_data.py` first.")

    with zipfile.ZipFile(ZIP_FILE) as archive:
        matches = [
            name for name in archive.namelist()
            if name.endswith("Reviews.csv") and "Per Annotator" not in name
        ]
        if not matches:
            raise SystemExit("Could not find the consolidated review CSV in the archive.")
        source_name = matches[0]
        with archive.open(source_name) as source:
            reader = csv.DictReader(io.TextIOWrapper(source, encoding="utf-8-sig"))
            if reader.fieldnames != SOURCE_FIELDS:
                raise SystemExit(f"Unexpected source columns: {reader.fieldnames}")
            source_rows = list(reader)

    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    with RAW_CSV.open("w", encoding="utf-8-sig", newline="") as raw_output:
        writer = csv.DictWriter(raw_output, fieldnames=SOURCE_FIELDS)
        writer.writeheader()
        writer.writerows(source_rows)

    cleaned_rows: list[dict[str, object]] = []
    skipped: list[tuple[int, str]] = []
    for source_record_number, row in enumerate(source_rows, start=1):
        try:
            rating = int(float(row.get("score", "")))
            label = int(float(row.get("label", "")))
        except (TypeError, ValueError):
            skipped.append((source_record_number, "rating or label is not numeric"))
            continue

        app = (row.get("app") or "").strip()
        original = (row.get("review") or "").strip()
        translated = (row.get("translated_review") or "").strip()
        if rating not in range(1, 6):
            skipped.append((source_record_number, "rating is outside 1–5"))
            continue
        if label not in (0, 1):
            skipped.append((source_record_number, "subjectivity label is not 0 or 1"))
            continue
        if not app or not original or not translated:
            skipped.append((source_record_number, "required text field is blank"))
            continue

        cleaned_rows.append(
            {
                "source_record_number": source_record_number,
                "app": app,
                "rating": rating,
                "review_original": original,
                "review_english": translated,
                "subjectivity": "Subjective" if label == 1 else "Objective",
            }
        )

    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    with CLEAN_CSV.open("w", encoding="utf-8-sig", newline="") as clean_output:
        writer = csv.DictWriter(clean_output, fieldnames=CLEAN_FIELDS)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    print(f"Source file: {source_name}")
    print(f"Raw source records: {len(source_rows):,}")
    print(f"Cleaned records: {len(cleaned_rows):,}")
    print(f"Skipped records: {len(skipped):,}")
    if skipped:
        print(f"Skipped record details: {skipped[:10]}")
    print(f"By app: {dict(Counter(row['app'] for row in cleaned_rows))}")
    print(f"By rating: {dict(Counter(row['rating'] for row in cleaned_rows))}")
    print(f"By subjectivity: {dict(Counter(row['subjectivity'] for row in cleaned_rows))}")
    print(f"Raw CSV: {RAW_CSV}")
    print(f"Cleaned CSV: {CLEAN_CSV}")


if __name__ == "__main__":
    main()
