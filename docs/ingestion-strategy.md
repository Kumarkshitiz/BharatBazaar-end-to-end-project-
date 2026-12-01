# BharatBazaar — Data Ingestion Strategy

## 1. Overview

BharatBazaar explores two approaches for ingesting retail data into Microsoft Fabric:

1. API-based ingestion using FastAPI, Azure Functions, HTTP pagination and PySpark.
2. Parquet-based bulk ingestion using SQLite exports and Fabric Lakehouse Files.

The API approach was implemented as an engineering experiment. The Parquet approach was selected for the final bulk-ingestion workflow.

The objective was to evaluate ingestion patterns, understand their performance characteristics and select an approach suitable for the project's dataset size.

## 2. Source System

The source system is a synthetic retail database generated using Python and Faker.

**Source database:** SQLite  
**Database size:** Approximately 1.3 GB  
**Primary entities:** Orders, customers, products, stores, inventory and returns.

The source database contains historical versions, supporting metadata and deliberately injected data-quality issues.

## 3. Approach 1 — API-Based Ingestion

### Architecture

```text id="3x21bh"
SQLite Database
      |
      v
   FastAPI
      |
      v
 Azure Functions
      |
      v
 HTTP JSON API
      |
      v
 Fabric PySpark Notebook
      |
      v
 Bronze Delta Tables
```

### Implementation

A FastAPI application exposes selected source entities through HTTP endpoints.

The API supports:

- API-key authentication through the `X-API-Key` header.
- Entity-based data retrieval.
- Pagination using `limit` and `offset`.
- Incremental filtering through `updated_since`, where supported.
- Health and metadata endpoints.

The API is hosted through Azure Functions using an ASGI integration.

### Fabric ingestion

A Fabric notebook retrieves records using sequential HTTP requests.

The implementation:

1. Requests records from the API.
2. Reads paginated JSON responses.
3. Accumulates records into batches.
4. Converts JSON records into a PySpark DataFrame.
5. Writes data to Delta tables.
6. Uses overwrite for the first batch and append for subsequent batches.

The experimental notebook processes:

- `orders`
- `customers`
- `returns`

### Performance observation

The API approach demonstrated approximately 20,000 rows ingested in around 20 seconds during the project experiment.

This was considered too slow for the project's bulk-ingestion requirement.

The result was an observed experimental measurement, not a comprehensive benchmark across different batch sizes, network conditions or concurrency settings.

### Limitations identified

- Sequential HTTP pagination introduces request overhead.
- JSON serialization and deserialization add processing overhead.
- The approach requires repeated API requests.
- Driver-side batch accumulation can increase memory pressure.
- The implementation uses offset-based pagination.
- Retry and recovery mechanisms were limited.
- API credentials must be managed securely.

### Decision

The API approach was retained as an engineering experiment but was not selected as the final bulk-ingestion method.

It remains a useful reference for scenarios where data must be exposed through controlled service interfaces.

## 4. Approach 2 — Parquet-Based Bulk Ingestion

### Architecture

```text id="6j4kse"
SQLite Database
      |
      v
Python Export Script
      |
      v
Chunked Data Extraction
      |
      v
Parquet Files
      |
      v
Fabric Lakehouse Files
      |
      v
Fabric PySpark Notebook
      |
      v
Bronze Delta Tables
```

### SQLite-to-Parquet export

The export script reads SQLite tables in chunks and writes Parquet files using pandas and PyArrow.

Key implementation details:

| Parameter | Value |
|---|---|
| Source | SQLite |
| Export format | Parquet |
| Chunk size | 100,000 rows |
| Compression | Snappy |
| Output directory | `parquet_export/` |
| Export method | Chunked extraction |

The exporter:

1. Connects to SQLite in read-only mode.
2. Retrieves source table schemas.
3. Reads data in chunks.
4. Converts extracted data into Arrow tables.
5. Writes compressed Parquet files.
6. Compares exported row counts with source row counts.

The current exporter casts source columns to text before writing Parquet. This preserves raw representations but produces a string-oriented schema that requires downstream type standardization.

### Fabric ingestion

The exported Parquet datasets are placed in:

`Files/bharat_bazaar`

The Bronze notebook:

1. Reads each Parquet dataset.
2. Creates a Spark DataFrame.
3. Writes the DataFrame as a managed Delta table.
4. Uses overwrite mode with schema overwrite enabled.
5. Records the resulting table row counts and schemas.

### Advantages

- Suitable for bulk data transfer.
- Avoids repeated HTTP request overhead.
- Supports columnar storage and compression.
- Enables chunked source extraction.
- Integrates naturally with Spark-based processing.
- Separates source extraction from Fabric transformation.

## 5. Comparison

| Evaluation | API ingestion | Parquet bulk ingestion |
|---|---|---|
| Transfer method | HTTP JSON | Parquet files |
| Data retrieval | Paginated requests | Chunked extraction |
| Serialization | JSON | Columnar Parquet |
| Fabric processing | PySpark | PySpark |
| Request overhead | Repeated HTTP calls | No repeated API calls during file loading |
| Best suited to | Service-based access | Bulk data movement |
| Project decision | Experimental | Final bulk-ingestion approach |

## 6. Final Ingestion Decision

Parquet-based bulk ingestion was selected for the BharatBazaar project.

The decision was based on the dataset size and the observed performance limitations of the API experiment.

The final process is:

1. Generate synthetic retail data in SQLite.
2. Export source tables to Parquet using chunked extraction.
3. Verify exported row counts against SQLite.
4. Place Parquet datasets in Fabric Lakehouse Files.
5. Load Parquet datasets into Bronze Delta tables.
6. Continue processing through Bronze profiling and Silver transformations.

The API implementation remains documented as an alternative ingestion experiment rather than being presented as the final production path.

## 7. Source Code

Relevant scripts are maintained in the following locations:

```text id="5wyvma"
data-generation/
├── sqlite/
│   └── new.py
└── parquet/
    ├── export_to_parquet.py
    └── verify.py

ingestion/
└── api/
    ├── app.py
    ├── __init__.py
    └── function_app.py
```

The Fabric API-ingestion notebook is maintained as an experimental artifact if included in the repository.

The final Parquet-to-Bronze notebook is maintained under:

`fabric/notebooks/bronze/01_bronze_files_to_tables.py`

## 8. Important Distinctions

- Azure Functions hosts the FastAPI application; it is not the storage destination for the Parquet files.
- Fabric Lakehouse Files is the documented location used by the final bulk-ingestion workflow.
- Azure Blob Storage was explored separately, but a completed direct-upload implementation has not been established in the available project evidence.
- The row-count verification script does not establish complete schema or value-level equivalence.
- The current bulk-loading notebook uses overwrite mode rather than incremental ingestion.

## 9. Conclusion

The project evaluated both service-based and file-based ingestion patterns.

The API experiment provided practical experience with authentication, pagination, HTTP requests and PySpark ingestion.

The Parquet-based approach provided a more suitable bulk-loading workflow for the project's large synthetic dataset.

This decision reflects the project's observed requirements and experimental results rather than a claim that Parquet is universally superior to API ingestion.