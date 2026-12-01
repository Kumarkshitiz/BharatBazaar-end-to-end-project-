
# Bharat Bazaar — Silver Layer Consolidated Project Report

**Project record · 23 October 2026 · Based on our recorded investigations and findings**

> **Status: TECHNICAL VALIDATION SUBSTANTIALLY COMPLETE; BUSINESS SIGN-OFF PENDING**

## 1. Objective and scope

The purpose of the Silver layer was to transform Bronze retail data into structured, typed, and analytically usable Delta tables while maintaining traceability to the source.

Our approach was not to make every null disappear or force every record to look clean. We distinguished between:

- **Correctable data-quality issues** where evidence justified a repair.
- **Recoverable missing values** where source history supplied a reliable value.
- **Source exceptions** that could be identified but not safely corrected.
- **Business-rule questions** that technical validation alone could not resolve.

The governing principle was: **correct what we can justify, preserve what we cannot, and document the difference.**

## 2. Silver architecture and tables

The transformation notebook creates 12 Silver tables.

| Silver table | Purpose | Recorded row count |
|---|---|---:|
| `silver.orders` | Latest order-header records | 1,191,671 |
| `silver.order_lines` | Order items at `(order_id, line_no)` grain | 2,356,409 |
| `silver.customers` | Latest customer records | 97,178 |
| `silver.products` | Latest product records | 300 |
| `silver.stores` | Latest store records | 15 |
| `silver.warehouses` | Latest warehouse records | 2 |
| `silver.inventory` | Inventory snapshots by location, product and date | 1,206,690 |
| `silver.returns` | Return lifecycle records | 417,392 |
| `silver.dirt_log` | Source data-quality issue log | Retained |
| `silver.drift_events` | Source drift/event information | Retained |
| `silver.sim_events` | Source simulation/event information | Retained |
| `silver.truth_daily` | Daily reference/truth data | Retained |

The source contains historical versions of records. For snapshot-style entities, we used `updated_at` and `row_id` to select the latest version. Returns are different: multiple rows for one `return_id` can represent legitimate lifecycle transitions, so we retained that history rather than treating it as accidental duplication.

## 3. Order lines: repairs and reconciliation

Order lines received some of the most extensive corrective work.

| Finding | Count | Treatment |
|---|---:|---|
| Negative quantities | 1,179 | Corrected to positive magnitude, with dirt-log evidence |
| Zero quantities | 707 | Inferred from line amount, discount and unit price where the arithmetic supported it |
| Line-total mismatches | 1,886 | Repaired and reconciled |
| Duplicate line keys | 4,712 | Confirmed duplicate business rows and deduplicated |

The financial relationship used was:

\[
\text{line total} =
(\text{quantity}\times\text{unit price})-\text{line discount}
\]

For zero quantities, the inference was based on:

\[
\text{quantity} =
\frac{\text{line total}+\text{line discount}}{\text{unit price}}
\]

This was an evidence-based calculation, not a blanket replacement with quantity one.

For duplicate rows, the business attributes were compared. The duplicate records differed by `row_id` rather than by their substantive order-line values, so one row per `(order_id, line_no)` was retained, choosing the lowest `row_id`.

**Recorded final result:**

- 2,356,409 rows.
- No duplicate business keys.
- No remaining negative or zero quantities.
- No remaining line-total mismatches.
- Zero unmatched order references.
- Zero unmatched product references.

Returns also had zero unmatched references to order lines using `(order_id, line_no)`.

## 4. Customers: recovery, normalization and preserved nulls

The customer table contains 97,178 records with unique customer IDs.

### Recoverable fields

Missing first names, last names and phone values were investigated against historical customer records. There were 213 missing values in each of these fields, and historical nonblank values were used where available.

### Email handling

The investigation found:

- 5,226 customers had no nonblank email in their available history. Their email values remain null.
- Of 1,350 customers with nonblank email history, 1,338 had one distinct email value.
- Twelve had two variants involving `#` and `@`.
- Targeted corrections used the available evidence to normalize the affected addresses.

The final recorded checks found no remaining hash separators or basic email-format failures.

**Interpretation:** syntactic validity does not prove that an email address exists or is deliverable. We also did not invent emails for customers whose history contained none.

### City normalization

The city-format issue log contained 2,588 rows across 2,564 customer keys. It included inconsistent spellings or casing and whitespace.

We standardized the identified known city variants and trimmed affected values. The final recorded checks showed no remaining affected whitespace or noncanonical values among the known city names.

### Segment normalization

The segment issue log contained 1,736 rows across 1,727 keys. Known segment categories were standardized to lowercase.

Final distribution:

| Segment | Customers |
|---|---:|
| `new` | 15,702 |
| `premium` | 41,690 |
| `regular` | 39,786 |

These changes standardized known categories without claiming that every underlying customer attribute was independently verified.

## 5. Products: schema quality and commercial exception

The product table contains 300 records, with 300 distinct product IDs and 300 distinct SKUs.

Recorded checks found:

- No blank product IDs or SKUs.
- No nulls in the observed product schema.
- Positive unit prices.
- No negative unit costs.
- No invalid `is_active` values.
- No records where `created_at` was later than `updated_at`.

Product `P0163` had trailing whitespace in its name. It was corrected in Silver to `StitchCraft Party Frock`.

### P0094: price below cost

One issue was deliberately not changed:

| Field | Value |
|---|---:|
| Product | P0094 — NovaTech Portable Speaker |
| Unit price | ₹11,609.00 |
| Unit cost | ₹11,970.71 |
| Difference | −₹361.71 per unit |

Bronze history showed an earlier price of ₹13,659 and a later price of ₹11,609. That supports the conclusion that the price changed, but it does not establish whether the lower price represents a promotion, a loss-leading strategy, a cost-timing difference or an error.

**Disposition:** preserve the source values and request a business decision rather than silently modifying the price or cost.

## 6. Inventory: grain, quantities and relationships

The inventory table contains 1,206,690 rows.

We validated the intended business grain:

`(location_type, location_id, product_id, snapshot_date)`

The recorded results showed:

- All 1,206,690 grain combinations were distinct.
- No negative on-hand quantities.
- No negative reserved quantities.
- No records where reserved quantity exceeded on-hand quantity.
- No unmatched product, store or warehouse references.
- No reported created/updated or created/snapshot-date chronology violations.

The snapshot dates range from 1 July 2026 through 30 June 2027.

One pattern remains a business question: **all 987,690 store inventory rows have reserved quantity zero.** We have not changed these values because the evidence does not prove that they are wrong. The business owner needs to confirm whether reservations apply only to warehouses or whether the source model does not populate store reservations.

## 7. Stores and warehouses

### Stores

The Silver store table contains 15 unique, nonblank store IDs. Recorded checks found no null columns or blank/outer-whitespace text values.

| Attribute | Distribution |
|---|---|
| Region | East 1, North 5, South 4, West 5 |
| Store type | High-street 6, mall 6, outlet 3 |
| Warehouse assignment | W1: 9 stores; W2: 6 stores |

### Warehouses

The warehouse table contains two distinct records:

- **W1:** Bhiwandi Distribution Centre, Maharashtra, West.
- **W2:** Gurugram Distribution Centre, Haryana, North.

Both have an `opened_date` of 1 April 2018. All 15 store warehouse references matched a warehouse, and neither warehouse was left without an assigned store.

### Timezone interpretation

A comparison initially made `opened_date` appear earlier than `created_at` for all 15 stores. The timestamps were at 18:30 UTC, corresponding to midnight on the following calendar date in India.

This is a timezone-representation issue, not evidence that the stores were created after opening. The lesson is to define timestamp semantics and the reporting timezone before comparing timestamps to date-only business fields.

## 8. Returns: lifecycle history and unresolved reasons

The returns table contains 417,392 rows and 142,655 distinct return IDs.

Return IDs can have one, two or three status snapshots:

| Number of distinct status snapshots | Return IDs |
|---|---:|
| 1 | 468 |
| 2 | 9,637 |
| 3 | 132,550 |

These are lifecycle records, not automatically duplicate returns.

Recorded validation found:

- No duplicate return/status snapshots.
- Consistent order, line, product, quantity and return timestamp within each return ID.
- No null, zero or negative return quantities.
- Statuses restricted to `approved`, `refunded`, `rejected` and `requested`.
- No negative refund amounts.
- Rejected returns had zero refund amounts.
- No recorded lifecycle chronology violations.
- No unmatched return-to-order-line references.

### Refund amount handling

The `is_missing_refund_amount` flag was retained and reconciled with null refund amounts. The missing-refund count of 142,655 refers to the relevant rows/snapshots in the recorded analysis; it should not be interpreted as 142,655 distinct unresolved return IDs across every lifecycle stage.

### Missing return reasons

There are 4,172 Silver rows across 1,425 return IDs with null `reason_code`.

We compared them with both the dirt log and Bronze history:

- All 1,425 IDs matched the relevant dirt-log issue keys.
- Bronze history contained the corresponding records.
- No nonblank reason was found for any of these IDs.

**Disposition:** preserve the null reasons. We had no evidence that justified inventing a reason.

## 9. Orders: reconciliation and source exceptions

The latest-state Silver orders table contains 1,191,671 records with unique, non-null `order_id` values.

### Missing and invalid totals

A total of 583 orders have missing or invalid `order_total` values:

| Exception | Count |
|---|---:|
| Invalid nonblank source values (`N/A` or `NaN`) | 388 |
| Blank source values | 195 |
| **Total missing/invalid numeric totals** | **583** |

Both `is_order_total_missing` and `is_order_total_invalid` are retained. Invalid nonblank values are also missing a usable numeric total.

We did **not** replace these values with zero or substitute a historical total. The recorded flag checks were consistent: all 583 exceptions were flagged, and no usable non-null total was incorrectly flagged.

### Financial reconciliation

For eligible orders, the reconciliation formula was:

\[
\text{order total} =
\sum(\text{line total})+\text{shipping fee}
\]

The line total already includes the line discount. Subtracting the discount again would double-count it.

The recorded validation found zero mismatches among eligible orders. Orders with unusable header totals remain exceptions rather than being forced into the reconciliation.

### Order statuses and timestamps

| Status | Count |
|---|---:|
| Delivered | 1,166,491 |
| Cancelled | 18,510 |
| Shipped | 5,226 |
| Packed | 873 |
| Placed | 571 |

The missing fulfilment timestamps followed the observed lifecycle:

- Cancelled, packed and placed orders had no shipped or delivered timestamp.
- Shipped orders had a shipped timestamp but no delivered timestamp.
- Delivered orders had both timestamps.

The recorded checks found no shipped-before-order, delivered-before-order or delivered-before-shipped violations.

### Missing store IDs

There were 586,596 orders without a `store_id`, associated with online orders. Delivered store orders had store IDs.

This pattern is consistent with the observed channel structure; it was not treated as an automatic data defect.

### Missing customer IDs

There were 209,954 orders with missing customer IDs overall.

The investigation distinguished online orders from delivered store orders:

- **Online orders:** 606 missing customer IDs were found. All matched the relevant `null_customer_id_online` dirt-log keys.
- **Delivered store orders:** 605,075 latest-state Silver rows, of which 209,348 have null customer IDs.

For the delivered store orders, we compared the latest Bronze version against Silver. Their row counts and missing-customer counts matched, and the anti-joins in both directions returned zero unmatched IDs.

**Conclusion:** Silver did not introduce or lose these null customer IDs. They are source-originated. Whether anonymous store sales are allowed remains a business decision.

### Orphan customer references

Nine non-null customer references in orders had no matching customer record:

- `C097132`
- `C097097`
- `C097184`
- `C097070`
- `C096973`
- `C097011`
- `C097115`
- `C096968`
- `C096767`

We did not fabricate nine customer records. The order references remain preserved as source exceptions.

## 10. Cross-table validation

The recorded validation results support the following relationships:

| Relationship or check | Result |
|---|---|
| Order lines → orders | 0 unmatched |
| Order lines → products | 0 unmatched |
| Returns → order lines | 0 unmatched |
| Inventory → products | 0 unmatched |
| Inventory → stores/warehouses | 0 unmatched |
| Stores → warehouses | 0 unmatched |
| Eligible order totals → line totals and shipping | 0 mismatches |
| Checked order lifecycle chronology | 0 violations |

These results show that the tested relationships and arithmetic are consistent. They do not prove that every business rule is correct or that every optional field must be populated.

## 11. What we corrected versus what we preserved

The distinction is central to this project.

| Category | Examples | Treatment |
|---|---|---|
| Evidence-backed correction | Negative quantities, zero quantities, line-total mismatches | Corrected using dirt-log evidence and arithmetic |
| Confirmed duplicate business records | Duplicate order-line pairs | One row retained per business key |
| Historical recovery | Missing customer names, phone values and recoverable email values | Recovered only from relevant history |
| Format normalization | Customer city/segment/email formats; product-name whitespace | Targeted normalization |
| Valid source lifecycle | Multiple return statuses | Preserved rather than deduplicated |
| Unrecoverable missing values | Customer emails and return reasons without historical values | Nulls preserved |
| Invalid financial source values | Missing or malformed order totals | Nulls and quality flags retained |
| Unmatched references | Nine customer IDs referenced by orders | Preserved and documented; no invented customers |
| Potential business exceptions | Product P0094 price below cost; zero store reservations | Preserved pending policy decision |
| Timezone-related comparisons | Store dates and UTC timestamps | Interpreted using UTC/IST context, not blindly rewritten |

Our approach avoids two common data-engineering mistakes: **over-cleaning** data without evidence and **hiding data-quality problems** by replacing unknown values with convenient defaults.

## 12. Decisions still required

The following items need explicit decisions or approved assumptions before final Silver sign-off and Gold modelling.

| ID | Decision | Why it matters |
|---|---|---|
| B1 | Are anonymous delivered store sales valid? | Determines how the 209,348 null-customer store orders are represented in Gold. |
| B2 | How should the nine orphan customer references be handled? | Determines whether to expose an Unknown dimension member, retain an exception relationship or quarantine affected records. |
| B3 | What is the official reporting timezone? | Determines business-date assignment and date-window boundaries. |
| B4 | Is P0094's price below cost intentional? | Prevents incorrectly changing legitimate pricing or leaving a product-master defect unexplained. |
| B5 | Is zero reserved stock at every store intentional? | Clarifies the inventory model and the meaning of reservation metrics. |
| B6 | Are missing return reasons acceptable? | Establishes whether the 1,425 affected return IDs are acceptable exceptions or operational defects. |
| B7 | Are missing customer emails acceptable? | Defines whether email is optional in the Gold customer contract. |
| B8 | What is the reporting treatment for the 583 unusable order totals? | Prevents financial KPIs from silently treating unknown totals as zero. |
| B9 | What should happen to `delivery_partner` and `loyalty_tier` placeholders? | These fields are explicitly null in the initial transformation; they should not be mistaken for populated attributes. |

These decisions can be recorded as approved assumptions for a portfolio project, but they should be labelled as assumptions rather than verified business rules.

## 13. Final interpretation and next-stage readiness

The Silver work has established a documented approach for typing source data, selecting the latest entity snapshots, preserving lifecycle history, repairing supported anomalies and validating relationships across the core retail entities.

The most important outcomes are:

1. **Order-line quality is materially improved and reconciled.**
2. **Customer repairs use historical evidence rather than invented data.**
3. **Returns preserve lifecycle history and retain unrecoverable missing reasons.**
4. **Orders preserve missing and invalid totals as visible exceptions.**
5. **Referential integrity and chronology have been tested across the principal tables.**
6. **Potential business-rule issues are separated from demonstrable data defects.**

The next step is to carry these decisions and exception policies into the Gold contract. Gold should define fact and dimension grains, keys, monetary types, null handling, return lifecycle representation, reporting timezone, and the treatment of anonymous sales and orphan references.

One caveat remains: the findings in this report reflect the notebook and recorded investigations; they are not a fresh query of every live Fabric table. The final acceptance record should capture the actual run, live schemas and row counts before declaring the Silver layer fully signed off.

**Overall status:** Silver technical validation is substantially complete according to the recorded results. Business sign-off and the final Silver-to-Gold contract remain open.
