# BharatBazaar — Project Overview

## 1. Introduction

BharatBazaar is an end-to-end retail data engineering project built using Python, SQLite and Microsoft Fabric.

The project simulates an omnichannel Indian retail business operating through physical stores and online sales channels.

It generates synthetic retail data, ingests it into Microsoft Fabric, processes it through a Medallion Architecture and organizes the resulting datasets into a dimensional Gold Warehouse.

The project focuses on practical data engineering challenges, including historical records, inconsistent source data, data quality, schema drift, ingestion performance, transformation logic and analytical data modelling.

## 2. Business Scenario

BharatBazaar represents a fictional retail organization managing operations across:

- Customers
- Products
- Physical stores
- Warehouses
- Customer orders
- Order line items
- Inventory snapshots
- Product returns

The business generates data through different operational processes. The source data contains historical changes, incomplete attributes, inconsistent values and other imperfections.

The objective is to transform this operational data into structured and reliable analytical datasets.

## 3. Project Objectives

The primary objectives are:

1. Generate a realistic synthetic retail dataset.
2. Store the source data in a relational SQLite database.
3. Explore different ingestion strategies.
4. Evaluate API-based ingestion and bulk file ingestion.
5. Implement Parquet-based bulk ingestion into Microsoft Fabric.
6. Build Bronze and Silver layers using PySpark.
7. Profile and validate source data quality.
8. Correct data issues using defensible transformation rules.
9. Preserve unresolved exceptions and maintain traceability.
10. Build a dimensional Gold Warehouse.
11. Establish relationships in a Fabric semantic model.

## 4. Dataset Overview

The synthetic dataset covers 365 days of retail activity, from 1 July 2026 to 30 June 2027.

The source database contains business entities and supporting metadata.

| Dataset | Description |
|---|---|
| orders | Retail order headers and order lifecycle information |
| order_lines | Individual products within orders |
| customers | Customer profiles and historical versions |
| products | Product catalogue and product attributes |
| stores | Physical retail locations |
| warehouses | Warehouse information |
| inventory | Inventory snapshots |
| returns | Return requests and lifecycle records |
| _dirt_log | Injected data-quality issue records |
| _drift_events | Schema drift events |
| _sim_events | Simulation events |
| _truth_daily | Daily reference data |
| _meta | Dataset metadata |
| sqlite_sequence | SQLite sequence metadata |

The source SQLite database contains approximately 1.3 GB of data.

The Bronze profiling report recorded 7,079,964 rows across the seven principal business tables.

## 5. Data Engineering Challenges

The project deliberately introduces source-system imperfections to simulate realistic data engineering scenarios.

### Data quality

- Missing customer attributes.
- Invalid and missing order totals.
- Negative and zero quantities.
- Duplicate order-line business keys.
- Inconsistent email and city formats.
- Missing return reasons.
- Unmatched customer references.

### Historical data

- Multiple versions of mutable business entities.
- Order lifecycle changes.
- Return lifecycle records.
- Inventory snapshots over time.

### Schema and data consistency

- Schema drift events.
- Null and inconsistent data types.
- Timestamp differences between UTC and IST.
- Referential-integrity checks.
- Reconciliation between order totals and order-line values.

These challenges are addressed through Bronze profiling, Silver transformations and documented preservation decisions.

## 6. Data Processing Architecture

The project follows the Medallion Architecture.

| Layer | Responsibility | Platform |
|---|---|---|
| Source | Synthetic retail data generation | Python, SQLite |
| Ingestion | File export and bulk loading | Parquet, Fabric |
| Bronze | Source data preservation and profiling | Fabric Lakehouse, PySpark |
| Silver | Cleansing, standardization and validation | Fabric Lakehouse, PySpark |
| Gold | Dimensional analytical modelling | Fabric Warehouse |
| Semantic | Relationships across facts and dimensions | Fabric Semantic Model |

## 7. Gold Data Model

The Gold Warehouse contains:

### Dimensions

- DimDate
- DimProduct
- DimStore
- DimWarehouse
- DimCustomer

### Facts

- FactOrders
- FactSales
- FactReturns
- FactInventorySnapshot

### Analytical views

- vw_DailySalesPerformance
- vw_ProductPerformance
- vw_StorePerformance
- vw_InventoryHealth
- vw_ReturnAnalysis
- vw_LatestReturnStatus
- vw_DailySalesReconciliation

The semantic model connects the five dimensions to the four fact tables through 15 relationships.

## 8. Key Engineering Decisions

The project documents several important engineering decisions:

- API-based ingestion was explored but not selected for final bulk ingestion because of performance limitations.
- Parquet was selected for the final bulk-loading workflow.
- Bronze data was retained as the source-level representation.
- Silver corrections were applied only where supported by evidence.
- Unrecoverable values were preserved rather than fabricated.
- Business reporting assumptions were documented separately from technical data-quality transformations.
- Dimensional modelling was used to organize analytical data in Gold.

## 9. Project Scope

### Included

- Synthetic data generation.
- SQLite source database.
- Parquet export.
- API ingestion experiment.
- Fabric Lakehouse ingestion.
- Bronze data profiling.
- Silver transformations and validation.
- Gold dimensional modelling.
- Analytical SQL views.
- Semantic model relationships.
- Engineering documentation and validation evidence.

### Excluded from current scope

- Power BI dashboards and reports.
- DAX measures and advanced semantic calculations.
- Production deployment of a live retail data platform.
- Real customer or transaction data.

## 10. Final Deliverables

The project deliverables include:

1. Python synthetic data generator.
2. SQLite-to-Parquet export and verification scripts.
3. FastAPI ingestion experiment.
4. Fabric Bronze and Silver notebooks.
5. Bronze and Silver validation documentation.
6. Gold Warehouse SQL implementation.
7. Gold dimensional model.
8. Fabric semantic model and relationship documentation.
9. Fabric pipeline documentation.
10. Technical architecture and project documentation.

## 11. Project Resources

| Resource | Name |
|---|---|
| Fabric Lakehouse | BharatBazaarLH |
| Fabric Warehouse | BharatBazaarWH |
| Fabric Pipeline | BharatBazaar_Ingestion_PL |
| Gold schema | gold |

