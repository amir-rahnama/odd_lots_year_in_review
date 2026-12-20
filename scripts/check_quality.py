"""Flag suspect transcripts: truncated (transcript much shorter than feed duration)
or looping (Whisper repeating the same segment over and over)."""
import itertools

from common import duration_minutes, load_transcripts


def feed_minutes(d: str) -> float:
    d = d or "0"
    return (int(d) if d.isdigit() else sum(int(p) * 60 ** i for i, p in enumerate(reversed(d.split(":"))))) / 60


for t in load_transcripts():
    ep = t["episode"]
    feed, got = feed_minutes(ep["duration"]), duration_minutes(t)
    segs = [s["text"].strip().lower() for s in t["segments"] if s["text"].strip()]
    # A real Whisper loop is the same segment back-to-back. Scattered "yeah."s across
    # an episode are just conversation, so count the longest consecutive run.
    top_seg, top_n = "", 0
    for seg, run in itertools.groupby(segs):
        n = len(list(run))
        if n > top_n:
            top_seg, top_n = seg, n
    words = len(t["text"].split())
    wpm = words / got if got else 0
    flags = []
    if feed and got / feed < 0.9:
        flags.append(f"truncated {got:.0f}/{feed:.0f}min")
    if top_n >= 4:
        flags.append(f"loop x{top_n}: {top_seg[:40]!r}")
    if wpm and wpm < 100:
        flags.append(f"sparse {wpm:.0f}wpm")
    if flags:
        print(t["slug"], ep["title"][:45], "|", "; ".join(flags))
