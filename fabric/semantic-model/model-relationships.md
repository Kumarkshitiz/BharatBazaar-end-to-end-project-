# BharatBazaar — Semantic Model Relationships

## 1. Overview

The BharatBazaar semantic model connects five dimension tables with four fact tables.

The model follows a dimensional/star-schema design.

- Dimensions provide descriptive business context.
- Facts contain measurable business events and snapshots.
- Relationships use one-to-many cardinality.
- Cross-filter direction is single.
- No direct fact-to-fact relationships are implemented.

## 2. Tables

### Dimension tables

| Dimension | Purpose |
|---|---|
| DimDate | Calendar and reporting date attributes |
| DimProduct | Product attributes |
| DimStore | Store attributes |
| DimWarehouse | Warehouse attributes |
| DimCustomer | Customer attributes |

### Fact tables

| Fact | Purpose |
|---|---|
| FactOrders | Order-level records |
| FactSales | Sales at order-line grain |
| FactReturns | Return lifecycle records |
| FactInventorySnapshot | Inventory snapshot records |

## 3. Relationship inventory

The semantic model contains 15 relationships.

| No. | One-side table | Many-side table | Cardinality | Filter direction |
|---:|---|---|---|---|
| 1 | DimDate | FactOrders | 1:* | Single |
| 2 | DimDate | FactSales | 1:* | Single |
| 3 | DimDate | FactReturns | 1:* | Single |
| 4 | DimDate | FactInventorySnapshot | 1:* | Single |
| 5 | DimProduct | FactSales | 1:* | Single |
| 6 | DimProduct | FactReturns | 1:* | Single |
| 7 | DimProduct | FactInventorySnapshot | 1:* | Single |
| 8 | DimStore | FactOrders | 1:* | Single |
| 9 | DimStore | FactSales | 1:* | Single |
| 10 | DimStore | FactReturns | 1:* | Single |
| 11 | DimStore | FactInventorySnapshot | 1:* | Single |
| 12 | DimCustomer | FactOrders | 1:* | Single |
| 13 | DimCustomer | FactSales | 1:* | Single |
| 14 | DimCustomer | FactReturns | 1:* | Single |
| 15 | DimWarehouse | FactInventorySnapshot | 1:* | Single |

## 4. Modelling principles

1. Dimension tables filter their related fact tables.
2. Fact tables are not directly connected to one another.
3. Single-direction filtering avoids unnecessary ambiguous filter paths.
4. Dimension-side keys should be unique.
5. Fact-side foreign keys may repeat because facts contain multiple business records.
6. Unmatched source references must be handled according to the documented Silver and Gold business rules.
