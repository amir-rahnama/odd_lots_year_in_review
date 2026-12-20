"""Write compact plain-text transcripts (header + text) for LLM reading."""
from common import ROOT, load_transcripts, strip_html

for old in (ROOT / "data/text").glob("*.txt"):
    old.unlink()
for t in load_transcripts():
    ep = t["episode"]
    header = f'TITLE: {ep["title"]}\nDATE: {ep["published"]}\nDESCRIPTION: {strip_html(ep["description"])}\n\n'
    (ROOT / "data/text" / f'{t["slug"]}.txt').write_text(header + t["text"].strip() + "\n")
print("exported", len(list((ROOT / "data/text").glob("*.txt"))))
