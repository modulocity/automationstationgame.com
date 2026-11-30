"""Run the local Automation Station devlog media reviewer."""

import argparse
import json
import mimetypes
import re
import secrets
import subprocess
import threading
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from catalog import REPO, STATE, TOOL, inventory, rank_candidates, read_json, slots, write_json
from media import encode, executable
from migrate import SELECTIONS

STATIC = {"": "index.html", "app.js": "app.js", "style.css": "style.css"}
RANGE = re.compile(r"bytes=(\d*)-(\d*)")


class Review:
    def __init__(self):
        self.slots = slots()
        self.media, self.missing_roots, self.empty_files = inventory()
        self.selections = read_json(SELECTIONS, {})
        self.visual = read_json(STATE / "visual-matches.json", {})
        self.suggestions = read_json(TOOL / "suggestions.json", {})
        self.groups = defaultdict(list)
        for slot in self.slots:
            self.groups[slot["sourceId"]].append(slot)
        self.ranks = {}
        self.write_lock = threading.Lock()
        self.encode_lock = threading.Lock()
        self.token = secrets.token_urlsafe(32)

    def original(self, source_id):
        cached = STATE / "originals" / f"{source_id}.mp4"
        if cached.is_file():
            return cached
        for slot in self.groups[source_id]:
            if slot["publishedPath"]:
                return REPO / slot["publishedPath"].lstrip("/")
        return None

    def catalog(self):
        return {
            "slots": [slot | {"originalAvailable": self.original(slot["sourceId"]) is not None,
                             "reuseCount": len(self.groups[slot["sourceId"]])} for slot in self.slots],
            "media": [{key: value for key, value in item.items() if key != "path"}
                      for item in self.media.values()],
            "missingRoots": self.missing_roots,
            "emptyFiles": self.empty_files,
            "selections": self.selections,
            "canConvert": executable("ffmpeg") is not None,
            "token": self.token,
        }

    def ranked(self, source_id):
        if source_id not in self.ranks:
            candidates = rank_candidates(self.groups[source_id], self.media, self.visual.get(source_id, []))
            notes = self.suggestions.get(source_id, [])
            by_filename = {note["filename"]: (index, note["evidence"]) for index, note in enumerate(notes)}
            curated = {}
            for candidate in candidates:
                item = self.media[candidate["id"]]
                match = by_filename.get(item["filename"])
                if match:
                    curated[item["id"]] = match[0]
                    candidate["evidence"] = match[1]
            candidates.sort(key=lambda item: curated.get(item["id"], len(notes)))
            self.ranks[source_id] = candidates
        return self.ranks[source_id]

    def save(self, source_id, media_id):
        if source_id not in self.groups or (media_id is not None and media_id not in self.media):
            raise ValueError("Unknown slot or capture.")
        with self.write_lock:
            updated = self.selections.copy()
            if media_id is None:
                updated.pop(source_id, None)
            else:
                item = self.media[media_id]
                updated[source_id] = {"mediaId": media_id, "filename": item["filename"], "date": item["date"]}
            write_json(SELECTIONS, updated)
            self.selections = updated
        return self.selections

    def compatible_preview(self, media_id):
        item = self.media[media_id]
        source = item["path"]
        stat = source.stat()
        target = STATE / "previews" / f"{media_id}-{stat.st_size}-{stat.st_mtime_ns}.mp4"
        with self.encode_lock:
            if not target.is_file():
                encode(source, target, preview=True)
        return target


class Handler(BaseHTTPRequestHandler):
    def valid_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def send_json(self, data):
        message = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(message)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(message)

    def send_file(self, path):
        if not path or not path.is_file():
            self.send_error(404, "File unavailable")
            return
        size = path.stat().st_size
        start, end = 0, size - 1
        header = self.headers.get("Range")
        if header:
            bounds = RANGE.fullmatch(header)
            if bounds:
                first, last = bounds.groups()
                if first:
                    start, end = int(first), min(end, int(last)) if last else end
                elif last:
                    start = max(0, size - int(last))
                else:
                    start = size
            if not bounds or start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        self.send_response(206 if header else 200)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if header:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        remaining = end - start + 1
        with path.open("rb") as stream:
            stream.seek(start)
            while remaining and (chunk := stream.read(min(remaining, 256 * 1024))):
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    break
                remaining -= len(chunk)

    def do_GET(self):
        if not self.valid_host():
            self.send_error(403)
            return
        route = urlsplit(self.path).path.strip("/")
        review = self.server.review
        prefix, _, key = route.rpartition("/")
        if route in STATIC:
            self.send_file(TOOL / "web" / STATIC[route])
        elif route == "favicon.ico":
            self.send_file(REPO / "favicon.ico")
        elif route == "api/catalog":
            self.send_json(review.catalog())
        elif prefix == "api/rank" and key in review.groups:
            self.send_json(review.ranked(key))
        elif prefix == "media/original" and key in review.groups:
            self.send_file(review.original(key))
        elif prefix == "media/local" and key in review.media:
            self.send_file(review.media[key]["path"])
        elif prefix == "media/compatible" and key in review.media and executable("ffmpeg"):
            try:
                self.send_file(review.compatible_preview(key))
            except (OSError, subprocess.CalledProcessError):
                self.send_error(422, "Unable to create a compatible preview")
        else:
            self.send_error(404)

    do_HEAD = do_GET

    def do_POST(self):
        review = self.server.review
        if self.path != "/api/selection":
            self.send_error(404)
            return
        if not self.valid_host() or self.headers.get("X-Review-Token") != review.token:
            self.send_error(403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 4096:
                raise ValueError("Invalid request length.")
            data = json.loads(self.rfile.read(length))
            selections = review.save(data["sourceId"], data["mediaId"])
        except (KeyError, TypeError, ValueError):
            self.send_error(400, "Invalid selection")
            return
        self.send_json(selections)

    def log_message(self, format, *args):
        if str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.review = Review()
        print(f"Devlog Media Reviewer: http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
