
CREATE TABLE gold.FactReturns
(
    ReturnRowID             VARCHAR(50)    NOT NULL,
    ReturnID                VARCHAR(50)    NULL,
    OrderID                 VARCHAR(50)    NULL,
    OrderLineNumber         INT            NULL,
    DateKey                 INT            NULL,
    ProductKey              INT            NULL,
    CustomerKey             INT            NULL,
    StoreKey                INT            NULL,

    Quantity                INT            NULL,
    ReasonCode              VARCHAR(100)   NULL,
    RefundAmount            DECIMAL(18,2)  NULL,
    ReturnStatus            VARCHAR(50)    NULL,

    IsNegativeQuantity      BIT            NULL,
    IsMissingRefundAmount   BIT            NULL,

    ReturnTimestampUTC      DATETIME2(6)   NULL,
    CreatedAtUTC            DATETIME2(6)   NULL,
    UpdatedAtUTC            DATETIME2(6)   NULL
);


INSERT INTO gold.FactReturns
(
    ReturnRowID, ReturnID, OrderID, OrderLineNumber,
    DateKey, ProductKey, CustomerKey, StoreKey,
    Quantity, ReasonCode, RefundAmount, ReturnStatus,
    IsNegativeQuantity, IsMissingRefundAmount,
    ReturnTimestampUTC, CreatedAtUTC, UpdatedAtUTC
)
SELECT
    r.row_id,
    r.return_id,
    r.order_id,
    r.line_no,
    CASE WHEN r.return_ts IS NOT NULL THEN
        YEAR(DATEADD(MINUTE, 330, r.return_ts)) * 10000
        + MONTH(DATEADD(MINUTE, 330, r.return_ts)) * 100
        + DAY(DATEADD(MINUTE, 330, r.return_ts))
    ELSE NULL END,
    p.ProductKey,
    c.CustomerKey,
    s.StoreKey,
    r.quantity,
    r.reason_code,
    r.refund_amount,
    r.return_status,
    CASE WHEN r.is_negative_quantity = 1 THEN 1
         WHEN r.is_negative_quantity = 0 THEN 0
         ELSE NULL END,
    CASE WHEN r.is_missing_refund_amount = 1 THEN 1
         WHEN r.is_missing_refund_amount = 0 THEN 0
         ELSE NULL END,
    r.return_ts,
    r.created_at,
    r.updated_at
FROM BharatBazaarLH.silver.returns AS r
LEFT JOIN BharatBazaarLH.silver.orders AS o
    ON r.order_id = o.order_id
LEFT JOIN gold.DimProduct AS p
    ON r.product_id = p.ProductID
LEFT JOIN gold.DimCustomer AS c
    ON o.customer_id = c.CustomerID
LEFT JOIN gold.DimStore AS s
    ON o.store_id = s.StoreID;



SELECT
    COUNT(*) AS TotalReturnRows,
    COUNT(DISTINCT ReturnRowID) AS DistinctReturnRows,
    COUNT(DISTINCT ReturnID) AS DistinctReturnIDs,
    SUM(CASE WHEN IsMissingRefundAmount = 1 THEN 1 ELSE 0 END)
        AS MissingRefundRows
FROM gold.FactReturns;

