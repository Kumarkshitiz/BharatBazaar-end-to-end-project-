CREATE TABLE gold.DimProduct
(
    ProductKey  INT           NOT NULL,
    ProductID   VARCHAR(50)   NOT NULL,
    SKU         VARCHAR(100),
    ProductName VARCHAR(255),
    Category    VARCHAR(100),
    Subcategory VARCHAR(100),
    Brand       VARCHAR(100),
    UnitPrice   DECIMAL(18,2),
    UnitCost    DECIMAL(18,2),
    IsActive    BIT
);

INSERT INTO gold.DimProduct
(
    ProductKey, ProductID, SKU, ProductName,
    Category, Subcategory, Brand, UnitPrice, UnitCost, IsActive
)
SELECT
    ROW_NUMBER() OVER (ORDER BY product_id) AS ProductKey,
    product_id,
    sku,
    product_name,
    category,
    subcategory,
    brand,
    TRY_CAST(unit_price AS DECIMAL(18,2)),
    TRY_CAST(unit_cost AS DECIMAL(18,2)),
    CASE
        WHEN LOWER(is_active) IN ('true', '1', 'yes') THEN 1
        WHEN LOWER(is_active) IN ('false', '0', 'no') THEN 0
        ELSE NULL
    END
FROM BharatBazaarLH.silver.products;

SELECT
    COUNT(*) AS TotalProducts,
    COUNT(DISTINCT ProductID) AS DistinctProducts
FROM gold.DimProduct;

SELECT ProductID, ProductName, UnitPrice, UnitCost,
       UnitPrice - UnitCost AS UnitMargin
FROM gold.DimProduct
WHERE UnitPrice < UnitCost;