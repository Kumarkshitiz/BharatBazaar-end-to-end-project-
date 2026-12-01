
CREATE VIEW gold.vw_DailySalesReconciliation
AS
WITH EligibleOrders AS
(
    SELECT
        OrderID,
        DateKey
    FROM gold.FactOrders
    WHERE IsOrderTotalMissing = 0
      AND IsOrderTotalInvalid = 0
      AND OrderTotal IS NOT NULL
),
EligibleSales AS
(
    SELECT
        o.DateKey,
        SUM(s.LineTotal) AS EligibleSalesLineRevenue
    FROM EligibleOrders AS o
    INNER JOIN gold.FactSales AS s
        ON o.OrderID = s.OrderID
    GROUP BY o.DateKey
)
SELECT
    d.DateKey,
    d.FullDate,
    COALESCE(o.ValidOrderRevenue, 0) AS ValidOrderRevenue,
    COALESCE(o.ValidShippingRevenue, 0) AS ValidShippingRevenue,
    COALESCE(s.EligibleSalesLineRevenue, 0)
        AS EligibleSalesLineRevenue,
    COALESCE(o.ValidOrderRevenue, 0)
        - COALESCE(o.ValidShippingRevenue, 0)
        - COALESCE(s.EligibleSalesLineRevenue, 0)
        AS ReconciliationDifference
FROM gold.DimDate AS d
LEFT JOIN
(
    SELECT
        DateKey,
        SUM(OrderTotal) AS ValidOrderRevenue,
        SUM(COALESCE(ShippingFee, 0)) AS ValidShippingRevenue
    FROM gold.FactOrders
    WHERE IsOrderTotalMissing = 0
      AND IsOrderTotalInvalid = 0
      AND OrderTotal IS NOT NULL
    GROUP BY DateKey
) AS o
    ON d.DateKey = o.DateKey
LEFT JOIN EligibleSales AS s
    ON d.DateKey = s.DateKey;


SELECT
    SUM(ValidOrderRevenue) AS ValidOrderRevenue,
    SUM(ValidShippingRevenue) AS ValidShippingRevenue,
    SUM(EligibleSalesLineRevenue) AS EligibleSalesLineRevenue,
    SUM(ReconciliationDifference) AS TotalDifference
FROM gold.vw_DailySalesReconciliation;
