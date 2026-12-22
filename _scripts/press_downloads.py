"""Run python _scripts/press_downloads.py after replacing press images."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo

assets = Path(__file__).resolve().parents[1] / "assets"
images = assets / "images"
downloads = assets / "downloads"
downloads.mkdir(exist_ok=True)


def bundle(name, files):
    # PNGs are already compressed. Fixed timestamps keep rebuilds reproducible.
    with ZipFile(downloads / f"automation-station-{name}.zip", "w") as archive:
        for file in files:
            archive.writestr(ZipInfo(file.name), file.read_bytes())


shots = sorted(
    (images / "screenshots").glob("screenshot_*.png"),
    key=lambda file: int(file.stem.split("_")[-1]),
)
art = images / "art"
artwork = [
    art / "thumbnail_1_with_logo.png",
    art / "thumbnail_1_no_logo.png",
    art / "thumbnail_2_with_logo.png",
    art / "thumbnail_2_no_logo.png",
    art / "main_capsule.png",
    art / "page_background.png",
    art / "header_capsule.png",
    art / "small_capsule.png",
    art / "vertical_capsule.png",
    art / "library_capsule.png",
    art / "library_hero.png",
]
logos = [
    art / "library_logo.png",
    images / "assets/logo.png",
    art / "boxbot_white.png",
    art / "boxbot_dark_blue.png",
    art / "boxbot_black.png",
]

bundle("screenshots", shots)
bundle("artwork", artwork)
bundle("logos", logos)
bundle("images", shots + artwork + logos)
