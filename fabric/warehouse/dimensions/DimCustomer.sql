CREATE TABLE gold.DimCustomer
(
    CustomerKey      INT          NOT NULL,
    CustomerID       VARCHAR(50)  NOT NULL,
    FirstName        VARCHAR(100),
    LastName         VARCHAR(100),
    Email            VARCHAR(255),
    Phone            VARCHAR(50),
    City             VARCHAR(100),
    State            VARCHAR(100),
    Segment          VARCHAR(100),
    SignupDate       DATE,
    PreferredChannel VARCHAR(100),
    IsDeleted        BIT
);

INSERT INTO gold.DimCustomer
(
    CustomerKey, CustomerID, FirstName, LastName,
    Email, Phone, City, State, Segment,
    SignupDate, PreferredChannel, IsDeleted
)
SELECT
    ROW_NUMBER() OVER (ORDER BY customer_id) AS CustomerKey,
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    city,
    state,
    segment,
    TRY_CAST(signup_date AS DATE),
    preferred_channel,
    CASE
        WHEN LOWER(is_deleted) IN ('true', '1', 'yes') THEN 1
        WHEN LOWER(is_deleted) IN ('false', '0', 'no') THEN 0
        ELSE NULL
    END
FROM BharatBazaarLH.silver.customers;

SELECT
    COUNT(*) AS TotalCustomers,
    COUNT(DISTINCT CustomerID) AS DistinctCustomers,
    SUM(CASE WHEN Email IS NULL OR LTRIM(RTRIM(Email)) = ''
             THEN 1 ELSE 0 END) AS MissingEmails
FROM gold.DimCustomer;