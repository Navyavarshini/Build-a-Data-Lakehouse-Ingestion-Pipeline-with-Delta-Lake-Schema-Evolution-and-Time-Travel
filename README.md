# Data Lakehouse Pipeline with Delta Lake

## Project Overview

This project implements a production-style modern data engineering pipeline using Delta Lake, DuckDB, Flask, React, and Docker Compose.

The system demonstrates core lakehouse engineering concepts including:

- Medallion architecture (Bronze and Silver layers)
- Schema validation using Pydantic
- Delta Lake ACID transactions
- Schema evolution without pipeline failure
- Time travel based recovery from bad data
- Transaction log inspection
- Versioned SQL querying with DuckDB
- REST API based lakehouse exploration
- Containerized deployment with Docker Compose

The project uses GitHub Archive event data as the ingestion source and simulates a five-day ingestion lifecycle including schema evolution and data corruption recovery.

This implementation uses the `delta-rs` Python library, which provides Delta Lake functionality without requiring Apache Spark. Delta Lake transaction behavior and ACID guarantees are based on the Delta transaction log protocol. :contentReference[oaicite:0]{index=0}

---

## Objective

Build a robust multi-stage data ingestion pipeline using Delta Lake to demonstrate modern data engineering principles.

Key objectives achieved:

- Build Bronze and Silver layers using Delta Lake
- Validate source schema using Pydantic
- Support dynamic schema evolution
- Simulate bad batch corruption
- Recover historical data using Delta time travel
- Build a Flask + DuckDB exploration API
- Build a React-based web explorer
- Deploy the full application using Docker Compose
- Analyze Delta transaction logs and ACID guarantees

---

## Architecture

### System Components

**Data Source**
- GitHub Archive hourly JSON event files
- Simulated as daily ingestion batches

**Pipeline**
- Python ingestion scripts
- Schema validation with Pydantic
- Delta Lake writes with delta-rs

**Lakehouse Storage**
- Local filesystem Delta tables
- Bronze layer
- Silver layer
- Corrected recovery table

**API Layer**
- Flask REST API
- DuckDB analytical query engine
- Delta table version inspection

**Frontend**
- React single-page application
- Table version explorer
- Metadata viewer
- SQL query runner

**Containerization**
- Docker multi-stage build
- Docker Compose orchestration

---

## Project Structure

```text
data-lakehouse-pipeline/
│
├── data/
│   ├── source/
│   │   ├── day_1.json.gz
│   │   ├── day_2.json.gz
│   │   ├── day_3.json.gz
│   │   ├── day_4.json.gz
│   │   └── day_5.json.gz
│   │
│   └── lakehouse/
│       ├── bronze/
│       ├── silver/
│       └── silver_corrected/
│
├── pipeline/
│   ├── __init__.py
│   ├── models.py
│   ├── ingest.py
│   ├── modify_day3.py
│   └── correct_data.py
│
├── explorer/
│   ├── api/
│   │   └── app.py
│   │
│   └── ui/
│       ├── src/
│       ├── public/
│       └── dist/
│
├── docs/
│   └── transaction_log_analysis.md
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## Technology Stack

### Data Engineering

- Python 3.11+
- Pandas
- Pydantic
- Delta Lake (`deltalake`)
- DuckDB

### Backend

- Flask
- Flask-CORS

### Frontend

- React
- Vite
- JavaScript

### Deployment

- Docker
- Docker Compose

---

## Medallion Architecture

### Bronze Layer

Purpose:

Raw validated ingestion layer.

Characteristics:

- Append-only ingestion
- Preserves source records
- Minimal transformation
- Delta transaction history maintained

Location:

```text
data/lakehouse/bronze
```

---

### Silver Layer

Purpose:

Clean analytical layer.

Transformations:

- Deduplication by `id`
- Timestamp normalization
- Upsert-style overwrite logic
- Schema evolution support

Location:

```text
data/lakehouse/silver
```

---

### Recovery Layer

Purpose:

Safe corrected recovery table after bad batch simulation.

Location:

```text
data/lakehouse/silver_corrected
```

---

## Environment Variables

Documented in:

```text
.env.example
```

Example:

```env
FLASK_APP=explorer/api/app.py
FLASK_ENV=production
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
DATA_LAKEHOUSE_PATH=data/lakehouse
```

---

## Setup Instructions

## 1. Clone Repository

```bash
git clone <repository-url>
cd data-lakehouse-pipeline
```

---

## 2. Create Python Environment

```bash
python -m venv venv
```

Activate:

Windows Git Bash:

```bash
source venv/Scripts/activate
```

Windows CMD:

```bash
venv\Scripts\activate
```

Linux/macOS:

```bash
source venv/bin/activate
```

---

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 4. Install Frontend Dependencies

```bash
cd explorer/ui
npm install
npm run build
cd ../..
```

---

## 5. Prepare Source Data

Place GitHub Archive files in:

```text
data/source/
```

Expected:

```text
day_1.json.gz
day_2.json.gz
day_3.json.gz
day_4.json.gz
day_5.json.gz
```

---

## Pipeline Execution

## Day 1

```bash
python -m pipeline.ingest --day 1
```

Expected:

```text
Valid records: 101917
Bronze ingestion complete
Silver build complete
```

---

## Day 2

```bash
python -m pipeline.ingest --day 2
```

---

## Day 3 Schema Evolution

Modify source file:

```bash
python pipeline/modify_day3.py
mv data/source/day_3_modified.json.gz data/source/day_3.json.gz
```

Run:

```bash
python -m pipeline.ingest --day 3
```

This introduces:

```text
device_fingerprint
```

Schema evolution uses:

```python
schema_mode="merge"
```

---

## Day 4

```bash
python -m pipeline.ingest --day 4
```

---

## Day 5 Bad Batch Simulation

Run:

```bash
python -m pipeline.ingest --day 5
```

This intentionally corrupts:

```text
actor_login
```

via SHA256 hashing to simulate bad ingestion logic.

---

## Data Recovery Using Time Travel

Run:

```bash
python pipeline/correct_data.py
```

Expected:

```text
Clean silver rows: 406971
Recovered day 5 rows: 92570
Corrected rows: 499541
silver_corrected created successfully
```

Recovery logic:

- Load Silver version before bad batch
- Extract correct Day 5 records
- Merge datasets
- Deduplicate
- Write to:

```text
data/lakehouse/silver_corrected
```

---

## Validation Commands

## Bronze Validation

```bash
python
```

```python
import duckdb

con = duckdb.connect()
con.execute("LOAD delta")

con.execute("""
SELECT COUNT(*)
FROM delta_scan('data/lakehouse/bronze')
""").fetchall()
```

---

## Silver Deduplication Validation

```python
con.execute("""
SELECT COUNT(*)
FROM (
    SELECT id, COUNT(*) c
    FROM delta_scan('data/lakehouse/silver')
    GROUP BY id
    HAVING c > 1
)
""").fetchall()
```

Expected:

```text
0
```

---

## Schema Evolution Validation

```python
con.execute("""
DESCRIBE SELECT *
FROM delta_scan('data/lakehouse/silver')
""").fetchall()
```

Must contain:

```text
device_fingerprint
```

Check populated rows:

```python
con.execute("""
SELECT COUNT(*)
FROM delta_scan('data/lakehouse/silver')
WHERE device_fingerprint IS NOT NULL
""").fetchall()
```

Expected:

greater than zero.

---

## Time Travel Validation

```python
con.execute("""
ATTACH 'data/lakehouse/silver' AS silver_old (TYPE delta)
""")

con.execute("""
SELECT COUNT(*)
FROM silver_old AT (VERSION => 3)
""").fetchall()
```

---

## Corrected Table Validation

```python
con.execute("""
SELECT COUNT(*)
FROM delta_scan('data/lakehouse/silver_corrected')
""").fetchall()
```

Expected:

```text
499541
```

---

## Docker Deployment

Build and run:

```bash
docker compose up --build -d
```

Check:

```bash
docker compose ps
```

Expected:

```text
healthy
```

Stop:

```bash
docker compose down
```

---

## API Endpoints

Base URL:

```text
http://localhost:5000
```

---

### Health Check

```http
GET /api/health
```

Example:

```bash
curl http://localhost:5000/api/health
```

Response:

```json
{
  "status": "healthy"
}
```

---

### List Table Versions

```http
GET /api/tables/silver/versions
```

Example:

```bash
curl http://localhost:5000/api/tables/silver/versions
```

Response:

```json
[
  {
    "version": 4,
    "timestamp": 1779085959821,
    "operation": "WRITE"
  }
]
```

---

### Version Metadata

```http
GET /api/tables/silver/versions/3
```

Example:

```bash
curl http://localhost:5000/api/tables/silver/versions/3
```

Response:

```json
{
  "rowCount": 406971,
  "schema": {
    "id": "VARCHAR"
  }
}
```

---

### SQL Query Execution

```http
POST /api/tables/silver/query
```

Example:

```bash
curl -X POST http://localhost:5000/api/tables/silver/query \
  -H "Content-Type: application/json" \
  --data-raw '{"query":"SELECT type, COUNT(*) AS event_count FROM table GROUP BY type ORDER BY event_count DESC LIMIT 5","version":3}'
```

---

## Frontend UI

Access:

```text
http://localhost:3000
```

Features:

- Bronze/Silver table selector
- Delta version browser
- Metadata viewer
- SQL query editor
- Results table

---

## Delta Transaction Log Analysis

See:

```text
docs/transaction_log_analysis.md
```

Covers:

- commitInfo
- protocol
- metaData
- add actions
- ACID guarantees
- optimistic concurrency
- transaction log role
- lock-free concurrency model

---

## Submission Checklist

Included artifacts:

- Application source code
- Dockerfile
- docker-compose.yml
- .env.example
- docs/transaction_log_analysis.md
- README.md
- ingestion pipeline
- recovery pipeline
- React UI
- Flask API

---

## Known Assumptions

- GitHub Archive files are pre-downloaded
- Day 3 schema modification is simulated
- Day 5 corruption is intentionally injected
- Local filesystem used instead of cloud object storage

---

## FAQ

### Do I need Apache Spark?

No.

This implementation uses delta-rs.

---

### Why DuckDB?

DuckDB provides fast analytical SQL querying directly against Delta tables.

---

### Why overwrite Silver instead of MERGE?

delta-rs does not provide Spark-style MERGE ergonomics for this workflow.

This project simulates upsert behavior by:

- loading Bronze
- deduplicating
- overwriting Silver

---

### Why is schema evolution safe?

Delta transaction logs track schema metadata separately from Parquet files, enabling controlled schema changes. :contentReference[oaicite:1]{index=1}

---

## Author

Developed as a modern data engineering portfolio project demonstrating practical Delta Lake lakehouse implementation.