"""Download and validate playable copies from Imgur and the Wayback Machine."""

import argparse
import hashlib
import json
import re
import socket
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from catalog import STATE, TOOL, read_json, slots, write_json

ORIGINALS = STATE / "originals"
MAX_BYTES = 100 * 1024 * 1024
HISTORICAL_SOURCES = {
    # Devlog 24's re-upload kept the same slot and surrounding text.
    "AJJiO5n": ["O31fGQW"],
    "kHpDqmp": ["7qxiHUy", "ptalYoo"],
    "GnsXYcu": ["T8oqkA5", "TOoIy5A"],
}


def recovery_record(audit):
    if audit["status"] == "playable":
        return audit, "Imgur"
    for field, origin in (("archive", "Wayback"), ("historical", "earlier Imgur upload")):
        record = audit.get(field, {})
        if record.get("status") == "playable":
            return record, origin
    return {}, None


def request(url, timeout=12):
    return urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=timeout)


def download(url, destination):
    try:
        with request(url) as response:
            stats = {"http": response.status, "contentType": response.headers.get_content_type(),
                     "lastModified": response.headers.get("Last-Modified")}
            if response.url != url:
                stats["finalUrl"] = response.url
            head = response.read(32)
            if head[4:8] != b"ftyp":
                stats["status"] = "missing" if response.url.rstrip("/") == "https://imgur.com" else "non-video"
                return stats
            size = int(response.headers.get("Content-Length") or 0)
            if size > MAX_BYTES:
                return stats | {"status": "oversize", "bytes": size}
            data = head + response.read((size or MAX_BYTES) - len(head) + 1)
            if (size and len(data) != size) or len(data) > MAX_BYTES:
                return stats | {"status": "incomplete", "bytes": len(data)}
            destination.write_bytes(data)
            return stats | {"status": "playable", "bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest()}
    except HTTPError as error:
        return {"status": "missing" if error.code in (404, 410) else "error", "http": error.code}
    except (OSError, URLError, socket.timeout) as error:
        return {"status": "error", "error": str(error)}


def archive_copy(url, destination):
    query = urlencode([("url", url), ("filter", "statuscode:200"), ("fl", "timestamp,original"),
                       ("output", "json"), ("collapse", "digest"), ("limit", "6")])
    try:
        with request(f"https://web.archive.org/cdx/search/cdx?{query}") as response:
            contents = response.read().strip()
        records = json.loads(contents)[1:] if contents else []
    except (OSError, ValueError) as error:
        return {"status": "error", "error": str(error)}
    for stamp, original in records:
        if not re.fullmatch(r"\d{14}", stamp):
            continue
        link = f"https://web.archive.org/web/{stamp}id_/{original}"
        recovered = download(link, destination)
        if recovered["status"] == "playable":
            return recovered | {"url": link}
    return {"status": "no-playable-capture", "captures": len(records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="Try Wayback for unavailable originals.")
    parser.add_argument("--refresh", action="store_true", help="Check Imgur again even for downloaded originals.")
    args = parser.parse_args()
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    results_path = TOOL / "audit-results.json"
    previous = read_json(results_path, {})
    sources = {slot["sourceId"]: slot["sourceUrl"] for slot in slots()}

    def check(source):
        source_id, url = source
        destination = ORIGINALS / f"{source_id}.mp4"
        saved = previous.get(source_id, {})
        if not args.refresh and saved and recovery_record(saved)[0] and destination.is_file():
            print(f"{source_id} {saved['status']} (cached)", flush=True)
            return source_id, saved
        result = download(url, destination)
        if result["status"] == "error":
            result = download(url, destination)
        if args.archive and result["status"] != "playable" and not result.get("archive", {}).get("bytes"):
            result["archive"] = archive_copy(url, destination)
            if result["archive"]["status"] == "error":
                result["archive"] = archive_copy(url, destination)
        if not recovery_record(result)[0]:
            for old_id in HISTORICAL_SOURCES.get(source_id, []):
                old_url = f"https://i.imgur.com/{old_id}.mp4"
                old_result = download(old_url, destination)
                if args.archive and old_result["status"] != "playable":
                    old_result = archive_copy(old_url, destination)
                if old_result["status"] == "playable":
                    result["historical"] = old_result | {"url": old_result.get("url", old_url)}
                    break
        print(f"{source_id} {result['status']}", flush=True)
        return source_id, result

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = dict(pool.map(check, sources.items()))
    write_json(results_path, results)


if __name__ == "__main__":
    main()
