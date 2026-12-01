
SELECT
    COUNT(*) AS TotalOrders,
    SUM(CASE WHEN IsOrderTotalMissing = 1 THEN 1 ELSE 0 END)
        AS MissingOrderTotals,
    SUM(CASE WHEN IsOrderTotalInvalid = 1 THEN 1 ELSE 0 END)
        AS InvalidOrderTotals,
    SUM(CASE
        WHEN IsOrderTotalMissing = 0
         AND IsOrderTotalInvalid = 0
         AND OrderTotal IS NOT NULL
        THEN OrderTotal
        ELSE 0
    END) AS ValidOrderRevenue
FROM gold.FactOrders;




WITH SalesByOrder AS
(
    SELECT
        OrderID,
        SUM(LineTotal) AS SalesLineTotalok lets do i
    FROM gold.FactSales
    GROUP BY OrderID
)
SELECT
    COUNT(*) AS OrdersWithSalesLines,
    SUM(
        CASE
            WHEN f.IsOrderTotalMissing = 0
             AND f.IsOrderTotalInvalid = 0
             AND f.OrderTotal IS NOT NULL
            THEN 1 ELSE 0
        END
    ) AS OrdersWithValidTotals,
    SUM(
        CASE
            WHEN f.IsOrderTotalMissing = 0
             AND f.IsOrderTotalInvalid = 0
             AND f.OrderTotal IS NOT NULL
            THEN f.OrderTotal
            ELSE 0
        END
    ) AS ValidOrderRevenue,
    SUM(
        CASE
            WHEN f.IsOrderTotalMissing = 0
             AND f.IsOrderTotalInvalid = 0
             AND f.OrderTotal IS NOT NULL
            THEN COALESCE(s.SalesLineTotal, 0)
                 + COALESCE(f.ShippingFee, 0)
            ELSE 0
        END
    ) AS ComparableLinePlusShipping,
    SUM(
        CASE
            WHEN f.IsOrderTotalMissing = 0
             AND f.IsOrderTotalInvalid = 0
             AND f.OrderTotal IS NOT NULL
            THEN f.OrderTotal
                 - COALESCE(s.SalesLineTotal, 0)
                 - COALESCE(f.ShippingFee, 0)
            ELSE 0
        END
    ) AS RevenueDifference
FROM gold.FactOrders AS f
LEFT JOIN SalesByOrder AS s
    ON f.OrderID = s.OrderID;



SELECT
    COUNT(*) AS TotalOrders,

    SUM(CASE
        WHEN IsOrderTotalMissing = 1 THEN 1 ELSE 0
    END) AS MissingTotalFlag,

    SUM(CASE
        WHEN IsOrderTotalInvalid = 1 THEN 1 ELSE 0
    END) AS InvalidTotalFlag,

    SUM(CASE
        WHEN IsOrderTotalMissing = 1
         AND IsOrderTotalInvalid = 1
        THEN 1 ELSE 0
    END) AS BothFlags,

    SUM(CASE
        WHEN (IsOrderTotalMissing = 1
           OR IsOrderTotalInvalid = 1
           OR OrderTotal IS NULL)
        THEN 1 ELSE 0
    END) AS OrdersExcludedFromRevenue

FROM gold.FactOrders;



SELECT
    ReturnStatus,
    COUNT(*) AS LifecycleRows,
    COUNT(DISTINCT ReturnID) AS DistinctReturnIDs,
    SUM(CASE
        WHEN RefundAmount IS NOT NULL
        THEN RefundAmount ELSE 0
    END) AS SumOfRecordedRefundAmounts,
    SUM(CASE
        WHEN IsMissingRefundAmount = 1
        THEN 1 ELSE 0
    END) AS MissingRefundRows
FROM gold.FactReturns
GROUP BY ReturnStatus
ORDER BY ReturnStatus;

