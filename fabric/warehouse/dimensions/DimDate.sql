CREATE TABLE gold.DimDate
(
    DateKey       INT          NOT NULL,
    FullDate      DATE         NOT NULL,
    DayOfMonth    SMALLINT     NOT NULL,
    DayName       VARCHAR(10)  NOT NULL,
    DayOfWeek     SMALLINT     NOT NULL,
    WeekOfYear    SMALLINT     NOT NULL,
    MonthNumber   SMALLINT     NOT NULL,
    MonthName     VARCHAR(10)  NOT NULL,
    YearMonth     CHAR(7)      NOT NULL,
    QuarterNumber SMALLINT     NOT NULL,
    CalendarYear  SMALLINT     NOT NULL,
    IsWeekend     BIT          NOT NULL
);


WITH
D0 AS (
    SELECT n
    FROM (VALUES
        (0),(1),(2),(3),(4),(5),(6),(7),(8),(9)
    ) AS v(n)
),
Numbers AS (
    SELECT
        a.n + 10 * b.n + 100 * c.n AS n
    FROM D0 a
    CROSS JOIN D0 b
    CROSS JOIN D0 c
),
Dates AS (
    SELECT DATEADD(DAY, n, CAST('2026-07-01' AS DATE)) AS d
    FROM Numbers
    WHERE n < 365
)
INSERT INTO gold.DimDate
(
    DateKey, FullDate, DayOfMonth, DayName, DayOfWeek,
    WeekOfYear, MonthNumber, MonthName, YearMonth,
    QuarterNumber, CalendarYear, IsWeekend
)
SELECT
    YEAR(d) * 10000 + MONTH(d) * 100 + DAY(d),
    d,
    DAY(d),
    DATENAME(WEEKDAY, d),
    (DATEDIFF(DAY, CAST('1900-01-01' AS DATE), d) % 7) + 1,
    DATEPART(ISO_WEEK, d),
    MONTH(d),
    DATENAME(MONTH, d),
    CONCAT(YEAR(d), '-', RIGHT(CONCAT('0', MONTH(d)), 2)),
    DATEPART(QUARTER, d),
    YEAR(d),
    CASE
        WHEN (DATEDIFF(DAY, CAST('1900-01-01' AS DATE), d) % 7) IN (5, 6)
        THEN 1 ELSE 0
    END
FROM Dates;


SELECT
    COUNT(*) AS TotalDates,
    MIN(FullDate) AS FirstDate,
    MAX(FullDate) AS LastDate,
    COUNT(DISTINCT DateKey) AS DistinctDateKeys
FROM gold.DimDate;