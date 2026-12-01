CREATE TABLE gold.FactSales
(
    OrderID              VARCHAR(50)   NOT NULL,
    OrderLineNumber      INT           NOT NULL,
    DateKey              INT           NOT NULL,
    ProductKey           INT           NULL,
    CustomerKey          INT           NULL,
    StoreKey              INT           NULL,

    Quantity             INT           NULL,
    UnitPrice            DECIMAL(18,2) NULL,
    LineDiscount         DECIMAL(18,2) NULL,
    LineTotal            DECIMAL(18,2) NULL,

    IsNegativeQuantity   BIT           NULL,
    IsLineTotalMismatch  BIT           NULL,

    CreatedAtUTC         DATETIME2(6)  NULL,
    UpdatedAtUTC         DATETIME2(6)  NULL
);

INSERT INTO gold.FactSales
(
    OrderID, OrderLineNumber, DateKey,
    ProductKey, CustomerKey, StoreKey,
    Quantity, UnitPrice, LineDiscount, LineTotal,
    IsNegativeQuantity, IsLineTotalMismatch,
    CreatedAtUTC, UpdatedAtUTC
)
SELECT
    ol.order_id,
    ol.line_no,
    YEAR(DATEADD(MINUTE, 330, o.order_ts)) * 10000
      + MONTH(DATEADD(MINUTE, 330, o.order_ts)) * 100
      + DAY(DATEADD(MINUTE, 330, o.order_ts)),
    p.ProductKey,
    c.CustomerKey,
    s.StoreKey,
    ol.quantity,
    ol.unit_price,
    ol.line_discount,
    ol.line_total,
    CASE WHEN ol.is_negative_quantity = 1 THEN 1
         WHEN ol.is_negative_quantity = 0 THEN 0
         ELSE NULL END,
    CASE WHEN ol.is_line_total_mismatch = 1 THEN 1
         WHEN ol.is_line_total_mismatch = 0 THEN 0
         ELSE NULL END,
    ol.created_at,
    ol.updated_at
FROM BharatBazaarLH.silver.order_lines AS ol
LEFT JOIN BharatBazaarLH.silver.orders AS o
    ON ol.order_id = o.order_id
LEFT JOIN gold.DimProduct AS p
    ON ol.product_id = p.ProductID
LEFT JOIN gold.DimCustomer AS c
    ON o.customer_id = c.CustomerID
LEFT JOIN gold.DimStore AS s
    ON o.store_id = s.StoreID;



SELECT
    COUNT(*) AS TotalSalesLines,
    COUNT(DISTINCT OrderID) AS DistinctOrders,
    SUM(CASE WHEN IsNegativeQuantity = 1 THEN 1 ELSE 0 END)
        AS NegativeQuantityLines,
    SUM(CASE WHEN IsLineTotalMismatch = 1 THEN 1 ELSE 0 END)
        AS MismatchedLines
FROM gold.FactSales;


SELECT
    COUNT(*) AS TotalSalesLines,
    COUNT(DISTINCT OrderID) AS DistinctOrders,
    COUNT(DISTINCT CONCAT(OrderID, '|', OrderLineNumber))
        AS DistinctOrderLines
FROM gold.FactSales;