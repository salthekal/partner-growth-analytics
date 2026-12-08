"""Score the AI (LLM) theme labels for 240 one- and two-star reviews against simple keyword rules,
and check the "not delivered or late" theme against the delivery data.

How the labels were made: a random sample of 240 one- and two-star reviews with a comment
(random_state=42, out of 8,689) was read by an LLM (Claude), which gave each comment one theme.
The labels are stored in data/ai_review_labels.txt in blocks of 10, in sample order.
No API key is needed to rerun this script; it only scores the stored labels.
"""
import os
import re
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "..", "outputs")

NAMES = {"N": "Not delivered or late", "W": "Wrong item / not as listed",
         "I": "Incomplete order (missing items or parts)", "D": "Damaged or defective",
         "Q": "Poor quality", "F": "Counterfeit / not original",
         "S": "No response, cancellation or refund trouble", "O": "Other / unclear"}

# keyword baseline (Portuguese), first match wins
RULES = [("Not delivered or late", r"n[aã]o (recebi|chegou|foi entregue)|ainda n[aã]o|atras|prazo|demor|entreg"),
         ("Incomplete order (missing items or parts)", r"s[oó] (recebi|veio|chegou)|apenas (1|um|uma)|faltando|faltou|incompleto|metade"),
         ("Counterfeit / not original", r"falsific|original|r[eé]plica|paralel"),
         ("Wrong item / not as listed", r"errad|diferente|outro produto|outra cor|n[aã]o corresponde"),
         ("Damaged or defective", r"defeito|quebrad|danific|avaria|riscad|n[aã]o funciona|amassad"),
         ("Poor quality", r"qualidade|p[eé]ssim"),
         ("No response, cancellation or refund trouble", r"cancel|retorno|resposta|reembolso|estorno")]


def keyword_theme(text):
    t = str(text).lower()
    for name, pat in RULES:
        if re.search(pat, t):
            return name
    return "Other / unclear"


labels = []
for line in open(os.path.join(DATA, "ai_review_labels.txt")):
    if line.strip():
        labels += line.split(":")[1].split()
s = pd.read_csv(os.path.join(DATA, "ai_review_sample.csv"))
assert len(labels) == len(s) == 240
s["ai_theme"] = [NAMES[x] for x in labels]
s["keyword_theme"] = s.review_comment_message.map(keyword_theme)
s.to_csv(os.path.join(OUT, "ai_review_themes_sample.csv"), index=False)

dist = s.ai_theme.value_counts().rename("ai").to_frame().join(s.keyword_theme.value_counts().rename("keywords")).fillna(0).astype(int)
dist["ai_pct"] = (dist.ai / len(s) * 100).round(1)
dist.to_csv(os.path.join(OUT, "ai_review_theme_distribution.csv"))

n = s[s.ai_theme == "Not delivered or late"]
print(dist)
print("agreement AI vs keywords: %.1f%%" % ((s.ai_theme == s.keyword_theme).mean() * 100))
print("keyword rules left as 'Other / unclear': %d of 240" % (s.keyword_theme == "Other / unclear").sum())
print("'Not delivered or late' comments whose order is late in the data: %.1f%%" % (n.late.mean() * 100))
print("all other themes, late in the data: %.1f%%" % (s[s.ai_theme != "Not delivered or late"].late.mean() * 100))
