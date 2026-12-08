"""Partner growth analytics on the real Olist marketplace data (Brazil, 2016-2018).

Sellers on Olist play the role restaurant partners play on a delivery platform: they list,
take orders, hand goods to a carrier and are judged by customers in reviews. The questions are
the ones a partner growth team asks: how many partners are active and growing, who is slipping
away, what drives partner ratings, and which partners need which action.

Analysis window: Jan 2017 - Aug 2018 (months with full data). Orders with one seller only are
used for anything that links a review or a delay to a seller (97.9% of orders).
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "data", "raw")
OUT = os.path.join(HERE, "..", "outputs")
os.makedirs(OUT, exist_ok=True)

o = pd.read_csv(f"{RAW}/olist_orders_dataset.csv", parse_dates=["order_purchase_timestamp", "order_approved_at",
                "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"])
it = pd.read_csv(f"{RAW}/olist_order_items_dataset.csv", parse_dates=["shipping_limit_date"])
rv = pd.read_csv(f"{RAW}/olist_order_reviews_dataset.csv", parse_dates=["review_creation_date"])
sel = pd.read_csv(f"{RAW}/olist_sellers_dataset.csv")
pr = pd.read_csv(f"{RAW}/olist_products_dataset.csv")
tr = pd.read_csv(f"{RAW}/product_category_name_translation.csv")

START, END = pd.Timestamp("2017-01-01"), pd.Timestamp("2018-09-01")
o = o[(o.order_purchase_timestamp >= START) & (o.order_purchase_timestamp < END)]
o["month"] = o.order_purchase_timestamp.dt.to_period("M")
it = it[it.order_id.isin(o.order_id)]
it["gmv"] = it.price + it.freight_value

# ------------------------------------------------------------ 1. partner base: active, new, lapsed
first = it.merge(o[["order_id", "month"]], on="order_id")
sm = first.groupby(["seller_id", "month"]).gmv.sum().reset_index()
months = pd.period_range("2017-01", "2018-08", freq="M")
first_month = sm.groupby("seller_id").month.min()
rows = []
for m in months:
    active = set(sm[sm.month == m].seller_id)
    last3 = set(sm[(sm.month > m - 3) & (sm.month <= m)].seller_id)
    prev3 = set(sm[(sm.month > m - 6) & (sm.month <= m - 3)].seller_id)
    rows.append(dict(month=str(m), active_sellers=len(active), new_sellers=int((first_month == m).sum()),
                     active_last_3m=len(last3), lapsed_vs_prior_3m=len(prev3 - last3),
                     gmv=round(sm[sm.month == m].gmv.sum())))
base = pd.DataFrame(rows)
base.to_csv(f"{OUT}/partner_base_monthly.csv", index=False)

# concentration
gmv_s = it.groupby("seller_id").gmv.sum().sort_values(ascending=False)
top10 = gmv_s.head(int(len(gmv_s) * 0.10)).sum() / gmv_s.sum()

# ------------------------------------------------------------ 2. seller cohorts (quarter of first sale)
sm["q"] = sm.month.dt.asfreq("Q")
fq = sm.groupby("seller_id").q.min().rename("cohort")
cq = sm.merge(fq, on="seller_id")
cq["age_q"] = (cq.q - cq.cohort).apply(lambda x: x.n)
coh = cq.groupby(["cohort", "age_q"]).seller_id.nunique().unstack(fill_value=0)
coh_ret = (coh.div(coh[0], axis=0) * 100).round(1)
# 2018Q3 only has Jul-Aug data, so a cell is only shown when its quarter is 2018Q2 or earlier.
# Cells that cannot be observed yet are left empty (NaN), not 0.
LAST_FULL_Q = pd.Period("2018Q2", freq="Q")
for c in coh_ret.index:
    for a in coh_ret.columns:
        if c + a > LAST_FULL_Q:
            coh_ret.loc[c, a] = np.nan
coh_ret = coh_ret[coh_ret.index <= LAST_FULL_Q].dropna(axis=1, how="all")
coh_ret.index = coh_ret.index.astype(str)
coh_ret.to_csv(f"{OUT}/seller_cohort_retention.csv")

# ------------------------------------------------------------ 3. delays: who caused them, and what they do to ratings
single = it.groupby("order_id").seller_id.nunique()
single = single[single == 1].index
oi = it[it.order_id.isin(single)].groupby("order_id").agg(seller_id=("seller_id", "first"),
                                                          shipping_limit=("shipping_limit_date", "max"),
                                                          gmv=("gmv", "sum"), freight=("freight_value", "sum"),
                                                          items=("order_item_id", "count"))
d = o[o.order_status == "delivered"].merge(oi, on="order_id")
d = d.dropna(subset=["order_delivered_customer_date", "order_delivered_carrier_date"])
d["late"] = d.order_delivered_customer_date.dt.normalize() > d.order_estimated_delivery_date
d["seller_late_handover"] = d.order_delivered_carrier_date > d.shipping_limit
d["days_late"] = (d.order_delivered_customer_date.dt.normalize() - d.order_estimated_delivery_date).dt.days.clip(lower=0)
r1 = rv.sort_values("review_creation_date").drop_duplicates("order_id", keep="last")[["order_id", "review_score", "review_comment_message"]]
d = d.merge(r1, on="order_id", how="left")
d["cause"] = np.select([d.late & d.seller_late_handover, d.late & ~d.seller_late_handover],
                       ["Late: seller handed over late", "Late: carrier leg"], "On time")
score_by = d.groupby("cause").agg(orders=("order_id", "count"), avg_review=("review_score", "mean"),
                                  share_1_2_star=("review_score", lambda s: (s <= 2).mean() * 100)).round(2)
score_by.to_csv(f"{OUT}/review_by_delivery_outcome.csv")
bucket = pd.cut(d.days_late, [-1, 0, 3, 7, 14, 1000], labels=["On time", "1-3 days late", "4-7", "8-14", "15+"])
score_days = d.groupby(bucket, observed=True).agg(orders=("order_id", "count"), avg_review=("review_score", "mean")).round(2)
score_days.to_csv(f"{OUT}/review_by_days_late.csv")
d[["order_id", "seller_id", "order_purchase_timestamp", "late", "seller_late_handover", "days_late", "review_score",
   "review_comment_message"]].to_csv(f"{OUT}/order_delivery_review.csv", index=False)

# ------------------------------------------------------------ 4. partner health score and segments
last_m = pd.Period("2018-08", "M")
recent = sm[sm.month > last_m - 3].groupby("seller_id").gmv.sum()           # Jun-Aug 2018
prior = sm[(sm.month > last_m - 6) & (sm.month <= last_m - 3)].groupby("seller_id").gmv.sum()   # Mar-May 2018
ps = d.groupby("seller_id").agg(orders=("order_id", "count"), avg_review=("review_score", "mean"),
                                late_rate=("late", "mean"), seller_late_rate=("seller_late_handover", "mean"))
ps = ps.join(recent.rename("gmv_last_3m")).join(prior.rename("gmv_prior_3m")).fillna({"gmv_last_3m": 0, "gmv_prior_3m": 0})
ps = ps.join(gmv_s.rename("gmv_total"))
ps["growth"] = np.where(ps.gmv_prior_3m > 0, ps.gmv_last_3m / ps.gmv_prior_3m - 1, np.nan)
elig = ps[ps.orders >= 10].copy()                     # enough orders to judge
elig["segment"] = np.select(
    [(elig.gmv_last_3m == 0) & (elig.gmv_prior_3m > 0),
     (elig.gmv_last_3m == 0),
     (elig.avg_review < 3.8) | (elig.seller_late_rate > 0.15),
     (elig.growth < -0.3),
     (elig.growth >= 0.2)],
    ["Lapsed in last 3 months (win back)", "Inactive since before Mar 2018",
     "Quality risk (rating < 3.8 or >15% late handovers)", "Shrinking (GMV down > 30%)", "Growing (GMV up 20%+)"],
    "Stable")
seg = elig.groupby("segment").agg(sellers=("orders", "size"), gmv_total=("gmv_total", "sum"),
                                  gmv_last_3m=("gmv_last_3m", "sum"), avg_review=("avg_review", "mean"),
                                  seller_late_rate=("seller_late_rate", "mean")).round(3)
seg["share_of_gmv_pct"] = (seg.gmv_total / elig.gmv_total.sum() * 100).round(1)
seg.to_csv(f"{OUT}/partner_segments.csv")
elig.round(3).to_csv(f"{OUT}/partner_scorecard.csv")

# ------------------------------------------------------------ summary
late_share = d.late.mean() * 100
seller_caused = (d.late & d.seller_late_handover).sum() / d.late.sum() * 100
S = {
    "Orders in window (Jan 2017 - Aug 2018)": len(o),
    "Sellers with sales": int(it.seller_id.nunique()),
    "GMV incl. freight (BRL)": round(it.gmv.sum()),
    "Top 10% of sellers: share of GMV (%)": round(top10 * 100, 1),
    "Active sellers Jan 2017 -> Aug 2018": f"{base.active_sellers.iloc[0]} -> {base.active_sellers.iloc[-1]}",
    "Delivered single-seller orders analysed": len(d),
    "Delivered late vs promised date (%)": round(late_share, 1),
    "Late orders where the seller handed over after its deadline (%)": round(seller_caused, 1),
    "Average review: on time / late (seller) / late (carrier)": " / ".join(f"{score_by.loc[c,'avg_review']:.2f}" for c in ["On time", "Late: seller handed over late", "Late: carrier leg"]),
    "1-2 star share: on time vs late (%)": f"{score_by.loc['On time','share_1_2_star']:.1f} vs {d[d.late].review_score.le(2).mean()*100:.1f}",
    "Sellers with 10+ orders scored": len(elig),
}
pd.Series(S).to_csv(f"{OUT}/summary.csv", header=["value"])
pd.set_option("display.width", 200)
for k, v in S.items():
    print(f"{k}: {v}")
print(score_by); print(score_days); print(seg); print(coh_ret.iloc[:, :5])
print(base.tail(6))
