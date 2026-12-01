
CREATE VIEW gold.vw_StorePerformance
AS
SELECT
    st.StoreKey,
    st.StoreID,
    st.StoreName,
    st.Region,

    COALESCE(o.TotalOrders, 0) AS TotalOrders,
    COALESCE(o.ValidOrders, 0) AS ValidOrders,
    COALESCE(o.ValidOrderRevenue, 0) AS ValidOrderRevenue,
    COALESCE(o.ValidShippingRevenue, 0) AS ValidShippingRevenue,

    COALESCE(s.SalesLineCount, 0) AS SalesLineCount,
    COALESCE(s.UnitsSold, 0) AS UnitsSold,
    COALESCE(s.SalesLineRevenue, 0) AS SalesLineRevenue

FROM gold.DimStore AS st

LEFT JOIN
(
    SELECT
        StoreKey,
        COUNT_BIG(*) AS TotalOrders,

        SUM(CASE
            WHEN IsOrderTotalMissing = 0
             AND IsOrderTotalInvalid = 0
             AND OrderTotal IS NOT NULL
            THEN 1 ELSE 0
        END) AS ValidOrders,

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
    WHERE StoreKey IS NOT NULL
    GROUP BY StoreKey
) AS o
    ON st.StoreKey = o.StoreKey

LEFT JOIN
(
    SELECT
        StoreKey,
        COUNT_BIG(*) AS SalesLineCount,
        SUM(Quantity) AS UnitsSold,
        SUM(LineTotal) AS SalesLineRevenue
    FROM gold.FactSales
    WHERE StoreKey IS NOT NULL
    GROUP BY StoreKey
) AS s
    ON st.StoreKey = s.StoreKey;



SELECT
    StoreName,
    Region,
    TotalOrders,
    ValidOrders,
    ValidOrderRevenue,
    ValidShippingRevenue,
    UnitsSold,
    SalesLineRevenue
FROM gold.vw_StorePerformance
ORDER BY ValidOrderRevenue DESC;