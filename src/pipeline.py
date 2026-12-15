"""Run the whole pipeline: EXTRACT -> TRANSFORM -> LOAD -> EXPORT.

Usage:
  python -m src.pipeline                       # call the API (needs .env keys)
  python -m src.pipeline --from-file PATH      # re-run from a saved raw file, no API call
"""
import argparse
import json

from src.config import DATA_DIR, DB_PATH
from src.extract import extract, read_raw, save_raw
from src.load import export_for_powerbi, load
from src.transform import transform


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="NextHire - analyst job market pipeline")
    parser.add_argument("--from-file", help="Use a saved raw JSON file instead of calling the API")
    args = parser.parse_args(argv)

    print("=== 1. EXTRACT ===")
    if args.from_file:
        postings, extracted_at = read_raw(args.from_file)
        print(f"Read {len(postings)} postings from {args.from_file}")
    else:
        postings = extract()
        _, extracted_at = save_raw(postings)

    print("=== 2. TRANSFORM ===")
    jobs, job_skills, quality = transform(postings, extracted_at)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "quality_log.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    print("Data quality log:", json.dumps(quality, indent=2))
    if jobs.empty:
        print("No postings to load - stopping. Check your search terms or API keys.")
        return

    print("=== 3. LOAD ===")
    load(jobs, job_skills, quality, DB_PATH)

    print("=== 4. EXPORT ===")
    export_for_powerbi(DB_PATH)
    print("Done.")


if __name__ == "__main__":
    main()
