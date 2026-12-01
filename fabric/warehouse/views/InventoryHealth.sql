
CREATE VIEW gold.vw_InventoryHealth
AS
WITH LatestSnapshot AS
(
    SELECT MAX(DateKey) AS LatestDateKey
    FROM gold.FactInventorySnapshot
)
SELECT
    d.FullDate AS SnapshotDate,
    i.DateKey,
    i.LocationType,
    i.LocationID,
    i.StoreKey,
    i.WarehouseKey,
    i.ProductKey,

    p.ProductID,
    p.ProductName,
    p.Category,

    i.OnHandQty,
    i.ReservedQty,
    i.ReorderLevel,

    i.OnHandQty - i.ReservedQty AS AvailableQty,

    CASE
        WHEN i.OnHandQty <= i.ReorderLevel THEN 1
        ELSE 0
    END AS IsAtOrBelowReorderLevel,

    CASE
        WHEN i.OnHandQty - i.ReservedQty <= 0 THEN 1
        ELSE 0
    END AS IsOutOfAvailableStock,

    i.IsNegativeOnHand,
    i.IsNegativeReserved,
    i.IsReservedExceedsOnHand

FROM gold.FactInventorySnapshot AS i
CROSS JOIN LatestSnapshot AS ls
LEFT JOIN gold.DimDate AS d
    ON i.DateKey = d.DateKey
LEFT JOIN gold.DimProduct AS p
    ON i.ProductKey = p.ProductKey
WHERE i.DateKey = ls.LatestDateKey;



SELECT TOP 20
    SnapshotDate,
    LocationType,
    LocationID,
    ProductID,
    ProductName,
    OnHandQty,
    ReservedQty,
    AvailableQty,
    ReorderLevel,
    IsAtOrBelowReorderLevel,
    IsOutOfAvailableStock
FROM gold.vw_InventoryHealth
ORDER BY
    IsOutOfAvailableStock DESC,
    IsAtOrBelowReorderLevel DESC,
    AvailableQty ASC;
