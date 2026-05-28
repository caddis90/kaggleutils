# Sales Performance Dashboard

## Overview

This dashboard summarises quarterly sales performance across regions and product lines.

---

<!-- data: sales_data.csv -->

<!-- columns: 3 -->
> metric: Total Revenue | $4.2M | +12%
> metric: Orders | 18,450 | +5%
> metric: Avg Order Value | $227 | +7%
<!-- endcolumns -->

---

## Filters

<!-- filter: Region type=select -->
<!-- filter: Category type=multi -->
<!-- filter: Quarter type=select -->

---

## Revenue by Region

<!-- chart: bar x=Region y=Revenue title=Revenue by Region -->

## Monthly Trend

<!-- chart: line x=Month y=Revenue title=Monthly Revenue Trend -->

---

## Top Products

| Product        | Units Sold | Revenue  | Growth |
|----------------|-----------|----------|--------|
| Widget Alpha   | 3,200      | $512,000 | +18%   |
| Widget Beta    | 2,100      | $378,000 | +9%    |
| Gadget Pro     | 1,850      | $296,000 | +22%   |
| Gadget Lite    | 1,400      | $168,000 | -3%    |

---

## Regional Breakdown

### North Region

Revenue for the North region grew 15% year-over-year, driven by strong enterprise
sales in Q3 and Q4.

<!-- chart: area x=Month y=Revenue title=North Region Trend -->

### South Region

The South region saw moderate growth of 8%, with consumer sales outperforming
the enterprise segment.

---

## Notes

> Strong Q4 performance was influenced by end-of-year promotions.
> Full raw data is available in the data warehouse.

```sql
SELECT region, SUM(revenue) AS total
FROM sales
GROUP BY region
ORDER BY total DESC;
```
