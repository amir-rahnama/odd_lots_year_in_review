"""Theme timeline: how much airtime each theme got per month.

Metric = keyword mentions per hour of audio that month. Normalizing by airtime
matters because months have different numbers (and lengths) of episodes; "per hour"
is used because it is easy to picture (Odd Lots runs ~10,500 words an hour).
"""
import collections
import csv
import re

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from common import ROOT, duration_minutes, load_transcripts

# Word-boundary regexes. Kept deliberately narrow: generic words ("model", "rates",
# "agents") are left out because they'd match unrelated talk and swamp the signal.
THEMES = {
    "Iran / Hormuz":       r"\biran\w*|\bhormuz\b|\btehran\b",
    "Oil":                 r"\boil\b|\bcrude\b|\bbrent\b|\bopec\b|\bbarrels?\b",
    "AI":                  r"\bai\b|artificial intelligence|\bopenai\b|\banthropic\b|\bchatgpt\b|\bclaude\b|\bllms?\b",
    "Chips / compute":     r"\bnvidia\b|\bgpus?\b|\bcompute\b|data cent(?:er|re)s?|\bsemiconductors?\b|\bjensen\b",
    "Software / SaaS":     r"\bsaas\b|\bsaaspocalypse\b|software compan",
    "Fed":                 r"\bthe fed\b|federal reserve|\bfomc\b|\bwarsh\b|\bpowell\b",
    "Inflation":           r"\binflation\w*\b|\bcpi\b|\bpce\b",
    "Bonds / deficits":    r"\btreasur(?:y|ies)\b|bond yields?|term premium|\bdeficits?\b",
    "Tariffs / trade":     r"\btariffs?\b|trade war|\bieepa\b",
    "China":               r"\bchina\b|\bchinese\b|\bbeijing\b",
    "Private credit":      r"private credit|direct lending",
    "Prediction markets":  r"prediction markets?|\bkalshi\b|\bpolymarket\b",
    "Crypto / tokens":     r"\bbitcoin\b|\bcrypto\w*|\bstablecoins?\b|tokeniz\w+|\bhyperliquid\b",
    "Venezuela":           r"\bvenezuela\w*|\bmaduro\b",
    "Bubble talk":         r"\bbubbles?\b",
    "Recession talk":      r"\brecessions?\b",
}


def main() -> None:
    hours = collections.Counter()
    hits = collections.defaultdict(collections.Counter)
    for t in load_transcripts():
        month = t["episode"]["published"][:7]
        text = t["text"].lower()
        hours[month] += duration_minutes(t) / 60
        for theme, pat in THEMES.items():
            hits[theme][month] += len(re.findall(pat, text))

    months = sorted(hours)
    rate = {th: [hits[th][m] / hours[m] for m in months] for th in THEMES}

    with open(ROOT / "output/themes_by_month.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["theme", *months])
        for th, row in rate.items():
            w.writerow([th, *[f"{v:.1f}" for v in row]])

    # Heatmap, each row scaled to its own max. Otherwise "AI" (huge counts) would
    # wash out every other row and you couldn't see *when* each theme peaked.
    grid = [[v / max(row) if max(row) else 0 for v in row] for row in rate.values()]
    blues = LinearSegmentedColormap.from_list(
        "seq", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.imshow(grid, cmap=blues, aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(months)), [m[5:] for m in months])
    ax.set_yticks(range(len(THEMES)), list(THEMES))
    ax.set_xticks([x - 0.5 for x in range(1, len(months))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(THEMES))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)  # 2px surface gap between cells
    ax.tick_params(which="both", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    for i, row in enumerate(rate.values()):  # label only each row's peak month
        j = max(range(len(row)), key=row.__getitem__)
        ax.text(j, i, f"{row[j]:.0f}", ha="center", va="center", color="white", fontsize=8)
    ax.set_title("Odd Lots 2026: when each theme peaked\n"
                 "shade = share of that theme's own peak; number = mentions per hour of audio at peak",
                 loc="left", fontsize=11, color="#191919")
    ax.set_xlabel("2026 month", color="#666666")
    fig.tight_layout()
    fig.savefig(ROOT / "output/themes_heatmap.png", dpi=160)
    print("wrote output/themes_by_month.csv, output/themes_heatmap.png")


if __name__ == "__main__":
    main()
