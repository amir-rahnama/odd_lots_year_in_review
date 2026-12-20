"""Build output/odd_lots_2026.html: a self-contained, offline HTML story.

All data is embedded as one JSON blob; the page renders it with vanilla JS/SVG.
"""
import csv
import glob
import json

from common import ROOT

# ---- "Reality" series for the chapter charts --------------------------------
# Hand-entered from the outcomes the verification agents recorded (see
# output/scorecard.csv). These are sparse key points, not full daily series, and
# the page says so. Never interpolate between them as if it were data.
REALITY = {
    "brent": {
        "label": "Brent crude futures, $/bbl (key points)",
        "points": [["2026-01-07", 61, "Early January, ~$61"],
                   ["2026-03-08", 100, "Above $100 a week into the war"],
                   ["2026-03-27", 118, "Late-March peak, ~$118"],
                   ["2026-04-08", 95, "Ceasefire: down 13% to ~$95"],
                   ["2026-04-30", 126, "Touched $126.41, wartime high"],
                   ["2026-07-02", 68.5, "$68.53 after the June 17 memorandum"],
                   ["2026-07-23", 100, "Back above $100 as truce frays"],
                   ["2026-09-15", 109, "Second peak, $109"],
                   ["2026-12-15", 82.6, "December low, $82.57"],
                   ["2026-12-18", 90, "Dec 18, ~$90"]],
        "extra": [["2026-04-07", 144.4, "Physical Dated Brent record, $144.42"]],
        "refs": [[200, "Johnston (Mar 10): $200+ if Hormuz stays shut"],
                 [150, "Blas (May 18): $150+ needed to force a deal"]],
        "domain": [40, 215], "fmt": "$",
    },
}

# ---- Curated "called it" highlights (matched by speaker + date + keyword) ----
CALLED_IT = [
    ("Ray Wang", "2026-02-16", "shortage"),
    ("Javier Blas", "2026-04-01", "few more weeks"),
    ("Gregory Brew", "2026-01-07", "Israel"),
    ("Ryan Petersen", "2026-02-27", "refunds"),
    ("Lev Menand", "2026-01-12", "June"),
    ("Nicholas Snyder", "2026-03-27", "not yet hit"),
    ("Charlie McElligott", "2026-02-06", "spreads"),
    ("Tracy Alloway", "2026-07-15", "first of many"),
    ("Joel Becker", "2026-04-25", "doubling"),
    ("James Bosworth", "2026-04-24", "Lula"),
]


def main() -> None:
    sc = list(csv.DictReader(open(ROOT / "output/scorecard.csv")))
    all_claims = list(csv.DictReader(open(ROOT / "output/claims_all.csv")))
    summary = json.load(open(ROOT / "output/scorecard_summary.json"))
    fun = json.load(open(ROOT / "output/fun_stats.json"))
    st = json.load(open(ROOT / "data/storylines.json"))
    desc = {s["name"]: s["description"] for s in st["storylines"]}

    with open(ROOT / "output/themes_by_month.csv") as f:
        r = list(csv.reader(f))
    themes = {"months": r[0][1:], "rows": [{"theme": x[0], "values": [float(v) for v in x[1:]]} for x in r[1:]]}

    claims = [{"s": c["storyline"], "d": c["date"], "sp": c["speaker"], "role": c["speaker_role"],
               "t": c["title"], "c": c["claim"], "q": c["quote"], "v": c["verdict"],
               "o": c["outcome"], "why": c["reasoning"], "src": c["sources"].split()[:3],
               "h": c["horizon"], "k": c["kind"],
               # theme (the extraction taxonomy) lets the page group claims under heatmap topics
               "th": all_claims[int(c["idx"])]["theme"]} for c in sc]

    def find(sp, d, kw):
        for i, c in enumerate(claims):
            if c["sp"] == sp and c["d"] == d and kw.lower() in c["c"].lower() and c["v"] in ("right", "mostly_right"):
                return i
        raise SystemExit(f"CALLED_IT match not found: {sp} {d} {kw}")

    moments, analogies = [], []
    for f in sorted(glob.glob(str(ROOT / "data/claims/*.json"))):
        ep = json.load(open(f))
        if ep.get("funny_moment") and ep["funny_moment"].get("quote"):
            moments.append({"q": ep["funny_moment"]["quote"], "ctx": ep["funny_moment"].get("context", ""),
                            "t": ep["title"], "d": ep["date"]})
        if ep.get("best_analogy") and ep["best_analogy"].get("quote"):
            analogies.append({"q": ep["best_analogy"]["quote"], "sp": ep["best_analogy"].get("speaker", ""),
                              "t": ep["title"], "d": ep["date"]})

    data = {
        "stats": {"episodes": fun["episodes"], "hours": fun["hours"], "words": fun["words"],
                  "claims": len(all_claims), "graded": summary["total_graded"],
                  "score": summary["overall_score"][0], "scored": summary["overall_score"][1],
                  "storylines": len(st["storylines"]), "verdicts": summary["verdicts"]},
        "themes": themes,
        "storylines": [{**s, "desc": desc.get(s["storyline"], "")} for s in summary["storylines"]],
        "claims": claims,
        "called": [find(*c) for c in CALLED_IT],
        "reality": REALITY,
        "moments": moments, "analogies": analogies,
        "speakers": summary["speakers_3plus"],
    }

    # "</" inside a <script> block would end it early; escape it.
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = (ROOT / "scripts/story_template.html").read_text().replace("/*__DATA__*/null", blob)
    out = ROOT / "output/odd_lots_2026.html"
    out.write_text(html)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB); {len(claims)} claims, "
          f"{len(moments)} funny moments, {len(analogies)} analogies")


if __name__ == "__main__":
    main()
