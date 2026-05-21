import gzip
import json
import uuid

INPUT_FILE = "data/source/day_3.json.gz"
OUTPUT_FILE = "data/source/day_3_modified.json.gz"

inject_limit = 200
count = 0

with gzip.open(INPUT_FILE, "rt", encoding="utf-8") as infile:
    with gzip.open(OUTPUT_FILE, "wt", encoding="utf-8") as outfile:
        for line in infile:
            obj = json.loads(line)

            if count < inject_limit:
                obj["device_fingerprint"] = str(uuid.uuid4())
                count += 1

            outfile.write(json.dumps(obj) + "\n")

print(f"Injected device_fingerprint into {count} records")