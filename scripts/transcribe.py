"""Download each episode's audio and transcribe it with mlx-whisper.

Resumable at episode granularity: a finished transcript is never redone. Network or
transcription errors are recorded per episode and retried on later runs, up to
MAX_ATTEMPTS, so one bad episode can't stall or kill the whole job.

Usage: transcribe.py [--season Q1|Q2|Q3|Q4|all] [--limit N]
Exit code: 0 = every episode in scope is done (or given up on), 1 = work remains/failed.
"""
import argparse
import json
import pathlib
import time
import urllib.request

import mlx_whisper

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL = "mlx-community/whisper-large-v3-turbo"
MAX_ATTEMPTS = 4          # per episode, across all runs
DOWNLOAD_RETRIES = 3      # within one run
FAILURES = ROOT / "data/failures.json"


def season_of(date: str) -> str:
    return f"Q{(int(date[5:7]) - 1) // 3 + 1}"


def download(url: str, dest: pathlib.Path) -> None:
    if dest.exists():
        return
    tmp = dest.with_suffix(".part")
    for attempt in range(1, DOWNLOAD_RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "odd-lots-analysis/0.1"})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                expected = int(r.headers.get("Content-Length") or 0)
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            # A server that drops the connection mid-stream makes read() return b""
            # instead of raising, which silently produced a truncated mp3 once.
            got = tmp.stat().st_size
            if expected and got != expected:
                raise ConnectionError(f"short download: {got} of {expected} bytes")
            tmp.rename(dest)
            return
        except OSError as e:  # TimeoutError, URLError, ConnectionError are all OSErrors
            if attempt == DOWNLOAD_RETRIES:
                raise
            wait = 10 * attempt
            print(f"  download failed ({e!r}); retry in {wait}s", flush=True)
            time.sleep(wait)


def transcribe_one(ep: dict, slug: str, out: pathlib.Path) -> float:
    audio = ROOT / "data/audio" / f"{slug}.mp3"
    download(ep["audio_url"], audio)
    t0 = time.time()
    # condition_on_previous_text=False stops Whisper's repetition loops, where one
    # bad segment poisons everything after it.
    result = mlx_whisper.transcribe(
        str(audio), path_or_hf_repo=MODEL, language="en",
        condition_on_previous_text=False, verbose=None,
    )
    tmp = out.with_suffix(".tmp")  # write-then-rename: a crash never leaves a half transcript
    tmp.write_text(json.dumps({
        "episode": ep,
        "text": result["text"],
        "segments": [{"start": s["start"], "end": s["end"], "text": s["text"]}
                     for s in result["segments"]],
    }))
    tmp.rename(out)
    return time.time() - t0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", default="all")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    episodes = [e for e in json.load(open(ROOT / "data/episodes.json")) if e["is_odd_lots"]]
    if args.season != "all":
        episodes = [e for e in episodes if season_of(e["published"]) == args.season]

    failures = json.load(open(FAILURES)) if FAILURES.exists() else {}
    todo = []
    for e in episodes:
        slug = f'{e["published"]}_{e["guid"][:8]}'
        if not (ROOT / "data/transcripts" / f"{slug}.json").exists():
            todo.append((slug, e))
    print(f"season={args.season}: {len(episodes) - len(todo)}/{len(episodes)} done, {len(todo)} to go", flush=True)

    unfinished = 0
    done = 0
    for slug, ep in todo:
        if failures.get(slug, {}).get("attempts", 0) >= MAX_ATTEMPTS:
            print(f"{slug}: giving up after {MAX_ATTEMPTS} attempts", flush=True)
            continue
        if args.limit and done >= args.limit:
            unfinished += 1
            continue
        try:
            secs = transcribe_one(ep, slug, ROOT / "data/transcripts" / f"{slug}.json")
            done += 1
            print(f'{slug} {ep["title"][:50]!r} -> {secs:.0f}s', flush=True)
        except Exception as e:  # noqa: BLE001 - deliberately broad: never let one episode kill the run
            unfinished += 1
            f = failures.setdefault(slug, {"attempts": 0})
            f["attempts"] += 1
            f["last_error"] = repr(e)
            FAILURES.write_text(json.dumps(failures, indent=2))
            print(f"{slug}: FAILED ({e!r}), attempt {f['attempts']}/{MAX_ATTEMPTS}", flush=True)
    return 1 if unfinished else 0


if __name__ == "__main__":
    raise SystemExit(main())
