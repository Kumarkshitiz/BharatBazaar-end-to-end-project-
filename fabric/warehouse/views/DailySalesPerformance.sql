
CREATE VIEW gold.vw_DailySalesPerformance
AS
SELECT
    d.DateKey,
    d.FullDate,

    COALESCE(o.TotalOrders, 0) AS TotalOrders,
    COALESCE(o.ValidOrders, 0) AS ValidOrders,
    COALESCE(o.ExcludedFromRevenueOrders, 0) AS ExcludedFromRevenueOrders,
    COALESCE(o.MissingTotalFlagCount, 0) AS MissingTotalFlagCount,
    COALESCE(o.InvalidTotalFlagCount, 0) AS InvalidTotalFlagCount,

    COALESCE(o.ValidOrderRevenue, 0) AS ValidOrderRevenue,
    COALESCE(o.ValidShippingRevenue, 0) AS ValidShippingRevenue,

    COALESCE(s.SalesLineCount, 0) AS SalesLineCount,
    COALESCE(s.UnitsSold, 0) AS UnitsSold,
    COALESCE(s.SalesLineRevenue, 0) AS SalesLineRevenue

FROM gold.DimDate AS d

LEFT JOIN
(
    SELECT
        DateKey,
        COUNT_BIG(*) AS TotalOrders,

        SUM(CASE
            WHEN IsOrderTotalMissing = 0
             AND IsOrderTotalInvalid = 0
             AND OrderTotal IS NOT NULL
            THEN 1 ELSE 0
        END) AS ValidOrders,

        SUM(CASE
            WHEN IsOrderTotalMissing = 1
              OR IsOrderTotalInvalid = 1
              OR OrderTotal IS NULL
            THEN 1 ELSE 0
        END) AS ExcludedFromRevenueOrders,

        SUM(CASE WHEN IsOrderTotalMissing = 1
                 THEN 1 ELSE 0 END) AS MissingTotalFlagCount,

        SUM(CASE WHEN IsOrderTotalInvalid = 1
                 THEN 1 ELSE 0 END) AS InvalidTotalFlagCount,

        SUM(CASE
            WHEN IsOrderTotalMissing = 0
             AND IsOrderTotalInvalid = 0
             AND OrderTotal IS NOT NULL
            THEN OrderTotal ELSE 0
        END) AS ValidOrderRevenue,

        SUM(CASE
            WHEN IsOrderTotalMissing = 0
             AND IsOrderTotalInvalid = 0
             AND OrderTotal IS NOT NULL
            THEN COALESCE(ShippingFee, 0) ELSE 0
        END) AS ValidShippingRevenue

    FROM gold.FactOrders
    GROUP BY DateKey
) AS o
    ON d.DateKey = o.DateKey

LEFT JOIN
(
    SELECT
        DateKey,
        COUNT_BIG(*) AS SalesLineCount,
        SUM(Quantity) AS UnitsSold,
        SUM(LineTotal) AS SalesLineRevenue
    FROM gold.FactSales
    GROUP BY DateKey
) AS s
    ON d.DateKey = s.DateKey;




SELECT TOP 10 *
FROM gold.vw_DailySalesPerformance
ORDER BY FullDate;
