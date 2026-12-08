# Partner growth analytics: what keeps marketplace partners growing

A partner growth analysis built on real public data: the **Olist Brazilian e-commerce dataset** (about 99,000 orders, 3,068 sellers, Jan 2017 to Aug 2018).

On Olist, sellers play the part that restaurant partners play on a food delivery platform. They list products, take orders, hand them to a carrier, and customers review them. So I asked the questions a partner growth or partner operations team asks:

1. How fast is the partner base growing, and how many partners drop away?
2. What hurts partner ratings the most, and how much of it is the partner's own fault?
3. Which partners need which action this quarter?
4. What do unhappy customers actually complain about, and can an AI read that better than keyword rules?

## Summary for a manager (one page)

| What I found | Number |
|---|---|
| Active sellers per month | 227 (Jan 2017) to 1,278 (Aug 2018) |
| Sellers who sold in the prior 3 months but not the last 3 | 381 in Aug 2018, up from about 200 a year earlier |
| Share of GMV held by the top 10% of sellers | 66.6% |
| Orders delivered after the promised date | 6.9% |
| Late orders where the seller handed the parcel to the carrier after its own deadline | 27.8% |
| Average review: on time vs late | 4.31 vs 2.27 |
| Share of 1 to 2 star reviews: on time vs late | 8.7% vs 60.9% |
| New sellers still selling 4 quarters later | 38% to 50% depending on cohort |

**What I would do with this:**

- **Protect the promised date first.** Being only 1 to 3 days late drops the average review from 4.31 to 3.29. Past 7 days it falls below 1.7. The customer gives the same low score whether the seller or the carrier caused the delay, so the seller pays for both.
- **Work on the 28% of delays that start with the seller.** These sellers missed their own handover deadline. That is a coaching and alerting problem a partner team can act on, unlike carrier delays.
- **Give each segment its own playbook** (1,213 sellers with 10+ orders):
  - Shrinking (284 sellers, 36% of GMV): account check-in. Note: total GMV also fell 11% in Jun to Aug vs Mar to May, so part of this is the market, not the seller.
  - Quality risk (239 sellers, 19% of GMV): rating under 3.8 or more than 15% late handovers. Coach on dispatch times and listings.
  - Lapsed in the last 3 months (120 sellers, 6% of GMV): win-back contact.
  - Growing (210 sellers, 14% of GMV): keep them growing, check stock and capacity.
- **Fix listings and packing, not only delivery.** In the AI reading of complaints, about half are not about delivery: missing items (15%), wrong item or not as described (13%), damaged (12%), poor quality (8%) and not original (6%).

## Charts

![Partner base](outputs/charts/01_partner_base.png)
![Reviews by days late](outputs/charts/02_review_by_days_late.png)
![Seller cohorts](outputs/charts/03_seller_cohorts.png)
![Segments](outputs/charts/04_segments.png)
![Review themes](outputs/charts/05_review_themes.png)

## Method

- **Window:** orders bought Jan 2017 to Aug 2018 (the months with full data).
- **Active seller:** sold at least one item that month. **Lapsed:** sold in the 3 months before, but not in the last 3.
- **Cohorts:** sellers grouped by the quarter of their first sale. 2018 Q3 has only July and August, so it is left out, and cells that cannot be seen yet are left empty.
- **Who caused a delay:** an order is late when it reached the customer after the date promised at checkout. If the seller handed it to the carrier after the seller's shipping deadline, the delay is counted as seller-caused; otherwise as the carrier leg. Only orders with one seller are used here (about 98% of orders), so each delay belongs to one seller.
- **Segments:** sellers with 10+ delivered orders, comparing GMV in Jun to Aug 2018 with Mar to May 2018. Rules are checked in order: lapsed, inactive, quality risk, shrinking (down more than 30%), growing (up 20% or more), otherwise stable. Every seller and its scores are in `outputs/partner_scorecard.csv`.

## How I built this with AI

I used Claude (an AI assistant) as a pair analyst through the whole project, and I checked its work against the data.

- **Planning the questions.** I described the partner growth role and asked the AI which questions a partner team would ask of this dataset. I kept the four above and dropped the ones the data cannot answer (for example, commission or partner cost).
- **Writing the pandas code.** The AI drafted the cohort, delay and segment code. I reviewed each step and ran sanity checks: monthly totals add up to the full period, every late order gets exactly one cause, and segment sizes add up to 1,213. One fix came from this: the first cohort table showed 0% for quarters that had not happened yet. Those cells now stay empty.
- **Reading customer complaints (the AI part of the analysis).** The 8,689 one and two star reviews with comments are in Portuguese. I took a random sample of 240 and had the AI read each one and give it one theme. I then compared it with simple Portuguese keyword rules (`src/ai_themes.py`):
  - The keyword rules could not place 56 of 240 comments (23%). The AI left 13 (5%) as unclear.
  - The two agreed on 61% of comments. Most disagreements were cases like "I only received one of the two items", which keywords read as a delivery problem and the AI read as an incomplete order.
  - **Check against the data:** of the comments the AI tagged "not delivered or late", 66% belong to orders that really were late. For all other themes it was 8%. Most of the rest were written before the parcel arrived or complain about the carrier's tracking, so the AI reading matches the order data.
- **Writing.** The AI helped draft this README. The numbers come from the scripts, not from the AI.

The labels are stored in `data/ai_review_labels.txt`, so anyone can rerun the scoring without an API key.

## Limits (please read)

- This is Brazilian e-commerce from 2017 and 2018, not food delivery. Restaurant orders are minutes, not days, and partners are judged on prep time rather than handover. The ideas carry over (promise kept, partner-caused vs logistics-caused delay, segment playbooks), the exact numbers do not.
- These are links, not proof of cause. Late orders get worse reviews, but I cannot run an experiment on this data.
- The data has no partner costs, commissions, ads or support tickets, so I cannot measure partner profit or support load.
- The AI labels are one reading of 240 comments by one model, checked by me, not by a second human. A real setup would have two people label a sample to measure agreement.
- Total GMV fell in the last months of the data, so "shrinking" partly reflects the market.

## Run it

```bash
pip install pandas numpy matplotlib
python src/analysis.py     # tables in outputs/
python src/ai_themes.py    # AI vs keyword scoring
python src/charts.py       # charts in outputs/charts/
```

Data: [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0). The CSVs used are in `data/raw/`.

A guide for building the same views in Power BI is in `powerbi/POWERBI_GUIDE.md`.
