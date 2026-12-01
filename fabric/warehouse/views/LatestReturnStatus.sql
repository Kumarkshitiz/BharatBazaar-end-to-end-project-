
CREATE VIEW gold.vw_LatestReturnStatus
AS
SELECT
    ReturnID,
    ReturnRowID,
    OrderID,
    OrderLineNumber,
    DateKey,
    ProductKey,
    CustomerKey,
    StoreKey,
    Quantity,
    ReasonCode,
    RefundAmount,
    ReturnStatus,
    IsMissingRefundAmount,
    ReturnTimestampUTC,
    CreatedAtUTC,
    UpdatedAtUTC
FROM
(
    SELECT
        *,
        ROW_NUMBER() OVER
        (
            PARTITION BY ReturnID
            ORDER BY UpdatedAtUTC DESC, ReturnRowID DESC
        ) AS rn
    FROM gold.FactReturns
) AS ranked
WHERE rn = 1;



SELECT
    COUNT(*) AS UniqueReturnRequests,
    SUM(CASE WHEN ReturnStatus = 'refunded' THEN 1 ELSE 0 END)
        AS RefundedReturns,
    SUM(CASE WHEN ReturnStatus = 'approved' THEN 1 ELSE 0 END)
        AS ApprovedReturns,
    SUM(CASE WHEN ReturnStatus = 'requested' THEN 1 ELSE 0 END)
        AS RequestedReturns,
    SUM(CASE WHEN ReturnStatus = 'rejected' THEN 1 ELSE 0 END)
        AS RejectedReturns,
    SUM(CASE WHEN ReturnStatus = 'refunded'
        THEN COALESCE(RefundAmount, 0) ELSE 0 END)
        AS RefundAmount
FROM gold.vw_LatestReturnStatus;
