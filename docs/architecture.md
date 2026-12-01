# BharatBazaar — Synthetic Data Generation

## 1. Overview

BharatBazaar uses a Python-based synthetic data generator to simulate the operational data of an omnichannel Indian retail business.

The generator uses Python and Faker to create realistic-looking retail entities, transactions, inventory snapshots and return records.

SQLite is used as the source database.

The generated dataset is designed not only to simulate normal retail operations but also to introduce controlled data-quality issues and historical changes for testing data engineering workflows.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Synthetic data generation | Faker |
| Source database | SQLite |
| Database interface | Python `sqlite3` |
| Export format | Parquet |
| Data processing | PySpark |

## 3. Source Code

The primary generator is maintained at:

```text
data-generation/
└── sqlite/
    └── new.py
```

The generator supports configurable execution through command-line arguments.

### Available arguments

| Argument | Purpose | Default |
|---|---|---|
| `--seed` | Random seed | `42` |
| `--days` | Number of days to generate | `120` |
| `--start-date` | Starting business date in IST | `2026-07-01` |
| `--scale` | Dataset scaling factor | `1.0` |
| `--out` | SQLite output path | `retail.db` |

The project dataset covers 365 days, from 1 July 2026 to 30 June 2027.

The actual execution parameters should be recorded alongside the generated dataset when reproducing the project.

## 4. Business Entities

The generator creates the following business entities.

| Entity | Description |
|---|---|
| Customers | Customer profiles and historical changes |
| Products | Retail product catalogue |
| Stores | Physical retail stores |
| Warehouses | Distribution and inventory locations |
| Orders | Customer order headers |
| Order lines | Individual products and quantities within orders |
| Inventory | Product inventory snapshots |
| Returns | Return requests and lifecycle changes |

### Product catalogue

The generator defines 300 products across six categories.

| Category | Product count |
|---|---:|
| Grocery | 70 |
| Electronics | 45 |
| Apparel | 60 |
| Home | 50 |
| Beauty | 45 |
| Toys | 30 |
| **Total** | **300** |

The simulated retail network includes 15 stores and 2 warehouses.

## 5. Historical Data Behaviour

The generator simulates changes to mutable entities over time.

Examples include:

- Customer profile changes.
- Product price changes.
- Product status changes.
- Store and customer attribute updates.
- Order lifecycle transitions.
- Return lifecycle transitions.

These changes produce multiple versions of certain business entities.

The `updated_at` field is used to represent record updates and support latest-state selection and incremental-ingestion experiments.

The source data therefore contains both historical versions and current-state information.

## 6. Data Quality and Realism

The generator deliberately introduces data imperfections.

### Missing and invalid values

- Missing customer identifiers.
- Missing customer attributes.
- Missing order totals.
- Invalid order-total values.
- Missing return reasons.
- Missing refund amounts.

### Quantity and transaction anomalies

- Negative order quantities.
- Zero quantities.
- Duplicate order-line records.
- Duplicate order versions.
- Order-total inconsistencies.

### Historical and schema-related events

- Multiple versions of business records.
- Product price changes.
- Customer movement and segment changes.
- Inventory stockouts and replenishment.
- Order and return status transitions.
- Schema drift and simulation events.

These issues are intentionally generated to provide realistic scenarios for data profiling, transformation and validation.

## 7. Supporting Metadata Tables

In addition to the business entities, the generator creates supporting tables.

| Table | Purpose |
|---|---|
| `_dirt_log` | Records injected data-quality issues |
| `_drift_events` | Records schema drift events |
| `_sim_events` | Records simulation events |
| `_truth_daily` | Stores clean daily reference values |
| `_meta` | Stores generation metadata |
| `sqlite_sequence` | SQLite-managed sequence metadata |

The dirt log and daily truth table are useful for validating whether Silver transformations correct or preserve source values appropriately.

## 8. Timestamp Conventions

The generator uses different timestamp conventions for event timestamps and business dates.

- Event timestamps are stored as UTC ISO-formatted strings.
- Inventory `snapshot_date` values represent IST business dates.
- `_truth_daily` dates also represent IST business dates.

The source timestamps should be preserved during ingestion.

Business reporting dates are derived using the agreed UTC-to-IST reporting convention.

The distinction is important because UTC timestamps near midnight can fall on a different calendar date from the corresponding IST business date.

## 9. Reproducibility

The generator exposes a seed parameter to support repeatable synthetic-data generation.

Example:

```bash
python new.py --seed 42 --days 365 --scale 1.0 --start-date 2026-07-01 --out retail_365d.db
```

The same seed and configuration are intended to produce repeatable data.

However, exact byte-for-byte reproducibility should be verified against the actual generator implementation and dependency versions before being claimed.

The generator also writes a `generation_summary.json` file containing generation information.

## 10. Important Implementation Considerations

### Database overwrite behaviour

The generator's write operation removes an existing output database before creating a new one.

Therefore, use the output path carefully and retain backups of any database that must be preserved.

### Dataset size

The project source database is approximately 1.3 GB.

The generated SQLite database and large Parquet exports are not intended to be committed to GitHub.

### Source-to-export verification

The Parquet export and verification scripts are maintained separately:

```text
data-generation/
└── parquet/
    ├── export_to_parquet.py
    └── verify.py
```

The verification script compares SQLite table row counts with Parquet metadata row counts.

This validates row-count consistency but does not independently prove complete schema or value-level equivalence.

## 11. Project Role

Synthetic data generation provides the foundation for the entire BharatBazaar project.

It enables controlled experimentation with:

- Batch ingestion.
- API pagination.
- Historical data handling.
- Data quality and cleansing.
- Schema drift.
- Referential integrity.
- Business reconciliation.
- Dimensional modelling.

The generator turns a simple retail simulation into a practical data engineering environment with realistic transformation and validation challenges.

