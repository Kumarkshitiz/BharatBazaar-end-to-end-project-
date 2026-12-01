CREATE TABLE gold.DimStore
(
    StoreKey     INT          NOT NULL,
    StoreID      VARCHAR(50)  NOT NULL,
    StoreName    VARCHAR(200),
    City         VARCHAR(100),
    State        VARCHAR(100),
    Region       VARCHAR(100),
    StoreType    VARCHAR(100),
    WarehouseID  VARCHAR(50),
    OpenedDate   DATE,
    ManagerName  VARCHAR(200)
);

INSERT INTO gold.DimStore
(
    StoreKey, StoreID, StoreName, City, State,
    Region, StoreType, WarehouseID, OpenedDate, ManagerName
)
SELECT
    ROW_NUMBER() OVER (ORDER BY store_id) AS StoreKey,
    store_id,
    store_name,
    city,
    state,
    region,
    store_type,
    warehouse_id,
    TRY_CAST(opened_date AS DATE),
    manager_name
FROM BharatBazaarLH.silver.stores;

SELECT
    COUNT(*) AS TotalStores,
    COUNT(DISTINCT StoreID) AS DistinctStores
FROM gold.DimStore;