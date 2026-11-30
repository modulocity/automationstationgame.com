"""Inspect captures and prepare browser-compatible copies."""

import argparse
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

from catalog import STATE, inventory, read_json, write_json


def executable(name):
    found = shutil.which(name)
    if found:
        return found
    return next((str(path) for path in (STATE / "bin").glob(f"*/bin/{name}.exe")), None)


def encode(source, destination, *, preview=False, verified_original=False):
    ffmpeg = executable("ffmpeg")
    if not ffmpeg:
        raise SystemExit("Install FFmpeg to convert video or GIF files.")
    width = 960 if preview else 1280
    quality = 25 if preview else 23
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_suffix(".pending.mp4")
    try:
        subprocess.run([
            ffmpeg, "-nostdin", "-v", "error", "-y", "-threads", "2", "-i", str(source),
            "-map", "0:v:0", "-an", "-map_metadata", "-1",
            "-vf", f"scale='min(iw,{width})':'min(ih,{width})':force_original_aspect_ratio=decrease:force_divisible_by=2",
            "-c:v", "libx264", "-preset", "fast", "-threads", "2", "-crf", str(quality),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(pending),
        ], check=True, capture_output=True)
        if verified_original and pending.stat().st_size >= source.stat().st_size:
            shutil.copyfile(source, pending)
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)


def frame_hash(frame):
    gray = [frame[i] * 3 + frame[i + 1] * 6 + frame[i + 2] for i in range(0, len(frame), 3)]
    bits = 0
    for row in range(8):
        for col in range(8):
            offset = row * 9 + col
            bits = (bits << 1) | (gray[offset] > gray[offset + 1])
            bits = (bits << 1) | (gray[offset] > gray[offset + 9])
    rgb = [sum(frame[channel::3]) // 81 for channel in range(3)]
    return [bits, *rgb]


def fingerprint(ffmpeg, path):
    process = subprocess.run([
        ffmpeg, "-nostdin", "-v", "error", "-threads", "1", "-i", str(path),
        "-map", "0:v:0", "-t", "30", "-vf", "fps=1/2:start_time=0:eof_action=pass,scale=9:9:flags=area",
        "-an", "-f", "rawvideo", "-c:v", "rawvideo", "-threads", "1", "-pix_fmt", "rgb24", "pipe:1",
    ], capture_output=True)
    step = 9 * 9 * 3
    frames = [frame_hash(process.stdout[i:i + step]) for i in range(0, len(process.stdout) - step + 1, step)]
    if len(frames) > 6:
        frames = [frames[i * (len(frames) - 1) // 5] for i in range(6)]
    return frames


def visual_distance(reference, capture):
    def distance(a, b):
        hamming = (a[0] ^ b[0]).bit_count() / 128
        color = (abs(a[1] - b[1]) + abs(a[2] - b[2]) + abs(a[3] - b[3])) / 765
        return hamming * 0.75 + color * 0.25

    # An uploaded clip can be a trim of a longer local recording.
    nearest = sorted(min(distance(frame, candidate) for candidate in capture) for frame in reference)
    nearest = nearest[:max(1, (len(nearest) * 4 + 4) // 5)]
    return round(sum(nearest) / len(nearest), 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", action="store_true", required=True, help="Rank local captures against downloaded originals.")
    parser.parse_args()
    ffmpeg = executable("ffmpeg")
    if not ffmpeg:
        parser.error("Install FFmpeg to build the visual index.")
    media, _, _ = inventory()
    originals = {path.stem: path for path in (STATE / "originals").glob("*.mp4")}
    cache_path = STATE / "fingerprints.json"
    cache = read_json(cache_path, {})
    paths = {key: item["path"] for key, item in media.items()} | originals

    def scan(entry):
        key, path = entry
        stat = path.stat()
        signature = [stat.st_size, stat.st_mtime_ns]
        if cache.get(key, {}).get("signature") == signature:
            return key, cache[key]
        return key, {"signature": signature, "frames": fingerprint(ffmpeg, path)}

    entries = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for index, (key, item) in enumerate(pool.map(scan, paths.items()), 1):
            entries[key] = item
            if index % 100 == 0:
                print(f"Indexed {index}/{len(paths)} clips", flush=True)
    write_json(cache_path, entries)
    ranked = {}
    for source_id in originals:
        reference = entries[source_id]["frames"]
        if reference:
            scored = [
                {"mediaId": key, "distance": visual_distance(reference, entry["frames"])}
                for key, entry in entries.items() if key in media and entry["frames"]
            ]
            ranked[source_id] = sorted(scored, key=lambda item: item["distance"])[:25]
    write_json(STATE / "visual-matches.json", ranked)
    print(f"Compared {len(ranked)} originals with {len(media)} local captures.", flush=True)


if __name__ == "__main__":
    main()
