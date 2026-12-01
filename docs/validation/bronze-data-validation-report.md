# Bronze Layer — Data Profiling, Validation and Quality Assessment

## 1. Executive Summary

The Bronze layer is the first persistent data layer in the Bharat Bazaar data engineering platform. Its purpose is to retain source data in a queryable Delta Lake format while preserving the original records, historical versions, data-quality issues, and source-level inconsistencies.

Before applying transformations in the Silver layer, a comprehensive profiling and validation exercise was performed against the Bronze tables.

The validation process focused on understanding:

- Source table volumes and schema structures.
- Primary-key candidates and business-key uniqueness.
- Historical versions and repeated business identifiers.
- Referential integrity between related entities.
- Null, empty-string, and missing-value patterns.
- Date and timestamp ranges.
- Exact duplicate records.
- Numeric and monetary data validity.
- Order-line calculation consistency.
- Order-level reconciliation using the latest available records.
- Data-quality issues that would require explicit handling in Silver.

The objective was not to make the Bronze data clean. It was to understand the source data accurately and identify the transformations and quality rules required in subsequent layers.

### 1.1 Overall observations

The profiling exercise identified several important characteristics of the source data:

1. Multiple business entities contain historical versions rather than one row per business identifier.
2. Several business identifiers are repeated across records, which is consistent with the generated version-history model.
3. Exact duplicate rows were not detected in the seven principal business tables under the tested comparison criteria.
4. Referential integrity was generally strong across the tested relationships, with a small number of unmatched customer identifiers and substantial null foreign-key values.
5. Several columns contain missing, malformed, or non-numeric values.
6. Certain columns are represented as `NullType` in Spark, requiring explicit treatment during Silver transformations.
7. The order timestamp range crosses a UTC calendar boundary because the business reporting period is based on Indian Standard Time (IST).
8. Order-line calculations show a small number of discrepancies against the expected formula.
9. Latest-version order reconciliation requires selecting the most recent order and order-line records before comparing totals.
10. Some source-level figures differ from the counts observed in later processing stages. These differences must be interpreted using table grain, version history, filtering, and transformation logic.

The findings informed the Silver transformation strategy and the subsequent Gold dimensional model.

---

## 2. Validation Environment and Methodology

### 2.1 Data platform

The project uses Microsoft Fabric as its analytical data platform.

| Component | Name / implementation |
|---|---|
| Lakehouse | `BharatBazaarLH` |
| Bronze ingestion pipeline | `BharatBazaar_Ingestion_PL` |
| Storage format | Delta Lake |
| Source file format | Parquet |
| Processing engine | Apache Spark / PySpark |
| Validation approach | Spark SQL and PySpark DataFrame operations |

### 2.2 Bronze ingestion process

The final bulk-ingestion approach used Parquet files placed in the Lakehouse Files area.

The source files were stored under:

```text
Files/bharat_bazaar/
```

The Bronze loading notebook read each Parquet dataset and wrote it to a managed Delta table.

The loading pattern used:

```python
df = spark.read.parquet(source_path)

(
    df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(table_name)
)
```

This approach created the Bronze tables while retaining the source-level records.

The Bronze profiling notebook was executed after ingestion to inspect the resulting tables.

### 2.3 Validation principles

The profiling process followed these principles:

**Preserve source data:** Bronze was treated as a raw ingestion layer. Data-quality corrections were not applied during profiling.

**Separate business identifiers from physical row identifiers:** A repeated `order_id` does not automatically mean that a row is duplicated. Historical versions can legitimately share the same business identifier.

**Distinguish null records from orphan records:** A null foreign key and a non-null foreign key that does not match a parent record are different quality conditions.

**Validate at the correct grain:** Row counts, distinct business identifiers, and latest-version counts represent different measurements.

**Document limitations:** The profiling exercise covered selected columns, keys, relationships, and calculations. It should not be interpreted as an exhaustive validation of every column in every source table.

---

## 3. Source Dataset Overview

### 3.1 Source table inventory

The Bronze layer contains the following 14 tables:

| Table | Description |
|---|---|
| `orders` | Order records and order-state history |
| `order_lines` | Individual product lines belonging to orders |
| `customers` | Customer master data and historical versions |
| `products` | Product master data and historical versions |
| `stores` | Store master data |
| `inventory` | Inventory snapshots |
| `returns` | Return records and lifecycle history |
| `warehouses` | Warehouse master data |
| `_dirt_log` | Log of injected data-quality issues |
| `_drift_events` | Metadata describing simulated schema or data drift |
| `_meta` | Generator and dataset metadata |
| `_sim_events` | Simulation event information |
| `_truth_daily` | Daily reference values used for reconciliation |
| `sqlite_sequence` | SQLite internal sequence metadata |

### 3.2 Raw Bronze row counts

The following counts were recorded in the supplied profiling report.

| Table | Bronze rows |
|---|---:|
| orders | 2,917,377 |
| order_lines | 2,361,121 |
| customers | 176,996 |
| products | 370 |
| stores | 18 |
| inventory | 1,206,690 |
| returns | 417,392 |
| warehouses | 2 |
| `_dirt_log` | 32,838 |
| `_drift_events` | 4 |
| `_meta` | 9 |
| `_sim_events` | 2 |
| `_truth_daily` | 365 |
| `sqlite_sequence` | 8 |

The seven principal business tables are:

- `orders`
- `order_lines`
- `customers`
- `products`
- `stores`
- `inventory`
- `returns`

Their combined raw row count is **7,079,964**.

The remaining tables provide supporting metadata, data-quality logs, simulation information, or SQLite-specific metadata.

### 3.3 Understanding raw row counts

The row counts above represent records stored in the Bronze layer. They do not necessarily represent unique business entities.

For example:

- The `orders` table contains multiple records for the same `order_id`.
- The `customers` table contains multiple versions of some `customer_id` values.
- The `products` table contains historical versions of some products.
- The `returns` table contains lifecycle records for return identifiers.

Therefore, the raw row count must not be interpreted as the number of unique orders, customers, products, or returns.

The distinction between source rows and unique business entities is central to the subsequent transformation logic.

---

## 4. Schema Inspection

### 4.1 Objective

Schema inspection was performed to understand:

- Column names.
- Data types inferred or exposed by Spark.
- Differences between expected and actual column structures.
- Columns that require type standardization.
- Columns that may contain null-only or inconsistent values.

The notebook used Spark table descriptions to inspect the schema of each Bronze table.

Example:

```python
spark.sql(
    "DESCRIBE TABLE `orders`"
).show(truncate=False)
```

### 4.2 Why schema inspection matters

The source data was generated with intentional data-quality issues and simulated changes.

Consequently, the schema observed in Bronze must be treated as an input to validation rather than an unquestionable business contract.

Some columns may be represented as strings even when their logical meaning is numeric or temporal. Other columns may have no meaningful values and be inferred as `NullType`.

### 4.3 NullType columns

The profiling exercise identified the following columns as `NullType`:

| Table | Column |
|---|---|
| orders | `delivery_partner` |
| customers | `loyalty_tier` |

A Spark `NullType` column indicates that Spark has inferred a column without a concrete non-null data type.

These columns require explicit handling in Silver.

Possible approaches include:

- Casting to the intended business type when the source contract is known.
- Retaining a nullable column with an explicitly defined type.
- Dropping the column if it is confirmed to be irrelevant.
- Preserving it as a documented source-quality issue if its intended type cannot be established.

The correct choice depends on the intended business meaning. A null-only column should not be assigned an arbitrary type merely to eliminate a Spark schema issue.

---

## 5. Primary-Key and Business-Key Profiling

### 5.1 Objective

Key profiling was performed to identify candidate row identifiers and understand the uniqueness of business identifiers.

The validation examined:

- Total row count.
- Missing key values.
- Distinct key count.
- Repeated business identifiers.
- Maximum number of records associated with a business identifier.

### 5.2 Physical row identifier

The `row_id` field was inspected as a candidate physical record identifier.

The supplied validation report recorded that:

- `row_id` values were non-null in the tested tables.
- No duplicate `row_id` values were detected in the tested key checks.

This supports the use of `row_id` as a record-level identifier in the inspected datasets.

However, this does not establish that `row_id` is a business key. It identifies a physical record, while business identifiers identify logical entities.

### 5.3 Business identifier statistics

The following results were recorded:

| Entity | Total rows | Distinct business IDs |
|---|---:|---:|
| Orders | 2,917,377 | 1,191,671 |
| Customers | 176,996 | 97,178 |
| Products | 370 | 300 |
| Stores | 18 | 15 |
| Returns | 417,392 | 142,655 |

The difference between total rows and distinct business IDs indicates repeated business identifiers.

### 5.4 Repeated business identifiers

The profiling report recorded the following number of identifiers appearing more than once:

| Entity | Business IDs with multiple records |
|---|---:|
| Customers | 60,139 |
| Products | 54 |
| Stores | 3 |
| Returns | 142,187 |
| Orders | Repeated IDs detected; some had up to 6 records |

The `orders` table contained up to six records for a single `order_id`.

The `order_lines` table also showed multiple records associated with an order. The profiling exercise recorded up to ten rows per `order_id`.

### 5.5 Interpretation

Repeated business identifiers are not automatically duplicate records.

They can represent:

- Changes in an entity's attributes.
- Updates to an order's lifecycle status.
- Changes in customer segments.
- Product price or cost changes.
- Return lifecycle transitions.
- Multiple line items belonging to one order.

For example, an order may move through the following states:

```text
Placed
  |
  v
Packed
  |
  v
Shipped
  |
  v
Delivered
```

A source system that records each update as a new version can contain multiple rows for the same `order_id`.

Similarly, customer records can show changes in customer segment, while product records can show changes in price or cost.

The correct treatment depends on the entity's history model.

**Conclusion:** Business identifiers should not be indiscriminately deduplicated in Bronze. Silver must apply entity-specific rules to identify current records, preserve relevant history, and establish the appropriate grain for downstream facts and dimensions.

---

## 6. Referential Integrity Validation

### 6.1 Objective

Referential integrity validation was performed to identify whether child records reference valid parent records.

The checks used distinct key sets and Spark joins, including:

- Left-semi joins to identify matching keys.
- Left-anti joins to identify unmatched keys.

The validation covered the following relationships.

### 6.2 Relationships tested

| Child table | Child key | Parent table | Parent key |
|---|---|---|---|
| orders | `customer_id` | customers | `customer_id` |
| orders | `store_id` | stores | `store_id` |
| order_lines | `order_id` | orders | `order_id` |
| order_lines | `product_id` | products | `product_id` |
| returns | `order_id`, `line_no` | order_lines | `order_id`, `line_no` |
| inventory | `product_id` | products | `product_id` |
| stores | `warehouse_id` | warehouses | `warehouse_id` |

### 6.3 Validation results

| Relationship | Result |
|---|---|
| orders.customer_id → customers.customer_id | 9 unmatched non-null customer IDs; 1 null distinct key |
| orders.store_id → stores.store_id | Only a null distinct key was unmatched |
| order_lines.order_id → orders.order_id | 0 unmatched keys |
| order_lines.product_id → products.product_id | 0 unmatched keys |
| returns.(order_id, line_no) → order_lines.(order_id, line_no) | 0 unmatched composite keys |
| inventory.product_id → products.product_id | 0 unmatched keys |
| stores.warehouse_id → warehouses.warehouse_id | 0 unmatched keys |

### 6.4 Important distinction: null foreign keys versus orphan keys

The validation identified nine unmatched non-null customer identifiers.

These are different from null customer identifiers.

A null foreign key means that the relationship is missing from the source record.

An orphan key means that the source contains an identifier, but no matching parent record was found.

For example:

```text
orders.customer_id = NULL
```

represents a missing relationship.

Whereas:

```text
orders.customer_id = CUST_UNKNOWN
```

represents a non-null identifier that does not match the customer master table.

These conditions require different data-quality treatment.

### 6.5 Distinct-key checks versus row-level checks

The foreign-key validation used distinct key sets.

Therefore, the result of one unmatched null key does not mean only one source row has a null foreign key.

The separate null profiling recorded:

| Table | Column | Missing rows |
|---|---|---:|
| orders | customer_id | 212,526 |
| orders | store_id | 2,309,882 |

Many records can share the same null key value.

This explains why a distinct-key validation can report one null key while a row-level null profile reports hundreds of thousands or millions of affected records.

### 6.6 Referential integrity conclusion

Most of the tested relationships were valid.

The customer relationship requires special handling because of:

- Null customer identifiers.
- Nine unmatched non-null customer identifiers.

The large number of missing store identifiers also requires explicit treatment in Silver.

These records should not automatically be discarded. Their handling should depend on the downstream business rules and whether the records can contribute meaningfully to order, sales, or operational reporting.

---

## 7. Historical Version and Record Lifecycle Inspection

### 7.1 Objective

Repeated business identifiers were investigated further to determine whether they represented historical versions or accidental duplication.

The profiling notebook inspected selected records using:

- Business identifiers.
- `updated_at`.
- Record attributes.
- Status columns.
- Changes across successive versions.

### 7.2 Orders

The order history inspection showed examples of lifecycle progression, including:

```text
Placed → Packed → Shipped → Delivered
```

Repeated order records can represent changes in order status and other order attributes.

Some order identifiers appeared multiple times with up to six records.

This supports the interpretation that the table contains multiple versions of an order rather than one row per order.

### 7.3 Customers

Customer history inspection showed examples of segment changes, such as:

```text
New → Regular → Premium
```

The presence of multiple versions for the same customer indicates that customer attributes can change over time.

A current-state customer dimension should therefore use an explicit latest-record selection rule. If historical reporting is required, a historical dimension model may be appropriate.

### 7.4 Products

Product history inspection showed changes in attributes such as:

- Unit price.
- Unit cost.
- Product status.

This means that product attributes observed in an older record may not represent the current product state.

The Silver layer must establish which version is appropriate for current-state dimensions and which historical attributes need to be retained.

### 7.5 Returns

Return records showed lifecycle states such as:

```text
Requested → Approved → Refunded
```

A return identifier can therefore appear in multiple records as the return progresses through its lifecycle.

The `refund_amount` field was frequently missing in the raw table. This is consistent with the possibility that a refund amount is not yet available for every lifecycle state.

This interpretation should be validated against the business rules used in the Silver and Gold layers.

### 7.6 Latest-record selection

For latest-state analysis, the notebook used an ordering based on:

```python
Window.partitionBy("business_id").orderBy(
    F.col("updated_at").desc(),
    F.col("row_id").desc()
)
```

The `row_id` secondary sort provides a deterministic tie-breaker when multiple versions share the same `updated_at` timestamp.

This is important because timestamps alone may not uniquely order records.

The selected latest record is appropriate for current-state analysis, but it should not be used to erase the underlying history from Bronze.

---

## 8. Date and Timestamp Profiling

### 8.1 Objective

Date and timestamp profiling was performed to establish:

- Minimum and maximum dates.
- Business-period coverage.
- UTC timestamp boundaries.
- Whether source timestamps fall outside the intended reporting period.
- Whether master data predates the reporting period.
- Whether business dates and UTC dates need different interpretations.

### 8.2 Reporting period

The reference daily table and inventory snapshots covered:

| Field | Minimum | Maximum |
|---|---|---|
| `_truth_daily.business_date` | 2026-07-01 | 2027-06-30 |
| `inventory.snapshot_date` | 2026-07-01 | 2027-06-30 |

Both cover 365 business dates.

This represents the intended one-year business reporting period.

### 8.3 Order timestamp coverage

The `orders.order_ts` field had the following observed range:

| Metric | Value |
|---|---|
| Minimum timestamp | 2026-06-30T18:30:13Z |
| Maximum timestamp | 2027-06-30T18:27:08Z |
| Distinct UTC calendar dates | 366 |
| Rows with UTC date 2026-06-30 | 244 |
| Rows after 2027-06-30 UTC | 0 |

At first glance, the presence of 366 distinct UTC dates may appear inconsistent with a 365-day reporting period.

However, the business reporting period is based on IST.

### 8.4 UTC and IST boundary interpretation

IST is UTC+05:30.

Therefore:

```text
2026-07-01 00:00:00 IST
=
2026-06-30 18:30:00 UTC
```

The earliest order timestamp:

```text
2026-06-30T18:30:13Z
```

corresponds to a timestamp shortly after midnight on July 1 in IST.

Consequently, the UTC calendar date of June 30 does not mean that the order belongs to the previous business day.

The same principle applies to the end of the reporting period.

**Conclusion:** Business-date calculations must respect the intended IST reporting calendar. UTC calendar dates should not be used directly as a substitute for business dates.

### 8.5 Master data predating the reporting period

The profiling report also recorded older dates in master data.

Examples include:

| Entity | Observed date |
|---|---|
| Customers | Signup dates beginning 2024-07-01 |
| Customers | Creation timestamps beginning 2024-06-30T19:12:26Z |
| Products | Creation timestamps beginning 2023-10-09T18:30Z |

These dates are not necessarily anomalies.

Customers and products can exist before the reporting period begins. A one-year sales reporting window does not require all master data to have been created within that year.

### 8.6 Timestamp quality considerations

The profiling exercise also identified records where update timestamps can be later than creation timestamps.

That is expected for versioned entities.

For reliable historical selection, timestamp ordering must be applied consistently and supplemented by a deterministic tie-breaker where necessary.

---

## 9. Null and Empty-String Profiling

### 9.1 Objective

Null and empty-string profiling was performed to identify missing values in selected business tables.

The validation covered seven principal business tables and examined null counts and empty-string counts separately.

These conditions should not be treated as identical.

- `NULL` means the value is missing or unknown.
- An empty string (`''`) is a string value containing no characters.
- A whitespace-only string may also appear to be empty from a business perspective, even though it is not equal to `''`.

### 9.2 Observed null patterns

The supplied report recorded the following missing-value patterns.

| Table | Column | Missing rows |
|---|---|---:|
| orders | customer_id | 212,526 |
| orders | store_id | 2,309,882 |
| orders | shipped_ts | 1,177,239 |
| orders | delivered_ts | 1,746,172 |
| orders | order_total | 493 |
| customers | first_name | 217 |
| customers | last_name | 217 |
| customers | phone | 217 |
| customers | email | 10,556 |
| returns | reason_code | 4,172 |
| returns | refund_amount | 142,655 |

The profiling report did not identify missing values in the inspected columns of:

- `order_lines`
- `products`
- `stores`
- `inventory`

This statement applies only to the columns inspected by the supplied validation code. It does not establish that every column in those tables is complete.

### 9.3 Interpreting order timestamps

Missing `shipped_ts` and `delivered_ts` values should not automatically be considered invalid.

For example:

- An order that has not shipped may not have a shipping timestamp.
- An order that has not been delivered may not have a delivery timestamp.

These fields are lifecycle-dependent.

Their validity must be assessed alongside order status.

### 9.4 Missing customer attributes

The customer table contained missing values in:

- `first_name`
- `last_name`
- `phone`
- `email`

The email field had the highest reported missing count among these attributes.

The correct treatment depends on whether the field is mandatory for a downstream process.

Missing contact details should not automatically cause a customer record to be discarded.

### 9.5 Missing return attributes

The return table contained:

- 4,172 missing `reason_code` values.
- 142,655 missing `refund_amount` values.

Because returns have lifecycle records, the missing refund amount may be related to the stage of the return.

A requested return may not yet have an approved or completed refund.

The Silver layer should evaluate refund amounts in the context of return status rather than treating every null as an unconditional data-quality failure.

### 9.6 NullType columns

The following columns were identified as NullType:

- `orders.delivery_partner`
- `customers.loyalty_tier`

They require explicit schema handling in Silver.

### 9.7 Empty-string considerations

Null profiling and empty-string profiling were performed separately.

This distinction is important for string fields such as:

- Names.
- Email addresses.
- Phone numbers.
- Reason codes.
- Status and descriptive attributes.

An empty string should not silently be interpreted as a valid populated value.

Where required, Silver can standardize empty and whitespace-only strings into nulls after the business rules are established.

---

## 10. Exact Duplicate Record Detection

### 10.1 Objective

Exact duplicate detection was performed to identify records whose values were identical across the compared columns.

The validation was performed on the seven principal business tables.

NullType columns were excluded from the comparison because they do not provide meaningful value distinctions in the inspected Spark schemas.

### 10.2 Results

The supplied report recorded zero exact duplicate rows in all seven tested business tables.

| Table | Exact duplicate rows detected |
|---|---:|
| orders | 0 |
| order_lines | 0 |
| customers | 0 |
| products | 0 |
| stores | 0 |
| inventory | 0 |
| returns | 0 |

### 10.3 Exact duplicates versus repeated business identifiers

The result does not mean that business identifiers are unique.

For example, the `orders` table contains 2,917,377 rows and 1,191,671 distinct `order_id` values.

Those records can differ in:

- Status.
- Updated timestamp.
- Other order attributes.
- Physical row identifier.

They are not exact duplicates simply because they share an `order_id`.

### 10.4 Conclusion

No exact duplicate rows were detected under the tested comparison criteria.

Repeated business identifiers remain a separate characteristic of the source data and must be handled through version-history and business-grain rules.

---

## 11. Numeric and Monetary Data Validation

### 11.1 Objective

Numeric validation was performed to identify:

- Non-numeric values in expected numeric columns.
- Negative values.
- Missing numeric values.
- Values that require type standardization.
- Potentially invalid business measurements.

The validation examined selected columns from orders, order lines, products, inventory, and returns.

### 11.2 Columns inspected

| Table | Columns |
|---|---|
| orders | discount_total, order_total, shipping_fee |
| order_lines | quantity, unit_price, line_total |
| products | unit_price, unit_cost |
| inventory | quantity_on_hand |
| returns | refund_amount |

The exact inventory quantity column should be confirmed against the actual table schema before this report is treated as the final inventory validation record.

### 11.3 Numeric validation findings

| Table | Column | Finding |
|---|---|---|
| orders | order_total | 472 non-numeric values |
| orders | order_total | 493 missing values |
| order_lines | quantity | 1,179 negative values |
| returns | refund_amount | 142,655 missing values |

The supplied report did not record other issues in the inspected numeric fields.

### 11.4 Invalid order totals

The `orders.order_total` column contained:

- 472 non-numeric values.
- 493 missing values.

These values cannot be treated as valid numeric order totals without explicit handling.

Possible Silver-layer actions include:

1. Standardize the column to a numeric type.
2. Identify values that fail conversion.
3. Preserve the original source value where auditability is required.
4. Create a validity indicator or quarantine records that cannot be interpreted.
5. Exclude invalid totals from revenue calculations where the business rule requires a valid amount.

A malformed value should not be silently converted into zero. Zero is a valid numeric amount and has a different business meaning from an unknown or invalid amount.

### 11.5 Negative order-line quantities

The profiling identified 1,179 negative quantities.

Negative quantities can represent:

- Invalid source records.
- Reversal transactions.
- Returns or adjustment records.
- Intentionally injected data-quality issues.

The correct interpretation must be established from the source-generation logic and the business rules.

Negative quantities should not be removed without first determining whether they represent legitimate business events.

### 11.6 Missing refund amounts

The 142,655 missing refund amounts should be evaluated with the return lifecycle.

A missing refund amount in a requested or pending return may be expected.

A missing refund amount in a completed and refunded return would require further investigation.

### 11.7 Numeric type standardization

The Silver layer should establish explicit data types for monetary and quantity fields.

This prevents implicit casting from producing inconsistent calculations across later transformations.

---

## 12. Order-Line Calculation Validation

### 12.1 Objective

The order-line validation examined whether the stored `line_total` values were consistent with the expected line-level calculation.

The expected formula was:

```text
Expected Line Total =
    Quantity × Unit Price - Line Discount
```

### 12.2 Validation scope

The supplied profiling report recorded:

| Metric | Value |
|---|---:|
| Order-line records checked | 2,361,121 |
| Calculation mismatches | 1,886 |
| Missing numeric values in the tested calculation | 0 |

### 12.3 Calculation logic

The expected calculation can be represented as:

```python
expected_line_total = (
    quantity * unit_price
) - line_discount
```

The calculated result was compared with the stored `line_total` using a tolerance to account for decimal precision and rounding.

### 12.4 Tolerance discrepancy requiring correction

There is an inconsistency between the supplied validation code and the narrative report:

- The code uses a mismatch tolerance of `0.02`.
- The report narrative describes a tolerance of `0.2`.

These are different validation thresholds.

The final published report should use the tolerance that was actually executed in the notebook.

Until the executed notebook output is confirmed, the mismatch count of 1,886 should be retained as a reported result, with the tolerance discrepancy explicitly noted.

### 12.5 Interpretation

The presence of 1,886 mismatches indicates that a small subset of order-line records did not satisfy the tested calculation rule.

The source may contain intentional dirty values or other inconsistencies.

The mismatch records should be investigated before any correction is applied.

The original source values should remain available in Bronze.

---

## 13. Latest-Version Order Reconciliation

### 13.1 Objective

The order-level reconciliation examined whether the latest order records could be reconciled against the latest available order-line records.

This is different from simply comparing every order row against every order-line row.

Because both tables contain multiple versions, reconciliation must first establish the appropriate record grain.

### 13.2 Latest order selection

The notebook selected the latest order record for each `order_id`.

The ordering used:

```python
Window.partitionBy("order_id").orderBy(
    F.col("updated_at").desc(),
    F.col("row_id").desc()
)
```

The record with the highest ordering position was treated as the latest version.

### 13.3 Latest order-line selection

The notebook selected the latest order-line record for each composite key:

```text
(order_id, line_no)
```

This is important because one order can contain multiple product lines.

Selecting only one record per `order_id` would incorrectly discard other line items.

The latest line records were then aggregated to calculate order-level line totals.

### 13.4 Reconciliation approaches tested

The supplied notebook tested multiple order-total calculation approaches.

These included:

**Approach A:**

```text
Sum of latest line totals
- Order discount
+ Shipping fee
```

**Approach B:**

```text
Sum of latest line totals
```

**Approach C:**

```text
Sum of latest line totals
+ Shipping fee
```

The purpose was to identify which calculation most closely matched the stored order totals.

### 13.5 Reported reconciliation result

The supplied report states that the calculation using:

```text
Sum of latest line totals + Shipping fee
```

produced zero mismatches among the valid numeric order totals included in the final comparison.

The report also records 392 latest order records with missing order totals.

These are the reported results of the supplied reconciliation exercise.

### 13.6 Important business-rule consideration: discounts

The project business rule states that:

**`FactSales.LineTotal` already includes line discounts.**

Therefore, subtracting a line discount again during downstream reconciliation would double-count the discount.

This distinction matters when comparing:

- Stored line totals.
- Order-level discount fields.
- Shipping fees.
- Final order totals.

The correct reconciliation formula must reflect whether discounts have already been incorporated into the line totals.

### 13.7 Why 493 missing values and 392 missing latest totals differ

The numeric profiling reported 493 missing `order_total` values in the raw orders table.

The latest-version reconciliation reported 392 missing order totals after selecting one latest record per `order_id`.

These measurements are not necessarily contradictory.

The first counts missing values across all raw order records.

The second counts missing values after reducing the data to one selected record per business order.

Historical versions can contain missing values even when a later version has a populated total.

Conversely, a latest version can remain incomplete even if an earlier version contains a value.

The two figures must therefore be described using their respective grains.

### 13.8 Reconciliation limitation

A zero-mismatch result applies only to the valid numeric records and the exact selection and calculation rules used in the supplied notebook.

It does not prove that every raw order record is valid.

It also does not independently prove that the formula is universally correct for every order type.

The result should be interpreted alongside the business rules and the treatment of invalid or missing values.

---

## 14. Data-Quality Findings and Required Silver-Layer Treatment

The Bronze profiling results identify several categories of data-quality work.

| Quality area | Bronze observation | Silver-layer consideration |
|---|---|---|
| Historical versions | Repeated business identifiers | Apply entity-specific latest-record or history logic |
| Null foreign keys | Missing customer and store identifiers | Preserve, classify, or exclude according to business rules |
| Orphan customer keys | 9 unmatched non-null customer IDs | Investigate and handle unresolved relationships |
| NullType columns | `delivery_partner`, `loyalty_tier` | Explicitly define or remove unsupported schema fields |
| Invalid monetary values | Non-numeric order totals | Standardize numeric types and isolate invalid values |
| Missing order totals | Raw and latest-version missing values | Exclude from valid revenue where required |
| Negative quantities | 1,179 records | Determine whether reversals or invalid records |
| Missing refund amounts | 142,655 rows | Interpret with return lifecycle status |
| Empty strings | Present as a separate profiling category | Normalize where business rules require |
| Timestamp boundaries | UTC dates cross the IST business-date boundary | Derive reporting dates using IST |
| Order-line mismatches | 1,886 reported mismatches | Investigate and apply approved calculation rules |
| Schema drift | Simulated metadata and inconsistent source types | Establish explicit Silver schemas |

### 14.1 Preserve versus reject

Not every source-quality issue requires deleting a record.

The Silver layer should distinguish between:

- Records that can be standardized safely.
- Records that need business-rule interpretation.
- Records that can be retained but excluded from particular calculations.
- Records that cannot be reliably interpreted and should be quarantined.
- Records that represent legitimate business events rather than errors.

For example, a missing delivery timestamp on an order that has not been delivered is not equivalent to a malformed order total.

Likewise, a negative quantity may represent a reversal rather than a corrupt transaction.

### 14.2 Revenue eligibility

Invalid or missing order totals should not be treated as valid revenue.

The project also records a separate business rule that 583 missing or invalid order totals were excluded from valid revenue in a later processing stage.

That figure must not be equated directly with the 493 raw missing values or the 392 missing latest-version totals.

They represent potentially different populations and processing grains.

The final Silver and Gold documentation should identify the exact filters and counts used to produce the revenue-eligible dataset.

---

## 15. Validation Limitations and Interpretation Notes

The profiling notebook provides a substantial assessment of the Bronze layer, but its results have defined boundaries.

### 15.1 Selected-column coverage

The validation examined selected columns from the business tables.

It did not exhaustively validate every field in every table.

Therefore, a statement such as "no missing values were found in products" should be understood as applying to the columns inspected by the notebook, not every possible product attribute.

### 15.2 Key-level validation

Some referential integrity checks operated on distinct keys.

Their results represent the number of distinct matching or unmatched key combinations, not the number of affected source rows.

Row-level null counts must be interpreted separately.

### 15.3 Historical versions

Repeated business identifiers were observed and investigated.

The profiling examples demonstrate version-history behaviour, but they do not prove that every repeated identifier follows the same lifecycle pattern.

### 15.4 Exact duplicates

The zero-duplicate result applies to the columns included in the duplicate comparison.

NullType columns were excluded.

This should not be interpreted as proof that the source has no logical duplication or repeated business events.

### 15.5 Calculation tolerance

The line-total validation code and report narrative contain different tolerance values.

The executed code must be treated as the authoritative definition of the test.

### 15.6 Reconciliation formula

The reported zero-mismatch result applies to the tested latest-version records and the formula used in the notebook.

The discount treatment must remain consistent with the rule that `FactSales.LineTotal` already includes line discounts.

### 15.7 Dataset-version differences

Some row counts in the Bronze profiling report differ from counts recorded in later project stages.

These may reflect:

- Raw versus deduplicated data.
- Different entity grains.
- Historical versions versus latest records.
- Filtering of invalid records.
- Different notebook executions or dataset versions.
- Transformation-specific exclusions.

The numbers should not be combined until their exact source, layer, and grain are established.

---

## 16. Count Reconciliation: Bronze and Downstream Layers

A key documentation requirement is to distinguish raw Bronze counts from downstream counts.

The project has recorded the following figures in different stages:

| Table / entity | Bronze profiling report | Later project record |
|---|---:|---:|
| orders | 2,917,377 | 1,191,671 |
| order_lines | 2,361,121 | 2,356,409 |
| customers | 176,996 | 97,178 |
| products | 370 | 300 |
| stores | 18 | 15 |
| returns | 417,392 | 417,392 |
| inventory | 1,206,690 | 1,206,690 |
| warehouses | 2 | 2 |

### 16.1 Interpretation

The orders, customers, products, and stores figures show clear differences between raw rows and later entity counts.

For example:

- 2,917,377 raw order rows correspond to 1,191,671 distinct order identifiers.
- 176,996 customer rows correspond to 97,178 distinct customer identifiers.
- 370 product rows correspond to 300 distinct product identifiers.
- 18 store rows correspond to 15 distinct store identifiers.

These differences are consistent with historical versions and the use of distinct business entities in later processing.

### 16.2 Order-line count discrepancy

The order-line count differs:

- Bronze profiling report: 2,361,121.
- Later project record: 2,356,409.

The difference is 4,712 rows.

This cannot be explained merely by the repeated `order_id` values because order lines have a separate composite grain.

The Silver transformation logic and the actual execution output must be checked to determine whether these rows were:

- Excluded by a quality rule.
- Removed by a deduplication rule.
- Filtered because of invalid parent or product relationships.
- Excluded for another reason.
- Produced by a different dataset execution.

Until that is verified, the two counts should remain separately labelled.

### 16.3 Return records

The returns table contains 417,392 raw lifecycle rows and 142,655 distinct return identifiers.

Later Gold records also contain 417,392 rows in `FactReturns`, while return-analysis views contain 142,655 rows.

This suggests that the fact table and the analysis views operate at different grains:

- `FactReturns` retains lifecycle-level records.
- The return-analysis views represent distinct return-level results.

The actual SQL view definitions should be used to confirm the precise grain.

### 16.4 Required documentation rule

Every reported row count should identify:

1. The layer.
2. The table.
3. The execution or dataset version, where relevant.
4. The grain.
5. Any filtering or deduplication applied.

A row count without these details is insufficient for reliable reconciliation.

---

## 17. Additional Validation Considerations

The supplied notebook already performs a broad set of checks. The following are useful additional validations to consider when extending the project.

These are proposed validation areas, not results that should be presented as already executed.

### 17.1 Uniqueness validation after Silver transformations

For each dimension or current-state entity table, verify the intended business key is unique.

Examples:

- `DimCustomer.customer_id`
- `DimProduct.product_id`
- `DimStore.store_id`
- `DimWarehouse.warehouse_id`
- `DimDate.DateKey`

For fact tables, validate the intended grain rather than assuming that one business identifier must be unique.

### 17.2 Composite-key uniqueness for order lines

Validate the intended line grain:

```text
(order_id, line_no)
```

Check:

- Null components.
- Duplicate composite keys.
- Multiple versions per composite key.
- Uniqueness after latest-version selection.

### 17.3 Timestamp ordering

For versioned entities, check whether:

```text
updated_at >= created_at
```

Investigate records where this condition fails.

Also validate:

- Null timestamps.
- Unparseable timestamps.
- Multiple records sharing the same update timestamp.
- Whether the `row_id` tie-breaker is consistently available.

### 17.4 Lifecycle consistency

Validate combinations of status and timestamp fields.

Examples:

| Entity | Potential rule |
|---|---|
| Orders | Shipped orders should have a valid shipped timestamp |
| Orders | Delivered orders should have a valid delivered timestamp |
| Returns | Refunded records should have an appropriate refund amount |
| Returns | Requested records may legitimately lack a refund amount |

These are proposed rules and should be confirmed against the generator and business requirements before being enforced.

### 17.5 Monetary range validation

In addition to numeric casting, validate:

- Negative monetary values.
- Unexpectedly large values.
- Decimal precision.
- Currency assumptions.
- Whether totals reconcile across the relevant transaction grain.

Thresholds must be based on business rules rather than arbitrary limits.

### 17.6 Inventory validation

Potential checks include:

- Negative on-hand quantity.
- Missing product or warehouse references.
- Duplicate product/warehouse/date combinations.
- Snapshot-date coverage.
- Unexpected inventory changes.
- Reconciliation with the daily truth dataset, where applicable.

The exact inventory grain must be taken from the source schema and transformation logic.

### 17.7 Date dimension coverage

Validate that the date dimension covers every required business date in the reporting period.

Check:

- Missing dates.
- Duplicate dates.
- Date-key uniqueness.
- Correct IST business-date derivation.
- Consistency between business dates and fact-table date keys.

### 17.8 Source-to-Bronze reconciliation

For each source Parquet dataset, compare:

- Source row count.
- Parquet metadata row count.
- Bronze Delta table row count.

This establishes ingestion completeness at the row-count level.

Row-count agreement alone does not prove value-level fidelity. A stronger check can compare schema, null patterns, key counts, and selected aggregates.

### 17.9 Bronze-to-Silver reconciliation

For each transformation, document:

```text
Bronze input rows
    |
    v
Rows retained
    |
    v
Rows standardized
    |
    v
Rows deduplicated or version-selected
    |
    v
Rows rejected or quarantined
    |
    v
Silver output rows
```

Each reduction should be explained by a transformation rule.

### 17.10 Data-quality monitoring

The profiling results can be converted into repeatable quality checks.

Examples include:

- Null-rate thresholds.
- Orphan-key thresholds.
- Duplicate-key checks.
- Invalid numeric conversion counts.
- Date-range checks.
- Reconciliation mismatch counts.
- Unexpected schema changes.

These checks can be run after future ingestion executions to detect changes in source quality.

---

## 18. Impact on the Medallion Architecture

### 18.1 Bronze layer

The Bronze layer retains source records and provides the foundation for profiling.

Its responsibilities include:

- Ingesting source data.
- Preserving raw records.
- Retaining historical versions.
- Making source data available for validation.
- Supporting reproducibility and traceability.

It should not silently remove records simply because they contain missing or malformed values.

### 18.2 Silver layer

The profiling results establish the need for controlled standardization and transformation.

Silver is responsible for:

- Explicit data types.
- Timestamp standardization.
- IST business-date derivation where required.
- Handling null and empty-string values.
- Resolving or classifying invalid records.
- Applying entity-specific latest-version logic.
- Establishing fact and dimension grains.
- Handling unresolved relationships.
- Applying approved business rules.
- Maintaining consistent data quality.

The exact treatment must be traceable to the profiling findings and transformation logic.

### 18.3 Gold layer

The Gold layer uses the standardized data to provide business-oriented fact tables, dimensions, and analytical views.

The downstream model includes:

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

The profiling work supports the decisions required to establish these structures, especially the distinction between historical source records and the intended analytical grain.

---

## 19. Key Conclusions

The Bronze profiling and validation exercise established an understanding of the source data before applying Silver transformations.

The most important conclusions are:

1. **The source contains historical versions.** Repeated business identifiers are a structural characteristic of the generated dataset and must not be treated as automatic duplicates.

2. **Physical and business keys serve different purposes.** A record identifier such as `row_id` should not be confused with a business identifier such as `order_id`.

3. **Most tested relationships are valid.** The customer relationship requires investigation because of nine unmatched non-null identifiers, while missing foreign keys must be handled separately.

4. **The source contains intentional and operational data-quality issues.** These include malformed order totals, missing attributes, negative quantities, and NullType columns.

5. **Exact duplicate detection returned zero duplicates in the seven tested business tables.** This does not eliminate repeated business identifiers or historical versions.

6. **Business dates must be interpreted in IST.** UTC timestamps near midnight can belong to the previous UTC calendar date while belonging to the intended IST business date.

7. **Order-line and order-level reconciliation must use the correct grain.** Latest order versions and latest order-line versions must be selected independently before aggregation.

8. **Discount treatment must be consistent.** Since `FactSales.LineTotal` already includes line discounts, downstream calculations must not subtract those discounts again.

9. **Counts must be reported with their grain and processing stage.** Raw Bronze rows, distinct business identifiers, latest records, and Gold fact rows are different measurements.

10. **Profiling findings should drive explicit Silver rules.** Every significant filtering, standardization, deduplication, or quarantine decision should be explainable.

The Bronze layer therefore serves not simply as a landing area, but as the evidence base for understanding source behaviour and designing reliable downstream transformations.

---

## 20. Validation Status and Outstanding Reconciliation Items

The following items should be resolved before treating this report as a fully reconciled, final validation record.

| Item | Current status | Required action |
|---|---|---|
| Bronze source row counts | Reported | Retain as profiling-run results |
| Business-key counts | Reported | Preserve distinction from raw rows |
| Referential integrity | Reported | Retain distinct-key interpretation |
| Null and empty-string profiling | Reported | Confirm inspected-column coverage |
| Exact duplicate detection | Reported | Retain comparison-scope limitation |
| Numeric validation | Reported | Confirm actual executed output |
| Inventory quantity column | Needs confirmation | Verify actual schema and tested column |
| Line-total tolerance | Inconsistent | Confirm whether `0.02` or `0.2` was executed |
| Latest order reconciliation | Reported | Confirm executed formula and valid-record filters |
| Missing order totals | Different grains | Preserve raw and latest-version counts separately |
| Order-line count | Unreconciled | Investigate 4,712-row difference |
| Later revenue exclusion count | Unreconciled | Trace the 583 records to the exact Silver/Gold rule |
| Source-to-Parquet validation | Reported elsewhere | Retain actual verification output if available |
| Bronze-to-Silver counts | Partially reconciled | Document each transformation's row-count impact |

**Final assessment:** The profiling exercise provides a strong foundation for the Bronze-to-Silver transition. The remaining count and tolerance discrepancies should be resolved using the executed notebook outputs and transformation code, not by assuming that one reported number is correct.