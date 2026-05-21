import json
import gzip
import argparse
import hashlib
from pathlib import Path

import pandas as pd
from deltalake import DeltaTable, write_deltalake

try:
    from pipeline.models import GitHubEvent
except ImportError:
    from models import GitHubEvent


BASE_DIR = Path("data")
SOURCE_DIR = BASE_DIR / "source"
LAKEHOUSE_DIR = BASE_DIR / "lakehouse"

BRONZE_PATH = str(LAKEHOUSE_DIR / "bronze")
SILVER_PATH = str(LAKEHOUSE_DIR / "silver")


def hash_login(login: str) -> str:
    """Simulate bad batch corruption."""
    return hashlib.sha256(login.encode()).hexdigest()


def load_source_file(day: int) -> pd.DataFrame:
    file_path = SOURCE_DIR / f"day_{day}.json.gz"

    if not file_path.exists():
        raise FileNotFoundError(f"Missing file: {file_path}")

    valid_records = []
    invalid_count = 0

    with gzip.open(file_path, "rt", encoding="utf-8") as f:
        for line in f:
            try:
                raw = json.loads(line)
                event = GitHubEvent(**raw)

                record = {
                    "id": event.id,
                    "type": event.type,
                    "created_at": event.created_at,
                    "actor_id": event.actor.id,
                    "actor_login": event.actor.login,
                    "repo_id": event.repo.id,
                    "repo_name": event.repo.name,
                }

                # schema evolution starts ONLY from day 3
                if day >= 3:
                    record["device_fingerprint"] = event.device_fingerprint

                # bad batch simulation only day 5
                if day == 5:
                    record["actor_login"] = hash_login(record["actor_login"])

                valid_records.append(record)

            except Exception:
                invalid_count += 1

    print(f"Valid records: {len(valid_records)}")
    print(f"Invalid records skipped: {invalid_count}")

    df = pd.DataFrame(valid_records)

    df["id"] = df["id"].astype(str)
    df["type"] = df["type"].astype(str)
    df["created_at"] = df["created_at"].astype(str)
    df["actor_id"] = df["actor_id"].astype("int64")
    df["actor_login"] = df["actor_login"].astype(str)
    df["repo_id"] = df["repo_id"].astype("int64")
    df["repo_name"] = df["repo_name"].astype(str)

    if "device_fingerprint" in df.columns:
        df["device_fingerprint"] = df["device_fingerprint"].astype("string")

    return df


def ingest_bronze(df: pd.DataFrame, day: int):
    df = df.reset_index(drop=True)

    if day >= 3:
        write_deltalake(
            BRONZE_PATH,
            df,
            mode="append",
            schema_mode="merge"
        )
    else:
        write_deltalake(
            BRONZE_PATH,
            df,
            mode="append"
        )

    print("Bronze ingestion complete")


def build_silver(day: int):
    bronze = DeltaTable(BRONZE_PATH)
    df = bronze.to_pandas()

    df["created_at"] = pd.to_datetime(df["created_at"])
    df = df.drop_duplicates(subset=["id"], keep="last")
    df = df.reset_index(drop=True)

    if day >= 3:
        if "device_fingerprint" in df.columns:
            df["device_fingerprint"] = df["device_fingerprint"].astype("string")

        write_deltalake(
            SILVER_PATH,
            df,
            mode="overwrite",
            schema_mode="merge"
        )
    else:
        if "device_fingerprint" in df.columns:
            df = df.drop(columns=["device_fingerprint"])

        write_deltalake(
            SILVER_PATH,
            df,
            mode="overwrite"
        )

    print("Silver build complete")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", type=int, required=True)
    args = parser.parse_args()

    df = load_source_file(args.day)

    if df.empty:
        print("No valid data found")
        return

    ingest_bronze(df, args.day)
    build_silver(args.day)


if __name__ == "__main__":
    main()