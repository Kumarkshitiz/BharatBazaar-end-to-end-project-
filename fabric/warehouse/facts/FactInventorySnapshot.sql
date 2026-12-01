
CREATE TABLE gold.FactInventorySnapshot
(
    InventoryRowID            VARCHAR(50)    NOT NULL,
    DateKey                   INT            NOT NULL,
    ProductKey                INT            NULL,
    StoreKey                  INT            NULL,
    WarehouseKey              INT            NULL,

    LocationType              VARCHAR(20)    NULL,
    LocationID                VARCHAR(50)    NULL,

    OnHandQty                 INT            NULL,
    ReservedQty               INT            NULL,
    ReorderLevel              INT            NULL,

    IsNegativeOnHand          BIT            NULL,
    IsNegativeReserved        BIT            NULL,
    IsReservedExceedsOnHand   BIT            NULL,

    CreatedAtUTC              DATETIME2(6)   NULL,
    UpdatedAtUTC              DATETIME2(6)   NULL
);



INSERT INTO gold.FactInventorySnapshot
(
    InventoryRowID, DateKey, ProductKey, StoreKey, WarehouseKey,
    LocationType, LocationID,
    OnHandQty, ReservedQty, ReorderLevel,
    IsNegativeOnHand, IsNegativeReserved, IsReservedExceedsOnHand,
    CreatedAtUTC, UpdatedAtUTC
)
SELECT
    i.row_id,
    YEAR(i.snapshot_date) * 10000
        + MONTH(i.snapshot_date) * 100
        + DAY(i.snapshot_date),
    p.ProductKey,
    s.StoreKey,
    w.WarehouseKey,
    i.location_type,
    i.location_id,
    i.on_hand_qty,
    i.reserved_qty,
    i.reorder_level,
    CASE WHEN i.is_negative_on_hand = 1 THEN 1
         WHEN i.is_negative_on_hand = 0 THEN 0 ELSE NULL END,
    CASE WHEN i.is_negative_reserved = 1 THEN 1
         WHEN i.is_negative_reserved = 0 THEN 0 ELSE NULL END,
    CASE WHEN i.is_reserved_exceeds_on_hand = 1 THEN 1
         WHEN i.is_reserved_exceeds_on_hand = 0 THEN 0 ELSE NULL END,
    i.created_at,
    i.updated_at
FROM BharatBazaarLH.silver.inventory AS i
LEFT JOIN gold.DimProduct AS p
    ON i.product_id = p.ProductID
LEFT JOIN gold.DimStore AS s
    ON i.location_type = 'store'
   AND i.location_id = s.StoreID
LEFT JOIN gold.DimWarehouse AS w
    ON i.location_type = 'warehouse'
   AND i.location_id = w.WarehouseID;




SELECT
    COUNT(*) AS TotalRows,
    COUNT(DISTINCT InventoryRowID) AS DistinctInventoryRows,
    SUM(CASE WHEN LocationType = 'store'
              AND StoreKey IS NOT NULL
              AND WarehouseKey IS NULL THEN 1 ELSE 0 END) AS ValidStoreRows,
    SUM(CASE WHEN LocationType = 'warehouse'
              AND WarehouseKey IS NOT NULL
              AND StoreKey IS NULL THEN 1 ELSE 0 END) AS ValidWarehouseRows,
    SUM(CASE WHEN ProductKey IS NULL THEN 1 ELSE 0 END) AS MissingProductKeys
FROM gold.FactInventorySnapshot;
