CREATE TABLE gold.FactOrders
(
    OrderID              VARCHAR(50)   NOT NULL,
    DateKey              INT           NOT NULL,
    CustomerKey          INT           NULL,
    StoreKey             INT           NULL,

    Channel              VARCHAR(50)   NULL,
    OrderStatus          VARCHAR(50)   NULL,
    PaymentMethod        VARCHAR(100)  NULL,

    OrderTimestampUTC    DATETIME2(6)  NULL,
    StatusUpdatedUTC     DATETIME2(6)  NULL,
    ShippedTimestampUTC  DATETIME2(6)  NULL,
    DeliveredTimestampUTC DATETIME2(6) NULL,

    DiscountTotal        DECIMAL(18,2) NULL,
    OrderTotal           DECIMAL(18,2) NULL,
    ShippingFee          DECIMAL(18,2) NULL,

    DeliveryPartner      VARCHAR(100)  NULL,
    IsOrderTotalMissing  BIT           NULL,
    IsOrderTotalInvalid  BIT           NULL
);


INSERT INTO gold.FactOrders
(
    OrderID, DateKey, CustomerKey, StoreKey,
    Channel, OrderStatus, PaymentMethod,
    OrderTimestampUTC, StatusUpdatedUTC,
    ShippedTimestampUTC, DeliveredTimestampUTC,
    DiscountTotal, OrderTotal, ShippingFee,
    DeliveryPartner, IsOrderTotalMissing,
    IsOrderTotalInvalid
)
SELECT
    o.order_id,

    YEAR(DATEADD(MINUTE, 330, o.order_ts)) * 10000
      + MONTH(DATEADD(MINUTE, 330, o.order_ts)) * 100
      + DAY(DATEADD(MINUTE, 330, o.order_ts)),

    c.CustomerKey,
    s.StoreKey,

    o.channel,
    o.status,
    o.payment_method,

    o.order_ts,
    o.status_updated_ts,
    o.shipped_ts,
    o.delivered_ts,

    o.discount_total,
    o.order_total,
    o.shipping_fee,

    o.delivery_partner,
    CASE WHEN o.is_order_total_missing = 1 THEN 1
         WHEN o.is_order_total_missing = 0 THEN 0
         ELSE NULL END,
    CASE WHEN o.is_order_total_invalid = 1 THEN 1
         WHEN o.is_order_total_invalid = 0 THEN 0
         ELSE NULL END

FROM BharatBazaarLH.silver.orders AS o

LEFT JOIN gold.DimCustomer AS c
    ON o.customer_id = c.CustomerID

LEFT JOIN gold.DimStore AS s
    ON o.store_id = s.StoreID;


SELECT
    COUNT(*) AS TotalOrders,
    COUNT(DISTINCT OrderID) AS DistinctOrderIDs,
    SUM(CASE WHEN IsOrderTotalMissing = 1 THEN 1 ELSE 0 END)
        AS MissingTotals,
    SUM(CASE WHEN IsOrderTotalInvalid = 1 THEN 1 ELSE 0 END)
        AS InvalidTotals,
    SUM(CASE
        WHEN OrderTotal IS NOT NULL
         AND IsOrderTotalMissing = 0
         AND IsOrderTotalInvalid = 0
        THEN 1 ELSE 0
    END) AS ValidTotalOrders
FROM gold.FactOrders;