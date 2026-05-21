# Delta Lake Transaction Log Analysis

## Overview

Delta Lake brings ACID transaction guarantees to data lakes by combining Parquet data files with a transaction log stored in the `_delta_log` directory.

In this project, the Silver Delta table is located at:

```text
data/lakehouse/silver
```

Inside that folder, Delta Lake maintains:

```text
data/lakehouse/silver/_delta_log
```

This directory contains JSON transaction commit files such as:

```text
00000000000000000000.json
00000000000000000001.json
00000000000000000002.json
00000000000000000003.json
00000000000000000004.json
```

Each file represents one atomic transaction committed to the table.

---

## Structure of a Delta Commit File

Example commit file:

```text
data/lakehouse/silver/_delta_log/00000000000000000003.json
```

A Delta transaction log file contains several action records.

### 1. commitInfo

Example:

```json
{
  "commitInfo": {
    "timestamp": 1779085906746,
    "operation": "WRITE",
    "operationParameters": {
      "mode": "Overwrite"
    }
  }
}
```

Purpose:

- Records metadata about the transaction
- Stores when the transaction occurred
- Identifies the type of operation performed
- Helps with auditing and debugging

Important fields:

- `timestamp` → transaction commit time
- `operation` → operation type (`WRITE`, `CREATE TABLE`, etc.)
- `operationParameters` → configuration used for the operation

In this project, every Silver rebuild creates a new WRITE transaction.

---

### 2. protocol

Example:

```json
{
  "protocol": {
    "minReaderVersion": 1,
    "minWriterVersion": 2
  }
}
```

Purpose:

Defines compatibility rules for Delta readers and writers.

Meaning:

- `minReaderVersion` → minimum Delta client version required to read the table
- `minWriterVersion` → minimum Delta client version required to write to the table

This protects tables from incompatible software versions.

---

### 3. metaData

Example:

```json
{
  "metaData": {
    "id": "table-uuid",
    "format": {
      "provider": "parquet"
    },
    "schemaString": "...",
    "partitionColumns": []
  }
}
```

Purpose:

Stores table metadata.

Contains:

- unique table identifier
- file format
- schema definition
- partition configuration
- table properties

In this project, schema evolution added:

```text
device_fingerprint
```

to the Silver schema.

---

### 4. add Actions

Example:

```json
{
  "add": {
    "path": "part-00000-xxxx.snappy.parquet",
    "size": 123456,
    "modificationTime": 1779085906746
  }
}
```

Purpose:

Indicates new Parquet files added to the current table version.

Contains:

- physical file path
- file size
- modification timestamp
- optional statistics

Delta readers reconstruct the table state by reading the transaction log and including only active files.

---

## How Delta Lake Provides ACID Guarantees

Delta Lake provides ACID transactions on top of object storage using the transaction log.

### Atomicity

Atomicity means a transaction either fully succeeds or fully fails.

Example:

If Silver table overwrite fails halfway through:

- incomplete Parquet files may exist
- BUT no transaction log commit is recorded

Readers ignore incomplete files.

Result:

No partial writes become visible.

---

### Consistency

Consistency means every committed table version remains valid.

Delta enforces:

- schema validation
- protocol compatibility
- complete transaction commits

Example from this project:

Day 3 schema evolution safely introduced:

```text
device_fingerprint
```

using:

```python
schema_mode="merge"
```

This preserved consistency while evolving schema.

---

### Isolation

Isolation ensures concurrent writes do not corrupt the table.

Delta uses optimistic concurrency control.

Process:

1. Writer reads current table version
2. Writer prepares data files
3. Writer attempts to commit next transaction log file

Example:

Writer A and Writer B both start at version:

```text
00000000000000000004
```

Both attempt:

```text
00000000000000000005.json
```

Only one succeeds.

The loser detects conflict and retries.

This guarantees serial transaction ordering.

---

### Durability

Durability means committed transactions persist permanently.

Once a Delta log commit succeeds:

- transaction becomes part of table history
- time travel becomes possible
- recovery remains possible

Example from this project:

Bad Day 5 batch corrupted actor_login values.

Because earlier versions remained durable, we recovered using:

```python
DeltaTable("data/lakehouse/silver", version=3)
```

and created:

```text
silver_corrected
```

---

## Role of the Transaction Log

The `_delta_log` directory is the single source of truth.

Parquet files alone do NOT define the table.

The transaction log determines:

- active files
- removed files
- schema
- version history
- metadata
- commit ordering

This enables:

- time travel
- auditing
- rollback/recovery
- concurrent safety

---

## Optimistic Concurrency Control

Traditional databases often use locks.

Delta Lake avoids heavy locking.

Instead:

- multiple writers proceed optimistically
- conflicts are checked at commit time

Mechanism:

Writer tries atomic creation of:

```text
_next_version.json
```

using a put-if-absent style operation.

Meaning:

- create file ONLY if it does not already exist

If another writer already committed:

- commit fails
- transaction retries

This provides:

- concurrency
- correctness
- scalability

without centralized database locks.

---

## Why No Traditional Locks Are Needed

Database locks reduce concurrency and create bottlenecks.

Delta avoids this because:

- immutable Parquet files are written first
- commit happens only through atomic log creation
- conflicts are detected deterministically

Advantages:

- higher throughput
- simpler distributed coordination
- scalable lakehouse writes

---

## Project Relevance

This project demonstrated:

- Bronze raw ingestion
- Silver deduplicated transformation
- schema evolution
- bad batch simulation
- Delta time travel recovery
- transaction history inspection
- versioned querying with DuckDB
- ACID semantics in practice

This validates Delta Lake as a production-grade lakehouse storage layer.