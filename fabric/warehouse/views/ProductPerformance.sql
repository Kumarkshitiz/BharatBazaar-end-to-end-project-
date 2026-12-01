
CREATE VIEW gold.vw_ProductPerformance
AS
SELECT
    p.ProductKey,
    p.ProductID,
    p.ProductName,
    p.Category,
    p.Brand,
    p.UnitPrice,
    p.UnitCost,

    CASE
        WHEN p.UnitPrice < p.UnitCost THEN 1
        ELSE 0
    END AS IsNegativeMargin,

    COALESCE(s.SalesLineCount, 0) AS SalesLineCount,
    COALESCE(s.UnitsSold, 0) AS UnitsSold,
    COALESCE(s.SalesLineRevenue, 0) AS SalesLineRevenue,

    CASE
        WHEN p.UnitCost IS NOT NULL
        THEN p.UnitPrice - p.UnitCost
        ELSE NULL
    END AS UnitMargin,

    CASE
        WHEN p.UnitPrice IS NOT NULL
         AND p.UnitCost IS NOT NULL
        THEN
            (p.UnitPrice - p.UnitCost)
            * COALESCE(s.UnitsSold, 0)
        ELSE NULL
    END AS TheoreticalUnitMarginTimesUnits

FROM gold.DimProduct AS p

LEFT JOIN
(
    SELECT
        ProductKey,
        COUNT_BIG(*) AS SalesLineCount,
        SUM(Quantity) AS UnitsSold,
        SUM(LineTotal) AS SalesLineRevenue
    FROM gold.FactSales
    GROUP BY ProductKey
) AS s
    ON p.ProductKey = s.ProductKey;



SELECT TOP 20
    ProductID,
    ProductName,
    Category,
    UnitsSold,
    SalesLineRevenue,
    UnitMargin,
    IsNegativeMargin
FROM gold.vw_ProductPerformance
ORDER BY SalesLineRevenue DESC;