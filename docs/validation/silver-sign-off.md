# Silver Layer Sign-off

**Project:** BharatBazaar  
**Platform:** Microsoft Fabric  
**Layer:** Silver  
**Status:** DOCUMENTATION IN PROGRESS  
**Purpose:** Technical validation record, approved project decisions and readiness assessment for Gold-layer modelling.

---

## 1. Purpose

The purpose of this document is to record the quality, consistency, known limitations and readiness of the Silver layer before analytical modelling in Gold.

The Silver layer is responsible for producing standardized, cleansed and traceable data from Bronze while preserving source information and unresolved data-quality exceptions.

This sign-off record establishes:

- What was validated during Silver transformations.
- Which data-quality issues were corrected.
- Which source issues were intentionally preserved.
- Which project assumptions have been approved.
- What evidence remains to be confirmed before final handoff to Gold.

## 2. Scope

### 2.1 Core Silver tables

| Silver table | Purpose |
|---|---|
| `silver.orders` | Latest order-header records |
| `silver.order_lines` | Order items at `(order_id, line_no)` grain |
| `silver.customers` | Latest customer records |
| `silver.products` | Latest product records |
| `silver.stores` | Latest store records |
| `silver.warehouses` | Latest warehouse records |
| `silver.inventory` | Inventory snapshots by location, product and date |
| `silver.returns` | Return lifecycle records |

### 2.2 Supporting Silver tables

| Silver table | Purpose |
|---|---|
| `silver.dirt_log` | Source data-quality issue log |
| `silver.drift_events` | Source schema drift and event information |
| `silver.sim_events` | Source simulation and event information |
| `silver.truth_daily` | Daily reference and truth data |

### 2.3 Evidence sources

The sign-off is based on the following project evidence:

1. Bronze source data and profiling results.
2. Recorded Silver transformation and validation results.
3. Documented data-quality findings.
4. Approved project assumptions and business-handling decisions.

The recorded results are historical project evidence. They should not be interpreted as a fresh verification of every live Fabric table.

---

## 3. Silver transformation principles

The Silver implementation follows these principles:

1. Preserve the original Bronze layer for traceability.
2. Do not invent missing business values.
3. Correct source anomalies only when supported by evidence or a defensible transformation rule.
4. Preserve unresolved issues with appropriate nulls, flags or exception records.
5. Distinguish technical data-quality defects from business-policy decisions.
6. Preserve valid historical lifecycle records instead of indiscriminately deduplicating them.
7. Keep reporting-specific rules separate from Silver cleansing logic.
8. Record assumptions explicitly rather than presenting them as verified business requirements.

The governing principle is:

> Correct what we can justify, preserve what we cannot, and document the difference.

---

## 4. Summary of recorded validation evidence

The following evidence was recorded during the Silver transformation and validation work.

| Area | Recorded outcome |
|---|---|
| Orders | Latest-state records selected; 1,191,671 rows |
| Order lines | Duplicate business keys removed; quantity and line-total issues addressed; 2,356,409 rows |
| Customers | Latest-state records selected; historical recovery and targeted normalization performed; 97,178 rows |
| Products | 300 records; product IDs and SKUs validated |
| Stores | 15 records; store-to-warehouse references validated |
| Warehouses | 2 records; warehouse assignments validated |
| Inventory | 1,206,690 snapshots; inventory grain and quantity checks recorded |
| Returns | 417,392 lifecycle records; return history preserved |
| Supporting tables | Dirt log, drift events, simulation events and daily truth data retained |

These are recorded transformation results, not a claim that all live tables have been re-queried during final sign-off.

---

## 5. Data-quality corrections and preserved exceptions

### 5.1 Order lines

Recorded corrections:

- 1,179 negative quantities were corrected to positive magnitudes using dirt-log evidence.
- 707 zero quantities were inferred where line amount, discount and unit price supported the calculation.
- 1,886 line-total mismatches were repaired or reconciled.
- 4,712 duplicate `(order_id, line_no)` business-key rows were removed after comparing business attributes. The row with the lowest `row_id` was retained.

The line-total calculation follows:

`line_total = quantity * unit_price - line_discount`

Final recorded results:

- 2,356,409 rows.
- No remaining duplicate business keys.
- No remaining negative or zero quantities.
- No remaining line-total mismatches.
- Zero unmatched order references.
- Zero unmatched product references.
- Returns had zero unmatched order-line references.

### 5.2 Customers

Recorded outcomes:

- 97,178 unique customer IDs.
- Missing first names, last names and phone values were recovered where relevant historical values existed.
- Customers without recoverable email values retained null emails.
- Email, city and segment formats received targeted normalization.
- No fabricated customer attributes were introduced.

Recorded customer segment distribution:

| Segment | Customers |
|---|---:|
| New | 15,702 |
| Premium | 41,690 |
| Regular | 39,786 |

Email-format checks establish syntactic consistency only; they do not establish that an email address is deliverable.

### 5.3 Products

Recorded outcomes:

- 300 product records.
- Product IDs and SKUs were unique.
- Price, cost, active-status and timestamp checks were recorded.
- Product P0163 had whitespace corrected in its name to `StitchCraft Party Frock`.

**Preserved exception — P0094**

Product P0094, NovaTech Portable Speaker, has:

- Selling price: ₹11,609.00
- Unit cost: ₹11,970.71
- Negative unit margin: ₹361.71

The values were preserved rather than changed without business evidence.

### 5.4 Inventory

Recorded outcomes:

- 1,206,690 inventory rows.
- Intended grain: `(location_type, location_id, product_id, snapshot_date)`.
- No duplicate combinations at the tested grain.
- No negative on-hand or reserved quantities.
- Reserved quantity did not exceed on-hand quantity.
- No unmatched product, store or warehouse references.
- No reported chronology violations.
- Snapshot coverage: 1 July 2026 to 30 June 2027.

**Preserved exception:** All 987,690 store inventory rows have reserved quantity zero. The values remain unchanged pending business interpretation.

### 5.5 Stores and warehouses

Recorded outcomes:

- 15 unique stores.
- 2 warehouses.
- All tested store-to-warehouse references matched.
- Both warehouses had store assignments.

Warehouse records:

| Warehouse | Name | Location |
|---|---|---|
| W1 | Bhiwandi Distribution Centre | Maharashtra, West |
| W2 | Gurugram Distribution Centre | Haryana, North |

The apparent difference between some store opening dates and UTC creation timestamps was interpreted in the context of the UTC-to-IST boundary rather than automatically treated as a chronology defect.

### 5.6 Returns

Recorded outcomes:

- 417,392 return lifecycle records.
- 142,655 distinct return IDs.
- Lifecycle progression was preserved rather than deduplicated into a single record.
- No duplicate return/status snapshots were reported.
- Return quantities were non-null and positive in the recorded checks.
- Status values were limited to approved, refunded, rejected and requested.
- No negative refund amounts were reported.
- Rejected returns had zero refund amounts.
- No chronology violations were reported.
- No unmatched order-line references were reported.

**Preserved exception:** Missing return reasons were retained as null where no historical value could be recovered. The affected records were matched to the source dirt log.

### 5.7 Orders

Recorded outcomes:

- 1,191,671 latest-state order records.
- Unique and non-null `order_id` values.
- Order lifecycle timestamp checks recorded.
- No tested shipped-before-order, delivered-before-order or delivered-before-shipped violations.

**Unusable order totals**

A total of 583 latest-state orders had unusable order totals:

| Issue | Rows |
|---|---:|
| Invalid nonblank values (`N/A` or `NaN`) | 388 |
| Blank values | 195 |
| **Total** | **583** |

The values were not replaced with zero or historical totals. Quality flags were retained:

- `is_order_total_missing`
- `is_order_total_invalid`

For eligible orders, reconciliation followed:

`order_total = SUM(line_total) + shipping_fee`

The recorded reconciliation found zero mismatches among eligible orders.

**Customer references**

Nine non-null customer references did not have a matching customer record:

- `C097132`
- `C097097`
- `C097184`
- `C097070`
- `C096973`
- `C097011`
- `C097115`
- `C096968`
- `C096767`

No customer records were fabricated to resolve these references.

**Anonymous delivered store orders**

The recorded analysis identified 605,075 delivered store orders, of which 209,348 had null customer IDs.

A comparison of latest Bronze and Silver records found matching row counts and missing-customer counts, with zero unmatched IDs in both anti-join directions.

The null customer IDs were therefore treated as source-originated exceptions rather than issues introduced by Silver.

---

## 6. Cross-table validation evidence

The following results were recorded:

| Relationship or check | Result |
|---|---:|
| Order lines → orders | 0 unmatched |
| Order lines → products | 0 unmatched |
| Returns → order lines | 0 unmatched |
| Inventory → products | 0 unmatched |
| Inventory → stores/warehouses | 0 unmatched |
| Stores → warehouses | 0 unmatched |
| Eligible order totals → line totals and shipping | 0 mismatches |
| Checked order lifecycle chronology | 0 violations |

These results support the tested relationships and calculations. They do not prove that every possible business rule or optional-field requirement has been validated.

---

## 7. Approved project decisions

The following decisions are approved assumptions for this project. They should not be represented as independently verified business requirements.

| ID | Issue | Approved decision |
|---|---|---|
| B1 | Anonymous store sales | Include valid sales in store revenue. Do not attribute them to customers. |
| B2 | Orphan customer references | Exclude unmatched customer references from customer-level analysis while preserving the original orders. |
| B3 | Reporting timezone | Use IST for business reporting. Retain original UTC timestamps where available. |
| B4 | P0094 negative margin | Preserve the selling price and unit cost. Do not silently modify either value. |
| B5 | Zero reserved inventory | Preserve zero reserved quantities. Do not infer reservation quantities. |
| B6 | Missing return reasons | Preserve null reason codes where historical recovery is not possible. |
| B7 | Missing customer emails | Preserve null emails. Do not fabricate email addresses. |
| B8 | Missing or invalid order totals | Retain affected orders in Silver, but exclude unusable totals from valid-total revenue calculations for now. |
| B9 | Placeholder attributes | Exclude `delivery_partner` and `loyalty_tier` from business claims and KPIs until reliable values and definitions exist. |

These decisions define the current portfolio project's reporting assumptions. Any future change should be documented and reflected in the Gold contract and semantic model.

---

## 8. Evidence inventory

The following evidence areas have been recorded from the existing project work.

| Evidence area | Recorded evidence |
|---|---|
| Order-line quality | Quantity corrections, duplicate-key removal and line-total reconciliation |
| Customer quality | Historical-value recovery and targeted normalization |
| Product quality | Product identifiers, SKU uniqueness, price and cost checks |
| Store and warehouse quality | Identifier and assignment validation |
| Inventory quality | Grain, quantity and referential-integrity checks |
| Return quality | Lifecycle preservation, status validation and referential integrity |
| Order quality | Latest-state selection, total validation, chronology and customer-reference analysis |
| Cross-table consistency | Referential-integrity and eligible order-total reconciliation |

**Important:** These checks were previously recorded. Their presence in this inventory does not mean they were rerun as part of a final sign-off execution.

---

## 9. Sign-off checklist

### Documentation and decisions

- [x] Existing validation findings inventoried.
- [x] Project decisions B1–B9 documented.
- [x] Known exceptions and preservation rules documented.
- [x] Silver-to-Gold considerations identified.

### Final evidence and approval

- [ ] Confirm that the required sign-off evidence is sufficiently current.
- [ ] Complete targeted final checks where necessary.
- [ ] Capture the actual final validation run and execution details.
- [ ] Confirm live Silver table schemas and row counts.
- [ ] Review unresolved exceptions and approved assumptions.
- [ ] Approve the Silver-to-Gold handoff.

---

## 10. Silver-to-Gold handoff requirements

Before final handoff, the Gold implementation should explicitly account for:

1. Fact and dimension grains, keys and relationships.
2. Historical dimension requirements and version handling.
3. IST reporting dates and retained UTC timestamps.
4. Anonymous store sales and customer attribution.
5. The nine orphan customer references.
6. The 583 orders with unusable totals.
7. Missing customer emails and return reasons.
8. Return lifecycle representation and prevention of double-counting.
9. Inventory snapshot grain and reserved-quantity interpretation.
10. Product margins, including preserved negative margins.
11. Placeholder attributes excluded from business KPIs.
12. Cross-fact joins that could multiply sales, returns or inventory values.

The Gold layer must implement reporting rules without rewriting or concealing the underlying Silver exceptions.

The separate Gold Data Contract documents the proposed fact and dimension design and should be checked against the actual Silver structures before final acceptance.

---

## 11. Limitations of this sign-off record

This document consolidates recorded project evidence and approved project assumptions.

It does not establish that:

- Every Silver table has been freshly queried.
- Every validation has been rerun against the current Fabric workspace.
- Every possible column has undergone exhaustive profiling.
- All business rules have been independently confirmed.
- The final Silver-to-Gold handoff has been formally approved.

A successful pipeline execution alone does not establish complete idempotency, incremental-processing correctness or comprehensive operational readiness.

---

## 12. Final status

**Overall status: DOCUMENTATION IN PROGRESS**

Silver technical validation is substantially complete according to the recorded transformation and validation results.

The project has documented its corrections, preserved exceptions, cross-table checks and approved reporting assumptions. The remaining work is to confirm the currency of the evidence, complete any necessary targeted final checks, and formally approve the Silver-to-Gold handoff.

**Silver is not marked as fully signed off until the outstanding checklist items are completed.**