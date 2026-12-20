"""Build web-verification worklists from storylines.

Scope (keeps cost proportional to what we want to learn):
  1. checkable, non-vague claims that belong to a recurring storyline, and
  2. any checkable *quantitative forecast* outside storylines (a number is always
     worth grading).
Chunks never split a storyline, so one verifier researches each storyline once and
grades every claim in it against the same facts.
"""
import csv
import json

from common import ROOT

MAX_CHUNK = 40

rows = list(csv.DictReader(open(ROOT / "output/claims_all.csv")))
st = json.load(open(ROOT / "data/storylines.json"))
assign = {int(k): v for k, v in st["assignments"].items()}
names = {s["id"]: s["name"] for s in st["storylines"]}

groups: dict[str, list] = {}
for i, r in enumerate(rows):
    checkable = r["checkable_by_dec_2026"] == "True" and r["specificity"] != "vague"
    if not checkable:
        continue
    sid = assign.get(i)
    if sid is None and not (r["kind"] == "forecast" and r["specificity"] == "quantitative"):
        continue
    key = sid or "standalone_quant_forecasts"
    groups.setdefault(key, []).append({
        "id": str(i), "storyline": names.get(sid, "(standalone forecast)"),
        **{k: r[k] for k in ("date", "speaker", "theme", "subject", "claim", "quote", "horizon", "kind", "specificity")},
    })

# Pack whole storylines into chunks (first-fit by size, largest first).
chunks: list[list] = []
for key, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    items.sort(key=lambda x: x["date"])
    if len(items) > MAX_CHUNK:  # an oversized storyline gets its own chunks
        chunks += [items[k:k + MAX_CHUNK] for k in range(0, len(items), MAX_CHUNK)]
        continue
    for c in chunks:
        if len(c) + len(items) <= MAX_CHUNK:
            c += items
            break
    else:
        chunks.append(list(items))

out = ROOT / "data/verify"
out.mkdir(exist_ok=True)
for old in out.glob("*.json"):
    old.unlink()
for n, c in enumerate(chunks):
    (out / f"chunk_{n:02d}.json").write_text(json.dumps(c, indent=1))
total = sum(len(c) for c in chunks)
print(f"{total} claims to verify in {len(chunks)} chunks; storylines in scope: {len(groups)}")
for n, c in enumerate(chunks):
    print(f"  chunk_{n:02d}: {len(c)} claims | {sorted({x['storyline'][:40] for x in c})[:4]}")
