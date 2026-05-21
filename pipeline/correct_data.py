import pandas as pd
from deltalake import DeltaTable, write_deltalake

BRONZE_PATH = "data/lakehouse/bronze"
SILVER_PATH = "data/lakehouse/silver"
CORRECTED_PATH = "data/lakehouse/silver_corrected"

# Day 4 clean snapshot
CLEAN_VERSION = 3


def main():
    # Load clean silver before bad batch
    clean_silver = DeltaTable(SILVER_PATH, version=CLEAN_VERSION)
    clean_df = clean_silver.to_pandas()

    print(f"Clean silver rows: {len(clean_df)}")

    # Load bronze
    bronze = DeltaTable(BRONZE_PATH)
    bronze_df = bronze.to_pandas()

    bronze_df["created_at"] = pd.to_datetime(bronze_df["created_at"])

    # Identify latest batch (day 5)
    latest_hour = bronze_df["created_at"].max().floor("h")
    day5_df = bronze_df[bronze_df["created_at"] >= latest_hour]

    print(f"Recovered day 5 rows: {len(day5_df)}")

    corrected = pd.concat([clean_df, day5_df], ignore_index=True)

    corrected = corrected.drop_duplicates(subset=["id"], keep="last")

    write_deltalake(
        CORRECTED_PATH,
        corrected,
        mode="overwrite",
        schema_mode="overwrite"
    )

    print(f"Corrected rows: {len(corrected)}")
    print("silver_corrected created successfully")


if __name__ == "__main__":
    main()