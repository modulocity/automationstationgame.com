"""Prepare same-origin MP4s and replace devlog sources with verified or confirmed media."""

import argparse
import hashlib
import shutil
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from audit import recovery_record
from catalog import LEGACY, REPO, STATE, VIDEO_DIR, inventory, read_json, slots
from media import encode, executable

SELECTIONS = STATE / "selections.json"


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_mp4(path):
    ffprobe = executable("ffprobe")
    info = subprocess.run([
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(path),
    ], check=True, capture_output=True, text=True)
    if info.stdout.strip() != "h264":
        raise ValueError(f"{path.name} is not an H.264 video.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write the assets and update Markdown after preparation.")
    parser.add_argument("--originals-only", action="store_true", help="Use only verified Imgur or Wayback downloads.")
    parser.add_argument("--jobs", type=int, default=4, help="Number of parallel encodes.")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least 1.")
    all_slots = slots()
    media, _, _ = inventory()
    selected = {} if args.originals_only else read_json(SELECTIONS, {})
    plan = {}
    existing = {slot["sourceId"]: slot["publishedPath"] for slot in all_slots if slot["publishedPath"]}
    source_slots = defaultdict(list)
    for slot in all_slots:
        if not slot["publishedPath"]:
            source_slots[slot["sourceId"]].append(slot)
    missing = []
    for source_id, group in source_slots.items():
        first = group[0]
        found, original_origin = recovery_record(first["audit"])
        cached = STATE / "originals" / f"{source_id}.mp4"
        chosen = selected.get(source_id, {}).get("mediaId")
        if chosen and chosen not in media:
            parser.error(f"The confirmed file for {source_id} is unavailable. Reconnect the media drive or clear the match.")
        if chosen:
            path, origin, checksum = media[chosen]["path"], "confirmed capture", None
        elif source_id in existing:
            path, origin, checksum = REPO / existing[source_id].lstrip("/"), "site asset", None
        elif cached.is_file() and found.get("status") == "playable":
            path, origin, checksum = cached, original_origin, found["sha256"]
        else:
            missing.append(first["id"])
            continue
        relative = VIDEO_DIR / first["slug"] / f"{first['ordinal']:02d}-{source_id}.mp4"
        if source_id in existing:
            relative = existing[source_id].lstrip("/")
        plan[source_id] = (path, REPO / relative, origin, checksum)
    print(f"{len(plan)} clips for {sum(len(source_slots[key]) for key in plan)} slots. {len(missing)} clips need matches.")
    print(dict(Counter(item[2] for item in plan.values())), flush=True)
    for slot_id in missing:
        print(f"  {slot_id}", flush=True)
    if not args.apply or not plan:
        return
    if not executable("ffmpeg") or not executable("ffprobe"):
        parser.error("FFmpeg and FFprobe are required to prepare the site assets.")

    def prepare(entry):
        source_id, (source, target, origin, checksum) = entry
        if origin == "site asset":
            verify_mp4(source)
            return source_id, (source, target)
        rendition_key = file_hash(source)
        if checksum and rendition_key != checksum:
            raise ValueError(f"Checksum mismatch for {source_id}. Refresh the original download.")
        prepared = STATE / "prepared" / f"1280-crf23-{source_id}-{rendition_key}.mp4"
        if not prepared.is_file():
            try:
                encode(source, prepared, verified_original=bool(checksum))
            except subprocess.CalledProcessError as error:
                raise RuntimeError(f"FFmpeg failed on {source.name}: {error.stderr.decode(errors='replace')}") from error
        verify_mp4(prepared)
        return source_id, (prepared, target)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        prepared = {}
        for index, (key, value) in enumerate(pool.map(prepare, plan.items()), 1):
            prepared[key] = value
            if index % 20 == 0:
                print(f"Prepared {index}/{len(plan)} clips", flush=True)

    # Stage all source replacements before modifying the website.
    post_edits = {}
    for post in {slot["post"] for slot in all_slots}:
        path = REPO / "_posts" / post
        original = path.read_bytes().decode("utf-8")

        def replacement(match):
            entry = prepared.get(match["id"])
            if not entry:
                return match[0]
            relative = entry[1].relative_to(REPO).as_posix()
            return "{{ '/" + relative + "' | relative_url }}"

        updated = LEGACY.sub(replacement, original)
        if updated != original:
            post_edits[path] = updated.encode("utf-8")
    for rendition, target in prepared.values():
        if rendition != target:
            target.parent.mkdir(parents=True, exist_ok=True)
            pending = target.with_suffix(".pending")
            try:
                shutil.copyfile(rendition, pending)
                pending.replace(target)
            finally:
                pending.unlink(missing_ok=True)
    for post, updated in post_edits.items():
        pending = post.with_suffix(".pending")
        try:
            pending.write_bytes(updated)
            pending.replace(post)
        finally:
            pending.unlink(missing_ok=True)
    size = sum(target.stat().st_size for _, target in prepared.values())
    print(f"Updated {len(post_edits)} posts with {size / (1024 ** 2):.1f} MiB of MP4s.", flush=True)


if __name__ == "__main__":
    main()
