"""Charts for the README. Run after analysis.py and ai_themes.py."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "outputs")
CH = os.path.join(OUT, "charts")
os.makedirs(CH, exist_ok=True)

BLUE, GREY, RED, INK = "#2a6fdb", "#9aa5b1", "#d1495b", "#1f2933"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(CH, name), dpi=150)
    plt.close(fig)


# 1. partner base
b = pd.read_csv(f"{OUT}/partner_base_monthly.csv")
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(b.month, b.active_sellers, color=BLUE, lw=2, label="Active sellers (sold that month)")
ax.bar(b.month, b.lapsed_vs_prior_3m, color=GREY, label="Lapsed (sold in prior 3 months, not in last 3)")
ax.set_xticks(b.month[::3])
ax.set_ylabel("Sellers")
ax.set_title("Partner base grew from 227 to 1,278 active sellers, but lapses grew with it", loc="left")
ax.legend(frameon=False)
save(fig, "01_partner_base.png")

# 2. review by days late
r = pd.read_csv(f"{OUT}/review_by_days_late.csv")
fig, ax = plt.subplots(figsize=(7, 3.8))
cols = [BLUE] + [RED] * (len(r) - 1)
bars = ax.bar(r.days_late, r.avg_review, color=cols)
for bb, v, n in zip(bars, r.avg_review, r.orders):
    ax.text(bb.get_x() + bb.get_width() / 2, v + 0.05, f"{v:.2f}\n({n:,} orders)", ha="center", fontsize=8)
ax.set_ylim(0, 5)
ax.set_ylabel("Average review (1-5)")
ax.set_xlabel("Days delivered after the promised date")
ax.set_title("Being 1-3 days late already costs a full star", loc="left")
save(fig, "02_review_by_days_late.png")

# 3. cohort retention
c = pd.read_csv(f"{OUT}/seller_cohort_retention.csv", index_col=0)
fig, ax = plt.subplots(figsize=(7, 3.6))
m = np.ma.masked_invalid(c.values)
im = ax.imshow(m, cmap="Blues", vmin=0, vmax=100, aspect="auto")
for i in range(c.shape[0]):
    for j in range(c.shape[1]):
        v = c.values[i, j]
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=8, color="white" if v > 60 else INK)
ax.set_xticks(range(c.shape[1]), [f"Q+{x}" for x in c.columns])
ax.set_yticks(range(c.shape[0]), c.index)
ax.set_xlabel("Quarters after first sale")
ax.set_ylabel("Cohort (first sale)")
ax.set_title("Share of new sellers still selling", loc="left")
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "03_seller_cohorts.png")

# 4. segments
s = pd.read_csv(f"{OUT}/partner_segments.csv")
s["short"] = s.segment.str.split(" \\(").str[0]
s = s.sort_values("share_of_gmv_pct")
fig, ax = plt.subplots(figsize=(8, 3.8))
y = np.arange(len(s))
ax.barh(y + 0.2, s.sellers / s.sellers.sum() * 100, 0.4, color=GREY, label="% of sellers")
ax.barh(y - 0.2, s.share_of_gmv_pct, 0.4, color=BLUE, label="% of GMV")
ax.set_yticks(y, s.short)
ax.set_xlabel("%")
ax.set_title("1,213 sellers with 10+ orders, by segment", loc="left")
ax.legend(frameon=False, loc="lower right")
save(fig, "04_segments.png")

# 5. AI themes vs keyword rules
t = pd.read_csv(f"{OUT}/ai_review_theme_distribution.csv", index_col=0).sort_values("ai")
fig, ax = plt.subplots(figsize=(8, 3.8))
y = np.arange(len(t))
ax.barh(y + 0.2, t.keywords, 0.4, color=GREY, label="Keyword rules")
ax.barh(y - 0.2, t.ai, 0.4, color=BLUE, label="AI (LLM) reading")
ax.set_yticks(y, t.index)
ax.set_xlabel("Reviews (sample of 240 one- and two-star comments)")
ax.set_title("What unhappy customers complain about", loc="left")
ax.legend(frameon=False, loc="lower right")
save(fig, "05_review_themes.png")
print("charts:", sorted(os.listdir(CH)))
