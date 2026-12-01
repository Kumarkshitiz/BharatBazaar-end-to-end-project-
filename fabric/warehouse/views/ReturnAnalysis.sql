
CREATE VIEW gold.vw_ReturnAnalysis
AS
SELECT
    r.ReturnID,
    r.ReturnRowID,
    r.OrderID,
    r.OrderLineNumber,
    r.DateKey,
    d.FullDate AS ReturnDate,

    r.ProductKey,
    p.ProductID,
    p.ProductName,
    p.Category,

    r.CustomerKey,
    r.StoreKey,

    r.Quantity,
    r.ReasonCode,
    r.ReturnStatus,

    CASE
        WHEN r.ReturnStatus = 'refunded'
        THEN COALESCE(r.RefundAmount, 0)
        ELSE 0
    END AS RecognizedRefundAmount,

    CASE
        WHEN r.ReturnStatus = 'refunded' THEN 1
        ELSE 0
    END AS IsRefunded,

    CASE
        WHEN r.ReturnStatus IN ('requested', 'approved') THEN 1
        ELSE 0
    END AS IsPending,

    CASE
        WHEN r.ReturnStatus = 'rejected' THEN 1
        ELSE 0
    END AS IsRejected,

    r.IsMissingRefundAmount,
    r.ReturnTimestampUTC,
    r.CreatedAtUTC,
    r.UpdatedAtUTC

FROM gold.vw_LatestReturnStatus AS r
LEFT JOIN gold.DimDate AS d
    ON r.DateKey = d.DateKey
LEFT JOIN gold.DimProduct AS p
    ON r.ProductKey = p.ProductKey;



SELECT
    ReturnStatus,
    COUNT_BIG(*) AS ReturnRequests,
    SUM(RecognizedRefundAmount) AS RecognizedRefundAmount
FROM gold.vw_ReturnAnalysis
GROUP BY ReturnStatus
ORDER BY ReturnStatus;