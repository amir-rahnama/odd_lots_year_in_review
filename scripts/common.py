"""Shared loading helpers. Excludes cross-posts and sponsored episodes."""
import glob
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Not real Odd Lots conversations: re-runs of other Bloomberg/Slate shows and paid ads.
EXCLUDED_GUIDS = {
    "75bd7644",  # Here's Why (Bloomberg) cross-post
    "70a89907",  # Presenting What Next TBD (Slate) cross-post
    "940b6e1c",  # Sponsored Content
    "6027c695",  # Sponsored Content
}


def load_transcripts() -> list[dict]:
    out = []
    for f in sorted(glob.glob(str(ROOT / "data/transcripts/*.json"))):
        slug = pathlib.Path(f).stem
        if slug.split("_")[1] in EXCLUDED_GUIDS:
            continue
        t = json.load(open(f))
        t["slug"] = slug
        out.append(t)
    return out


def duration_minutes(t: dict) -> float:
    return t["segments"][-1]["end"] / 60 if t["segments"] else 0.0


def strip_html(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split("Read more:")[0].strip()
