-- 1. Top 5 funds by latest AUM
SELECT df.scheme_name, fa.aum_crore, fa.aum_date
FROM fact_aum fa
JOIN dim_fund df ON df.fund_key = fa.fund_key
ORDER BY fa.aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month
SELECT df.scheme_name,
       dd.year,
       dd.month,
       ROUND(AVG(fn.nav), 4) AS avg_monthly_nav
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
JOIN dim_date dd ON dd.date_key = fn.date_key
GROUP BY df.scheme_name, dd.year, dd.month
ORDER BY df.scheme_name, dd.year, dd.month;

-- 3. SIP YoY growth
SELECT dd.year,
       ROUND(SUM(ft.amount), 2) AS sip_amount,
       ROUND(
         100.0 * (
           SUM(ft.amount) - LAG(SUM(ft.amount)) OVER (ORDER BY dd.year)
         ) / NULLIF(LAG(SUM(ft.amount)) OVER (ORDER BY dd.year), 0),
         2
       ) AS sip_yoy_growth_pct
FROM fact_transactions ft
JOIN dim_date dd ON dd.date_key = ft.date_key
WHERE ft.transaction_type = 'SIP'
GROUP BY dd.year
ORDER BY dd.year;

-- 4. Transactions by state
SELECT state,
       COUNT(*) AS transaction_count,
       ROUND(SUM(amount), 2) AS total_amount
FROM fact_transactions
GROUP BY state
ORDER BY total_amount DESC;

-- 5. Funds with expense_ratio < 1%
SELECT df.scheme_name,
       fp.expense_ratio_pct,
       fp.performance_date
FROM fact_performance fp
JOIN dim_fund df ON df.fund_key = fp.fund_key
WHERE fp.expense_ratio_pct < 1
ORDER BY fp.expense_ratio_pct ASC, df.scheme_name;

-- 6. Latest NAV by fund
SELECT df.scheme_name,
       MAX(fn.date) AS latest_nav_date,
       ROUND(MAX(CASE WHEN fn.date = latest.latest_date THEN fn.nav END), 5) AS latest_nav
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
JOIN (
    SELECT fund_key, MAX(date) AS latest_date
    FROM fact_nav
    GROUP BY fund_key
) latest ON latest.fund_key = fn.fund_key
GROUP BY df.scheme_name
ORDER BY df.scheme_name;

-- 7. Funds with imputed NAV days
SELECT df.scheme_name,
       SUM(CASE WHEN fn.is_imputed = 1 THEN 1 ELSE 0 END) AS imputed_days
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
GROUP BY df.scheme_name
ORDER BY imputed_days DESC, df.scheme_name;

-- 8. Average 1Y return by scheme category
SELECT df.scheme_category,
       ROUND(AVG(fp.return_365d_pct), 2) AS avg_1y_return_pct
FROM fact_performance fp
JOIN dim_fund df ON df.fund_key = fp.fund_key
GROUP BY df.scheme_category
ORDER BY avg_1y_return_pct DESC;

-- 9. Funds flagged with performance anomalies
SELECT df.scheme_name,
       fp.performance_date,
       fp.anomaly_reason
FROM fact_performance fp
JOIN dim_fund df ON df.fund_key = fp.fund_key
WHERE fp.anomaly_flag = 1
ORDER BY df.scheme_name;

-- 10. Monthly NAV volatility by fund
SELECT df.scheme_name,
       dd.year,
       dd.month,
       ROUND(MAX(fn.nav) - MIN(fn.nav), 4) AS monthly_nav_range
FROM fact_nav fn
JOIN dim_fund df ON df.fund_key = fn.fund_key
JOIN dim_date dd ON dd.date_key = fn.date_key
GROUP BY df.scheme_name, dd.year, dd.month
ORDER BY monthly_nav_range DESC, df.scheme_name, dd.year, dd.month;
