"""Read devlog slots and inventory the user's local video and animation files."""

import hashlib
import json
import os
import re
from datetime import date, datetime
from pathlib import Path

TOOL = Path(__file__).resolve().parent
REPO = TOOL.parents[1]
STATE = TOOL / ".local"
VIDEO_DIR = Path("assets/videos/devlogs")
LEGACY = re.compile(r"https?://i\.imgur\.com/(?P<id>[A-Za-z0-9]+)\.(?:mp4|gifv?|webm)", re.I)
OWNED = re.compile(r"/assets/videos/devlogs/devlog-\d+/\d+-(?P<id>[A-Za-z0-9]+)\.mp4")
SOURCE = re.compile(f"{LEGACY.pattern.replace('?P<id>', '?P<legacy>')}|{OWNED.pattern}", re.I)
VIDEO = re.compile(r"<video\b[\s\S]*?</video>", re.I)
HEADING = re.compile(r"^#{1,6}\s+(.+)$", re.M)
MEDIA_TYPES = {".mp4", ".gif", ".webm", ".mkv", ".avi", ".mov", ".m4v"}
ROOTS = [
    ("captures", Path.home() / "Videos/automation-station"),
    ("older-video", Path(r"D:\Automation Station\Videos")),
    ("older-gif", Path(r"D:\Automation Station\GIFs")),
]
STOP = set("""
    about above after again also all and are around back been before being both but can
    could each first for from get had has have here how into just like made make might
    more now off one only out over same see some still than that the their them then
    there these they thing this those through time too use used using very want was
    way were what when where which while will with would you your game new video gif
    desktop movie capture automation station build
""".split())


def read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def excerpt(content, before):
    if before:
        heading = list(HEADING.finditer(content))
        if heading and content[heading[-1].end():].strip():
            content = content[heading[-1].end():]
    content = re.sub(r"!\[([^\]]*)\]\([^\n]*?\)", "", content)
    content = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", content)
    content = re.sub(r"<[^>]*>|\{[:%][^\n]*?\}|(?m:^#{1,6}\s*)|[*`]", "", content)
    content = re.sub(r"\s+", " ", content).strip()
    if len(content) <= 385:
        return content
    if before:
        return "…" + content[-385:].split(" ", 1)[-1]
    return content[:385].rsplit(" ", 1)[0] + "…"


def posts():
    return sorted((REPO / "_posts").glob("*-devlog-*.md"))


def slots():
    result = []
    audit = read_json(TOOL / "audit-results.json", {})
    for post in posts():
        text = post.read_text(encoding="utf-8")
        _, frontmatter, body = text.split("---", 2)
        title = re.search(r"^title:\s*(.+)$", frontmatter, re.M)[1].strip().strip("\"'")
        slug = post.stem[11:]
        post_date = post.stem[:10]
        matches = list(VIDEO.finditer(body))
        # Keep neighboring prose even where several videos share a paragraph.
        prose = [body[start:end] for start, end in zip(
            [0] + [match.end() for match in matches],
            [match.start() for match in matches] + [len(body)],
        )]
        ordinal = 0
        for index, match in enumerate(matches):
            source = SOURCE.search(match[0])
            if not source:
                continue
            ordinal += 1
            source_id = source["legacy"] or source["id"]
            headings = HEADING.findall(body[:match.start()])
            before = next((summary for part in reversed(prose[:index + 1])
                           if (summary := excerpt(part, True))), "")
            after = next((summary for part in prose[index + 1:]
                          if (summary := excerpt(part, False))), "")
            result.append({
                "id": f"{slug}-{ordinal:02d}-{source_id}",
                "sourceId": source_id, "ordinal": ordinal, "slug": slug, "title": title,
                "date": post_date, "post": post.name,
                "postUrl": f"https://automationstationgame.com/blog/{slug}/",
                "heading": headings[-1] if headings else "",
                "before": before, "after": after,
                "sourceUrl": f"https://i.imgur.com/{source_id}.mp4",
                "publishedPath": source[0] if source["id"] else None,
                "audit": audit.get(source_id, {"status": "unchecked"}),
            })
    origins = {}
    for slot in result:
        origins.setdefault(slot["sourceId"], slot)
        slot["originalDate"] = origins[slot["sourceId"]]["date"]
    return result


def inventory():
    result = {}
    seen = set()
    extra_roots = [Path(path).expanduser().resolve() for path in read_json(STATE / "media-roots.json", [])]
    roots = ROOTS + [(f"extra-{os.path.normcase(str(root))}", root) for root in extra_roots]
    missing_roots = []
    empty_files = 0
    for bucket, root in roots:
        if not root.is_dir():
            missing_roots.append(str(root))
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() not in MEDIA_TYPES or not path.is_file():
                continue
            path = path.resolve()
            path_key = os.path.normcase(str(path))
            if path_key in seen:
                continue
            seen.add(path_key)
            stat = path.stat()
            if not stat.st_size:
                empty_files += 1
                continue
            created = datetime.fromtimestamp(getattr(stat, "st_birthtime", stat.st_ctime))
            modified = datetime.fromtimestamp(stat.st_mtime)
            named = re.search(r"(20\d{2})[-._](\d{2})[-._](\d{2})", path.stem)
            capture = None
            if named:
                try:
                    capture = date(*map(int, named.groups()))
                except ValueError:
                    pass
            # A later filesystem creation date often reflects copying to a new drive.
            if capture:
                basis = "Filename date"
            elif modified.date() < created.date():
                capture, basis = modified.date(), "Earlier modified date"
            else:
                capture, basis = created.date(), "Filesystem creation date"
            relative = path.relative_to(root.resolve()).as_posix()
            media_id = hashlib.sha256(f"{bucket}/{relative}".encode()).hexdigest()[:20]
            result[media_id] = {
                "id": media_id, "path": path, "filename": path.name, "relative": relative,
                "folder": str(root), "date": capture.isoformat(), "dateBasis": basis,
                "created": created.isoformat(timespec="seconds"),
                "modified": modified.isoformat(timespec="seconds"),
                "bytes": stat.st_size, "kind": path.suffix.lower()[1:],
            }
    return result, missing_roots, empty_files


def words(text):
    tokens = re.findall(r"[a-z]{3,}", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text).lower())
    return {token.removesuffix("s") for token in tokens if token not in STOP}


def rank_candidates(source_slots, media, visual_matches):
    primary = source_slots[0]
    reference = date.fromisoformat(primary["originalDate"])
    weighted = [
        (words(primary["heading"]), 14),
        (words(primary["before"]), 10),
        (words(primary["after"]), 4),
        (words(primary["title"]), 6),
    ]
    visual_ranks = {item["mediaId"]: item["distance"] for item in visual_matches}
    ranks = []
    for item in media.values():
        days = (reference - date.fromisoformat(item["date"])).days
        item_words = words(Path(item["filename"]).stem)
        term_scores = {}
        for terms, weight in weighted:
            for term in item_words & terms:
                term_scores[term] = max(weight, term_scores.get(term, 0))
        score = 70 / (1 + abs(days) / 14) if days >= 0 else 42 / (1 + abs(days) / 5)
        score += min(sum(term_scores.values()), 45)
        if item["kind"] == "gif":
            score += 4
        distance = visual_ranks.get(item["id"])
        if distance is not None:
            score += max(0, (0.26 - distance) * 900)
        ranks.append({"id": item["id"], "days": days, "terms": sorted(term_scores),
                      "visualDistance": distance, "score": round(score, 2)})
    return sorted(ranks, key=lambda item: (-item["score"], abs(item["days"]), item["id"]))
