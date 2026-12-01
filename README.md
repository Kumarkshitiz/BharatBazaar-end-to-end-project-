# BharatBazaar — Retail Data Engineering Project

An end-to-end retail data engineering project using Python, SQLite, Parquet and Microsoft Fabric. The project simulates an omnichannel Indian retailer and implements a Medallion Architecture, from synthetic data generation to a dimensional Gold Warehouse.

## Architecture

```text
Python + Faker
      |
      v
    SQLite
      |
      v
 Parquet Export
      |
      v
 Fabric Lakehouse
      |
      v
 Bronze Layer
      |
      v
 Silver Layer
      |
      v
 Fabric Warehouse
      |
      v
 Gold Layer
      |
      v
 Semantic Model
```

An API-based ingestion approach was also implemented and evaluated as an experiment. Parquet-based bulk ingestion was selected for the final workflow.

## Technology Stack

| Area | Technology |
|---|---|
| Programming | Python |
| Synthetic data | Faker |
| Source database | SQLite |
| API experiment | FastAPI, Azure Functions |
| File format | Parquet |
| Data processing | PySpark |
| Data platform | Microsoft Fabric |
| Storage | Fabric Lakehouse |
| Data warehouse | Fabric Warehouse |
| Analytical modelling | Dimensional modelling |
| Semantic layer | Fabric Semantic Model |

## Project Components

### 1. Synthetic Data Generation

A Python generator creates synthetic retail data covering customers, products, stores, warehouses, orders, order lines, inventory and returns.

The dataset includes historical changes and deliberately injected data-quality issues.

### 2. Data Ingestion

Two approaches were explored:

- **API ingestion:** FastAPI hosted through Azure Functions, with HTTP pagination and PySpark.
- **Parquet ingestion:** Chunked SQLite extraction, Parquet export and bulk loading into Fabric Lakehouse Files.

Parquet was selected for the final bulk-ingestion workflow.

### 3. Medallion Architecture

| Layer | Implementation |
|---|---|
| Bronze | Source data loaded into Delta tables and profiled |
| Silver | Data cleansing, standardization and validation |
| Gold | Dimensional Warehouse with facts, dimensions and analytical views |

### 4. Gold Warehouse

**Dimensions**
- DimDate
- DimProduct
- DimStore
- DimWarehouse
- DimCustomer

**Fact tables**
- FactOrders
- FactSales
- FactReturns
- FactInventorySnapshot

**Analytical views**
- vw_DailySalesPerformance
- vw_ProductPerformance
- vw_StorePerformance
- vw_InventoryHealth
- vw_ReturnAnalysis
- vw_LatestReturnStatus
- vw_DailySalesReconciliation

### 5. Semantic Model

The semantic model connects five dimensions to four fact tables through 15 one-to-many relationships, using single-direction filtering.

## Repository Structure

```text
BharatBazaar/
├── README.md
├── .gitignore
├── .funcignore
├── requirements.txt
│
├── docs/
│   ├── architecture.md
│   ├── project-overview.md
│   ├── data-generation.md
│   ├── ingestion-strategy.md
│   ├── performance-analysis.md
│   ├── medallion-architecture.md
│   ├── gold-data-contract.md
│   ├── validation/
│   └── screenshots/
│
├── data-generation/
│   ├── sqlite/
│   └── parquet/
│
├── ingestion/
│   └── api/
│
└── fabric/
    ├── notebooks/
    │   ├── bronze/
    │   └── silver/
    ├── pipelines/
    ├── warehouse/
    │   ├── dimensions/
    │   ├── facts/
    │   ├── views/
    │   └── validation/
    └── semantic-model/
```

## Getting Started

### Prerequisites

- Python
- SQLite
- Microsoft Fabric workspace
- Fabric Lakehouse and Warehouse
- PySpark environment through Fabric

### 1. Clone the repository

```bash
git clone <repository-url>
cd BharatBazaar
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Generate synthetic data

```bash
python data-generation/sqlite/new.py --seed 42 --days 365 --scale 1.0 --start-date 2026-07-01 --out retail_365d.db
```

The generator's output database is local and should not be committed to GitHub.

### 4. Export to Parquet

Run the export script:

```bash
python data-generation/parquet/export_to_parquet.py
```

Run the verification script:

```bash
python data-generation/parquet/verify.py
```

Review the scripts' configuration and database paths before execution.

### 5. Continue in Microsoft Fabric

1. Create the `BharatBazaarLH` Lakehouse.
2. Place the exported Parquet datasets under `Files/bharat_bazaar`.
3. Execute the Bronze notebooks.
4. Execute the Silver transformations.
5. Review the validation documentation.
6. Deploy or execute the Gold SQL scripts in `BharatBazaarWH`.
7. Configure and validate the semantic model.

## Fabric Resources

| Resource | Name |
|---|---|
| Lakehouse | `BharatBazaarLH` |
| Warehouse | `BharatBazaarWH` |
| Pipeline | `BharatBazaar_Ingestion_PL` |
| Gold schema | `gold` |

## Data Quality and Engineering Decisions

The project addresses:

- Missing and invalid values.
- Duplicate business keys.
- Historical entity versions.
- Referential-integrity issues.
- Timestamp and timezone differences.
- Order-total and order-line reconciliation.
- Inventory and return lifecycle validation.
- Schema drift and source anomalies.

The transformation approach is evidence-based: correct what can be justified, preserve unresolved exceptions and document the difference.

See the [Bronze validation report](docs/validation/bronze-data-validation-report.md), [Silver transformation report](docs/validation/silver-transformations-report.md) and [Silver sign-off](docs/validation/silver-sign-off.md).

## Documentation

| Document | Description |
|---|---|
| [Project Overview](docs/project-overview.md) | Business scenario, scope and objectives |
| [Architecture](docs/architecture.md) | End-to-end technical architecture |
| [Data Generation](docs/data-generation.md) | Synthetic dataset generation |
| [Ingestion Strategy](docs/ingestion-strategy.md) | API and Parquet ingestion approaches |
| [Performance Analysis](docs/performance-analysis.md) | API experiment and ingestion decision |
| [Medallion Architecture](docs/medallion-architecture.md) | Bronze, Silver and Gold |
| [Gold Data Contract](docs/gold-data-contract.md) | Proposed analytical modelling rules |
| [Bronze Validation](docs/validation/bronze-data-validation-report.md) | Source profiling and validation |
| [Silver Transformations](docs/validation/silver-transformations-report.md) | Silver transformation findings |
| [Silver Sign-off](docs/validation/silver-sign-off.md) | Decisions, limitations and handoff status |

## Current Scope

The project covers synthetic data generation, ingestion experiments, Fabric Lakehouse processing, data validation, Gold Warehouse modelling and semantic model relationships.

Power BI dashboards, reports and DAX measures are outside the current project scope.


## Project Status

The Bronze and Silver processing workflows, Gold Warehouse model and semantic model have been implemented in the Fabric environment.

The repository documents the engineering journey, including the API ingestion experiment, the final bulk-ingestion decision and the data-quality decisions made throughout the project.

