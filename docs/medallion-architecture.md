# BharatBazaar — Medallion Architecture

## 1. Overview

BharatBazaar follows the Medallion Architecture using Microsoft Fabric Lakehouse and Warehouse.

The architecture separates data processing into three layers:

- **Bronze:** Source data ingestion and profiling.
- **Silver:** Data cleansing, standardization and validation.
- **Gold:** Dimensional modelling and analytical data preparation.

## 2. Bronze Layer

**Platform:** Fabric Lakehouse — `BharatBazaarLH`

Source Parquet files are loaded from:

`Files/bharat_bazaar`

The Bronze layer preserves source-level data as Delta tables.

Key activities:
- Load source datasets.
- Inspect schemas and row counts.
- Profile nulls and duplicate records.
- Validate business keys and referential integrity.
- Identify invalid values and data-quality issues.

## 3. Silver Layer

Silver transforms Bronze data into standardized, validated datasets.

Key activities:
- Select latest-state records for mutable entities.
- Standardize data types and attributes.
- Correct supported quantity and monetary anomalies.
- Remove duplicate order-line business keys.
- Validate relationships and business calculations.
- Preserve unresolved exceptions and quality flags.

Silver contains eight core business tables and four supporting tables.

Corrections are applied only when supported by evidence or documented rules.

## 4. Gold Layer

**Platform:** Fabric Warehouse — `BharatBazaarWH`

Gold organizes Silver data into dimensional structures.

**Dimensions**
- DimDate
- DimProduct
- DimStore
- DimWarehouse
- DimCustomer

**Facts**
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

## 5. Data Flow

```text
SQLite
  |
  v
Parquet Files
  |
  v
Fabric Lakehouse
  |
  v
Bronze Delta Tables
  |
  v
Silver Transformations
  |
  v
Silver Tables
  |
  v
Fabric Warehouse
  |
  v
Gold Facts, Dimensions and Views
  |
  v
Semantic Model
```

## 6. Design Principles

1. Preserve source data in Bronze.
2. Apply justified corrections in Silver.
3. Preserve unresolved exceptions instead of fabricating values.
4. Separate technical cleansing from business reporting decisions.
5. Use dimensional modelling in Gold.
6. Prevent fact-to-fact joins from multiplying analytical values.
7. Retain traceability to source business identifiers.

## 7. Status

The Bronze, Silver and Gold layers have been implemented in the BharatBazaar Fabric environment.

The Gold Warehouse contains five dimensions, four facts and seven analytical views.

