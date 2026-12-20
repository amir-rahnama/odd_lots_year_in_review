"""Write a compact, one-line-per-claim listing for the storyline clustering agent.

Only short fields go in (no quotes or summaries), so all ~1,500 claims fit in one
agent's context and it can see the whole year at once. That's the point: storylines
are only visible when every episode is in view together.
"""
import csv

from common import ROOT

rows = list(csv.DictReader(open(ROOT / "output/claims_all.csv")))
with open(ROOT / "data/storyline_input.tsv", "w") as f:
    f.write("idx\tdate\ttheme\tsubject\tspeaker\tclaim\n")
    for i, r in enumerate(rows):
        claim = r["claim"].replace("\t", " ").replace("\n", " ")[:160]
        f.write(f'{i}\t{r["date"]}\t{r["theme"]}\t{r["subject"]}\t{r["speaker"]}\t{claim}\n')
print(len(rows), "claims -> data/storyline_input.tsv")
