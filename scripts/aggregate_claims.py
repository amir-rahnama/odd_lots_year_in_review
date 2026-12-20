"""Merge per-episode claim files into theme timelines and a verification worklist.

Outputs:
  output/claims_all.csv           every claim, one row each
  output/theme_threads.json       theme -> subject -> chronological list of claims
  data/verify/<theme>.json        checkable forecasts/theses per theme, for the
                                  web-verification agents
"""
import collections
import csv
import glob
import json
import re

from common import ROOT

CHUNK = 35  # claims per verification agent


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", (s or "").lower())).strip()

FIELDS = ["date", "title", "speaker", "speaker_role", "theme", "subject", "kind",
          "specificity", "horizon", "checkable_by_dec_2026", "claim", "quote",
          "quote_verified", "slug"]


def main() -> None:
    rows, bad = [], []
    for f in sorted(glob.glob(str(ROOT / "data/claims/*.json"))):
        try:
            ep = json.load(open(f))
        except json.JSONDecodeError:
            bad.append(f)
            continue
        # Guard against invented quotes: the quote must appear in the transcript
        # (compared after lowercasing and stripping punctuation/whitespace).
        transcript = norm((ROOT / "data/text" / f'{ep["slug"]}.txt').read_text())
        for c in ep.get("claims", []):
            rows.append({**{k: c.get(k) for k in FIELDS}, "date": ep["date"],
                         "title": ep["title"], "slug": ep["slug"],
                         "quote_verified": norm(c.get("quote")) in transcript})

    with open(ROOT / "output/claims_all.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    threads = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in sorted(rows, key=lambda r: r["date"]):
        threads[r["theme"]][r["subject"]].append(
            {k: r[k] for k in ("date", "speaker", "kind", "claim", "horizon", "specificity")})
    (ROOT / "output/theme_threads.json").write_text(json.dumps(threads, indent=1))

    # Worklist: checkable claims only, vague ones dropped (nothing to grade).
    (ROOT / "data/verify").mkdir(exist_ok=True)
    work = collections.defaultdict(list)
    for i, r in enumerate(rows):
        if r["checkable_by_dec_2026"] and r["specificity"] != "vague":
            work[r["theme"]].append({"id": f'{r["slug"]}#{i}', **r})
    for old in (ROOT / "data/verify").glob("*.json"):
        old.unlink()
    for theme, items in work.items():
        # Sort by subject so each chunk holds whole subjects where possible: the
        # verifier researches a subject once and grades all its claims together.
        items.sort(key=lambda i: (i["subject"], i["date"]))
        for k in range(0, len(items), CHUNK):
            name = f"{theme}_{k // CHUNK}.json"
            (ROOT / "data/verify" / name).write_text(json.dumps(items[k:k + CHUNK], indent=1))

    unverified = sum(not r["quote_verified"] for r in rows)
    print(f"quotes not found verbatim: {unverified}/{len(rows)}")
    print(f"{len(rows)} claims from {len(glob.glob(str(ROOT / 'data/claims/*.json')))} episodes; bad files: {bad}")
    for theme, items in sorted(work.items(), key=lambda kv: -len(kv[1])):
        subjects = collections.Counter(i["subject"] for i in items)
        print(f"  {theme:22s} {len(items):4d} checkable | top subjects: {subjects.most_common(3)}")


if __name__ == "__main__":
    main()
