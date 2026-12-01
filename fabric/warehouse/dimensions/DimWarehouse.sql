CREATE TABLE gold.DimWarehouse
(
    WarehouseKey INT          NOT NULL,
    WarehouseID  VARCHAR(50)  NOT NULL,
    WarehouseName VARCHAR(200),
    City         VARCHAR(100),
    State        VARCHAR(100),
    Region       VARCHAR(100),
    OpenedDate   DATE
);

INSERT INTO gold.DimWarehouse
(
    WarehouseKey, WarehouseID, WarehouseName,
    City, State, Region, OpenedDate
)
SELECT
    ROW_NUMBER() OVER (ORDER BY warehouse_id) AS WarehouseKey,
    warehouse_id,
    name,
    city,
    state,
    region,
    TRY_CAST(opened_date AS DATE)
FROM BharatBazaarLH.silver.warehouses;

SELECT
    COUNT(*) AS TotalWarehouses,
    COUNT(DISTINCT WarehouseID) AS DistinctWarehouses
FROM gold.DimWarehouse;