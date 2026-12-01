# BharatBazaar — Fabric Pipeline

## 1. Overview

**Pipeline name:** `BharatBazaar_Ingestion_PL`  
**Platform:** Microsoft Fabric  
**Purpose:** Orchestrate the Bronze and Silver data processing workflow for the BharatBazaar retail data engineering project.

The pipeline coordinates the execution of four notebooks, moving data through ingestion, profiling, transformation and validation stages of the Medallion Architecture.

## 2. Pipeline Workflow

The pipeline consists of four notebook activities executed in sequence.

| Execution order | Notebook activity | Layer | Purpose |
|---:|---|---|---|
| 1 | Bronze Layer — Files to Tables | Bronze | Reads Parquet files from Lakehouse Files and creates Bronze Delta tables. |
| 2 | Bronze Data Profiling | Bronze | Profiles source data, examines data quality, identifies anomalies and records validation findings. |
| 3 | Silver Transformations | Silver | Cleans, standardizes and transforms Bronze data into Silver tables while preserving unresolved exceptions. |
| 4 | Silver Sign-off | Silver | Performs or records Silver validation and sign-off activities before downstream Gold modelling. |

## 3. Architecture Flow

```text
Parquet Files
     |
     v
Fabric Lakehouse Files
     |
     v
[01] Bronze Layer — Files to Tables
     |
     v
Bronze Delta Tables
     |
     v
[02] Bronze Data Profiling
     |
     v
Bronze Validation Evidence
     |
     v
[03] Silver Transformations
     |
     v
Silver Tables
     |
     v
[04] Silver Sign-off
     |
     v
Silver Validation and Handoff
```

## 4. Pipeline Components

### Activity 1 — Bronze Layer: Files to Tables

- Reads Parquet datasets from `Files/bharat_bazaar`.
- Loads source datasets into the Lakehouse as Delta tables.
- Uses overwrite mode with schema overwrite enabled.
- Records table row counts and schema information.

### Activity 2 — Bronze Data Profiling

- Examines source table counts and schemas.
- Profiles nulls, duplicate records and business keys.
- Checks referential integrity.
- Examines timestamps, numeric values and monetary calculations.
- Records data-quality findings without modifying Bronze data.

### Activity 3 — Silver Transformations

- Selects the appropriate latest-state records for mutable entities.
- Standardizes data types and business attributes.
- Corrects anomalies when supported by evidence.
- Removes duplicate order-line business keys.
- Preserves unresolved source exceptions and relevant quality flags.
- Creates the Silver-layer tables.

### Activity 4 — Silver Sign-off

- Supports the validation and review of Silver-layer outputs.
- Records known limitations and approved project decisions.
- Establishes readiness considerations for Gold dimensional modelling.

## 5. Fabric Resources

| Resource | Name |
|---|---|
| Lakehouse | `BharatBazaarLH` |
| Warehouse | `BharatBazaarWH` |
| Pipeline | `BharatBazaar_Ingestion_PL` |
| Bronze source folder | `Files/bharat_bazaar` |

## 6. Medallion Architecture

The pipeline implements the first two stages of the project's Medallion Architecture.

- **Bronze:** Stores source data in Delta tables while preserving the raw representation.
- **Silver:** Applies justified data-quality corrections, standardization and business-level consistency checks.
- **Gold:** Analytical dimensional modelling is implemented separately in the Fabric Warehouse.

Gold Warehouse implementation is not represented as a fifth activity in this pipeline.

## 7. Execution and Dependencies

The intended processing order is:

1. Source files must be available in the Lakehouse Files area before Bronze ingestion.
2. Bronze tables must be created before Bronze profiling.
3. Bronze validation precedes Silver transformations.
4. Silver transformations precede the Silver sign-off stage.

The pipeline's actual activity dependency configuration should be verified against the Fabric pipeline canvas.

## 8. Operational Considerations

- The Bronze ingestion notebook uses overwrite mode; it performs a full reload rather than incremental ingestion.
- Source Parquet files must be available before pipeline execution.
- Notebook failures should be investigated at the activity level.
- Silver transformations must preserve traceability to Bronze data.
- A successful pipeline execution does not independently prove data-quality completeness or business sign-off.

