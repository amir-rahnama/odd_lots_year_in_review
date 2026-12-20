"""Fetch the Odd Lots RSS feed and write an index of episodes for a given year."""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = ("https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/"
        "8a94442e-5a74-4fa2-8b8d-ae27003a8d6b/982f5071-765c-403d-969d-ae27003a8d83/podcast.rss")
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"


def main(year: int, out_path: str) -> None:
    with urllib.request.urlopen(FEED, timeout=60) as r:
        root = ET.fromstring(r.read())

    episodes = []
    for item in root.iter("item"):
        published = parsedate_to_datetime(item.findtext("pubDate"))
        if published.year != year:
            continue
        enclosure = item.find("enclosure")
        episodes.append({
            "guid": item.findtext("guid"),
            "title": item.findtext("title"),
            "published": published.date().isoformat(),
            "duration": item.findtext(f"{ITUNES}duration"),
            "description": item.findtext("description"),
            "audio_url": enclosure.get("url") if enclosure is not None else None,
        })

    episodes.sort(key=lambda e: e["published"])
    with open(out_path, "w") as f:
        json.dump(episodes, f, indent=2)
    print(f"{len(episodes)} episodes from {year} -> {out_path}")


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
