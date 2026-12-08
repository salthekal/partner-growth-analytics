# Power BI guide: partner growth dashboard

Load these CSVs from `outputs/` (Get Data > Text/CSV):

| Table | Grain | Use |
|---|---|---|
| partner_base_monthly | one row per month | partner base trend |
| partner_scorecard | one row per seller (10+ orders) | scorecard and segment drill-down |
| partner_segments | one row per segment | segment summary |
| order_delivery_review | one row per delivered order | delay and review analysis |
| seller_cohort_retention | cohort x quarter | retention matrix |
| ai_review_themes_sample | one row per sampled review | complaint themes |

Relationship: `order_delivery_review[seller_id]` many-to-one `partner_scorecard[seller_id]` (single direction).

## Measures (DAX)

```DAX
Orders = COUNTROWS(order_delivery_review)
Late % = DIVIDE(CALCULATE([Orders], order_delivery_review[late] = TRUE()), [Orders])
Seller-caused late % =
    DIVIDE(CALCULATE([Orders], order_delivery_review[late] = TRUE(), order_delivery_review[seller_late_handover] = TRUE()),
           CALCULATE([Orders], order_delivery_review[late] = TRUE()))
Avg review = AVERAGE(order_delivery_review[review_score])
Low review % = DIVIDE(CALCULATE(COUNTROWS(order_delivery_review), order_delivery_review[review_score] <= 2),
                      COUNTROWS(FILTER(order_delivery_review, NOT ISBLANK(order_delivery_review[review_score]))))
GMV last 3m = SUM(partner_scorecard[gmv_last_3m])
```

## Pages

1. **Partner base:** line of `active_sellers`, columns of `lapsed_vs_prior_3m`, cards for active sellers and top 10% GMV share.
2. **Delivery promise:** cards for Late %, Seller-caused late %, Avg review; column chart of Avg review by days-late bucket (add a calculated column with the same buckets as `analysis.py`).
3. **Segments:** bar of sellers and GMV by segment; table from `partner_scorecard` with a segment slicer and conditional formatting on `avg_review` and `seller_late_rate`. This is the account manager's call list.
4. **Retention:** matrix of `seller_cohort_retention` with a background colour scale.
5. **Complaints:** bar of `ai_theme` counts next to `keyword_theme` counts; table of comments filtered by theme.

Keep one story per page and put the key number in the page title, for example "1 to 3 days late costs a full star".
