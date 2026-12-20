"""Join verdicts back onto claims and storylines; produce the scorecard outputs.

Scoring: graded verdicts map to points (right=1 ... wrong=0). Verdicts that say
nothing about the forecaster's skill (condition_not_met, too_early, unverifiable)
are excluded from scores but still reported, because "the condition never happened"
is itself an interesting outcome.
"""
import collections
import csv
import glob
import json

import matplotlib.pyplot as plt

from common import ROOT

POINTS = {"right": 1.0, "mostly_right": 0.75, "mixed": 0.5, "mostly_wrong": 0.25, "wrong": 0.0}
GRADED = list(POINTS)
NOT_SCORED = ["condition_not_met", "too_early", "unverifiable"]
# Diverging palette: blue = right, red = wrong, gray midpoint = mixed.
COLORS = {"right": "#1b64be", "mostly_right": "#84b9f3", "mixed": "#d9d9d9",
          "mostly_wrong": "#f4a3a3", "wrong": "#c93a3b"}


def main() -> None:
    rows = list(csv.DictReader(open(ROOT / "output/claims_all.csv")))
    st = json.load(open(ROOT / "data/storylines.json"))
    names = {s["id"]: s["name"] for s in st["storylines"]}
    assign = st["assignments"]

    verdicts = {}
    for f in sorted(glob.glob(str(ROOT / "data/verified/*.json"))):
        for v in json.load(open(f)):
            verdicts[str(v["id"])] = v

    # Human review overrides (data/overrides.json): kept in a file rather than editing
    # agent output, so every manual change is visible and has a stated reason.
    overrides = json.load(open(ROOT / "data/overrides.json"))
    for idx, o in overrides.items():
        if idx in verdicts:
            verdicts[idx] = {**verdicts[idx], "verdict": o["verdict"],
                             "reasoning": f'[override] {o["note"]} (agent said: {verdicts[idx]["verdict"]})'}

    graded = []
    for idx, v in verdicts.items():
        r = rows[int(idx)]
        graded.append({**r, "idx": idx, "storyline": names.get(assign.get(idx), "(standalone forecast)"),
                       "verdict": v.get("verdict"), "outcome": v.get("outcome"),
                       "reasoning": v.get("reasoning"), "sources": " ".join(v.get("sources", []))})
    graded.sort(key=lambda g: (g["storyline"], g["date"]))

    fields = ["storyline", "date", "speaker", "speaker_role", "title", "subject", "kind", "specificity",
              "horizon", "claim", "quote", "verdict", "outcome", "reasoning", "sources", "idx"]
    with open(ROOT / "output/scorecard.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(graded)

    def score(items):
        pts = [POINTS[i["verdict"]] for i in items if i["verdict"] in POINTS]
        return (round(sum(pts) / len(pts), 2) if pts else None), len(pts)

    by_story = collections.defaultdict(list)
    by_speaker = collections.defaultdict(list)
    by_role = collections.defaultdict(list)
    by_kind = collections.defaultdict(list)
    for g in graded:
        by_story[g["storyline"]].append(g)
        by_role[g["speaker_role"]].append(g)
        by_kind[f'{g["kind"]}/{g["specificity"]}'].append(g)
        if g["speaker"] and g["speaker"].lower() != "unclear":
            by_speaker[g["speaker"]].append(g)

    summary = {
        "total_graded": len(graded),
        "verdicts": dict(collections.Counter(g["verdict"] for g in graded)),
        "overall_score": score(graded),
        "by_role": {k: score(v) for k, v in by_role.items()},
        "by_kind": {k: score(v) for k, v in by_kind.items()},
        "storylines": sorted(
            [{"storyline": k, "score": score(v)[0], "n_scored": score(v)[1], "n": len(v),
              "verdicts": dict(collections.Counter(i["verdict"] for i in v)),
              "first": v[0]["date"], "last": v[-1]["date"]} for k, v in by_story.items()],
            key=lambda s: (s["score"] is None, -(s["score"] or 0))),
        "speakers_3plus": sorted(
            [{"speaker": k, "score": score(v)[0], "n_scored": score(v)[1]}
             for k, v in by_speaker.items() if score(v)[1] >= 3],
            key=lambda s: -s["score"]),
    }
    (ROOT / "output/scorecard_summary.json").write_text(json.dumps(summary, indent=1))

    # Chart: verdict mix per storyline (100% stacked horizontal bars), scored claims only.
    stories = [s for s in summary["storylines"] if s["n_scored"] >= 4]
    stories.sort(key=lambda s: s["score"])
    fig, ax = plt.subplots(figsize=(12, 0.36 * len(stories) + 1.6))
    for y, s in enumerate(stories):
        left = 0.0
        for v in GRADED:
            share = s["verdicts"].get(v, 0) / s["n_scored"]
            if share:
                ax.barh(y, share, left=left, color=COLORS[v], edgecolor="white", linewidth=1.5, height=0.72)
                left += share
        ax.text(1.01, y, f'{s["score"]:.2f}  (n={s["n_scored"]})', va="center", fontsize=8, color="#666666")
    ax.set_yticks(range(len(stories)), [s["storyline"][:70] for s in stories], fontsize=8)
    ax.set_xlim(0, 1.13)
    ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"], color="#666666", fontsize=8)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[v]) for v in GRADED]
    ax.legend(handles, [v.replace("_", " ") for v in GRADED], ncol=5, loc="lower center",
              bbox_to_anchor=(0.45, 1.0), frameon=False, fontsize=8)
    ax.set_title("Odd Lots 2026: how each storyline's calls turned out\n"
                 "share of graded claims by verdict; right column = score (right=1 … wrong=0)",
                 loc="left", fontsize=11, color="#191919", pad=28)
    fig.tight_layout()
    fig.savefig(ROOT / "output/storyline_scorecard.png", dpi=160)

    print(json.dumps({k: summary[k] for k in ("total_graded", "verdicts", "overall_score", "by_role", "by_kind")}, indent=1))
    print("\nstorylines:")
    for s in summary["storylines"]:
        print(f'  {s["score"]}  n={s["n_scored"]}/{s["n"]}  {s["storyline"][:70]}  {s["verdicts"]}')
    print("\nspeakers (>=3 scored):")
    for s in summary["speakers_3plus"]:
        print(f'  {s["score"]}  n={s["n_scored"]}  {s["speaker"]}')


if __name__ == "__main__":
    main()
