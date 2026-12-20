"""Fun stats. All keyword/arithmetic: no LLM.

Caveat baked into the output: transcripts have no speaker labels, so per-episode
numbers mix hosts and guests. Because Joe and Tracy are in (almost) every episode,
the *differences between episodes* are mostly driven by the guest.
"""
import collections
import json
import re

from common import ROOT, duration_minutes, load_transcripts

FILLERS = {"you know": r"\byou know\b", "sort of": r"\bsort of\b", "kind of": r"\bkind of\b",
           "I mean": r"\bi mean\b", "right?": r"\bright\?", "totally": r"\btotally\b"}
FOODS = r"\b(?:pizza|burgers?|tacos?|sandwich\w*|steak|sushi|pasta|tomato\w*|coffee|beer|wine|" \
        r"cocktails?|restaurants?|chicken|beef|eggs?|bagels?|cheese|chocolate|lunch|dinner|" \
        r"breakfast|sardines?|oysters?|bbq|barbecue|fries|noodles|dumplings?|pie|cake)\b"
# Finance vocabulary density: lowest = the episode that drifted furthest from markets.
FINANCE = r"\b(?:market|markets|fed|rates?|bonds?|stocks?|equit\w+|yields?|inflation|investors?|" \
          r"credit|debt|trading|traders?|hedge|portfolio|treasur\w+|dollar|valuations?)\b"
BIG = re.compile(r"(\d[\d,.]*)\s*(trillion|billion)", re.I)
WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
           "eight": 8, "nine": 9, "ten": 10, "a": 1, "hundred": 100}
TRILLION_WORDS = re.compile(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|a|hundred) trillion\b", re.I)


def per_k(n: int, words: int) -> float:
    return round(n / words * 1000, 2) if words else 0.0


def main() -> None:
    rows = []
    totals = collections.Counter()
    for t in load_transcripts():
        ep, text = t["episode"], t["text"]
        low = text.lower()
        words = len(low.split())
        mins = duration_minutes(t)
        fillers = {k: len(re.findall(p, low)) for k, p in FILLERS.items()}
        totals.update(fillers)
        numbers = []
        for m in BIG.finditer(text):
            try:
                v = float(m.group(1).replace(",", ""))
            except ValueError:
                continue
            numbers.append((v * (1e12 if m.group(2).lower() == "trillion" else 1e9), m.group(0)))
        for m in TRILLION_WORDS.finditer(text):
            numbers.append((WORDNUM[m.group(1).lower()] * 1e12, m.group(0)))
        biggest = max(numbers, default=(0, ""))
        rows.append({
            "date": ep["published"], "title": ep["title"], "minutes": round(mins, 1),
            "words": words, "wpm": round(words / mins) if mins else 0,
            "filler_per_1k": per_k(sum(fillers.values()), words),
            "you_know_per_1k": per_k(fillers["you know"], words),
            "food_per_1k": per_k(len(re.findall(FOODS, low)), words),
            "finance_per_1k": per_k(len(re.findall(FINANCE, low)), words),
            "billion": len(re.findall(r"\bbillions?\b", low)),
            "trillion": len(re.findall(r"\btrillions?\b", low)),
            "biggest_number": biggest[1], "biggest_value": biggest[0],
            "says_tracy": len(re.findall(r"\btracy\b", low)),
            "says_joe": len(re.findall(r"\bjoe\b", low)),
            "really_in_title": "really" in ep["title"].lower(),
        })

    def top(key, n=5, reverse=True):
        return [(r[key], r["date"], r["title"]) for r in sorted(rows, key=lambda r: r[key], reverse=reverse)[:n]]

    titles = [r["title"] for r in rows]
    starts = collections.Counter(re.split(r"\W+", t)[0] for t in titles)
    summary = {
        "episodes": len(rows),
        "hours": round(sum(r["minutes"] for r in rows) / 60, 1),
        "words": sum(r["words"] for r in rows),
        "filler_totals": dict(totals),
        "most_filler_dense": top("filler_per_1k"),
        "least_filler_dense": top("filler_per_1k", reverse=False),
        "fastest_talking": top("wpm"),
        "slowest_talking": top("wpm", reverse=False),
        "longest": top("minutes", 3), "shortest": top("minutes", 3, reverse=False),
        "most_food_talk": top("food_per_1k"),
        "least_finance_vocab": top("finance_per_1k", reverse=False),
        "most_trillions": top("trillion"),
        "biggest_numbers_said": [(r["biggest_number"], r["date"], r["title"])
                                 for r in sorted(rows, key=lambda r: r["biggest_value"], reverse=True)[:8]],
        "total_billion": sum(r["billion"] for r in rows), "total_trillion": sum(r["trillion"] for r in rows),
        "name_check": {"tracy": sum(r["says_tracy"] for r in rows), "joe": sum(r["says_joe"] for r in rows)},
        "title_first_words": starts.most_common(8),
        "titles_with_really": sum(r["really_in_title"] for r in rows),
    }
    (ROOT / "output/fun_stats.json").write_text(json.dumps(summary, indent=2))
    (ROOT / "output/episode_stats.json").write_text(json.dumps(rows, indent=2))
    print(json.dumps(summary, indent=1)[:6000])


if __name__ == "__main__":
    main()
