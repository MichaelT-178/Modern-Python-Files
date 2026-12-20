# Single image -> https://www.instagram.com/p/DhDPFOnnb6_/

# Gallery Images -> https://www.instagram.com/p/Dg-TPfRDeg6/?img_index=1

import re
import shutil
import sys
import tempfile
from pathlib import Path
import subprocess

import questionary
from PIL import Image
from questionary import Style
from gallery_dl import job, config
from gallery_dl.extractor.message import Message

SAVE_DIR = Path.home() / "InstagramPics"
SAVE_DIR.mkdir(exist_ok=True)

STYLE = Style([
    ("qmark", "fg:#00ff00 bold"),
    ("question", "bold"),
    ("pointer", "fg:#5fd7ff bold"),
    ("highlighted", "fg:#5fd7ff bold"),
    ("selected", "fg:#5fd787 bold"),
    ("answer", "fg:#5fd7ff bold"),
])


def clean_name(raw: str) -> str:
    # Keep it filesystem/format-safe: letters, digits, space, - _ .
    name = re.sub(r"[^\w\-. ]", "", raw).strip()
    return name or "instagram"


def name_taken(name: str) -> bool:
    return any(SAVE_DIR.glob(f"{name}.*")) or any(SAVE_DIR.glob(f"{name}_*"))


def to_jpg(path: Path) -> Path:
    """Convert a .webp file to a high-quality .jpg next to it; return the new path."""
    if path.suffix.lower() != ".webp":
        return path
    with Image.open(path) as img:
        if img.mode in ("RGBA", "LA", "P"):
            # JPG has no transparency: put the image on a white background
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, "white")
            bg.paste(img, mask=img.getchannel("A"))
            img = bg
        else:
            img = img.convert("RGB")
        new_path = path.with_suffix(".jpg")
        img.save(new_path, "JPEG", quality=95)
    path.unlink()
    return new_path


def ask_name(prompt: str, used: set[str]) -> str:
    while True:
        name = clean_name(input(prompt))
        if name in used:
            print(f"You already used '{name}' for another image, pick another.")
        elif name_taken(name):
            print(f"'{name}' already exists in {SAVE_DIR}, pick another.")
        else:
            used.add(name)
            return name


def item_label(i: int, info: dict) -> str:
    ext = info.get("extension", "?")
    kind = "Video" if info.get("video_url") or ext in ("mp4", "mov", "webm") else "Image"
    return f"{kind} {i}"


def handle_gallery(url: str, items: list[dict]) -> None:
    """Let the user pick items, name them, and only download after they confirm."""
    print(f"\nThis gallery has {len(items)} item(s).")
    choices = [
        questionary.Choice(item_label(i, info), value=i)
        for i, info in enumerate(items, 1)
    ]
    picks = questionary.checkbox(
        "Select the images to download (space = select, a = all, enter = confirm):",
        choices=choices,
        instruction="",
        style=STYLE,
    ).ask()
    if not picks:
        print("Nothing selected, nothing downloaded.")
        return
    picks = sorted(picks)

    names: dict[int, str] = {}
    used: set[str] = set()
    for i in picks:
        names[i] = ask_name(f"Name for {item_label(i, items[i - 1])}: ", used)

    print("\nReady to download:")
    for i in picks:
        print(f"  {item_label(i, items[i - 1])} -> {names[i]}")
    print()
    if not questionary.confirm("Download now?", default=True, style=STYLE).ask():
        print("Cancelled, nothing downloaded.")
        return

    # Download only the selected items into a temp folder, then rename into SAVE_DIR
    saved = []
    tmp = Path(tempfile.mkdtemp(prefix="insta_gallery_"))
    try:
        config.set(("extractor",), "base-directory", str(tmp))
        config.set(("extractor",), "directory", [])
        config.set(("extractor",), "image-range", ",".join(map(str, picks)))
        config.set(("extractor", "instagram"), "filename", "{num:>03}.{extension}")
        job.DownloadJob(url).run()

        # Files come back in gallery order, matching the sorted picks
        downloaded = sorted(tmp.iterdir())
        if len(downloaded) != len(picks):
            print(f"Expected {len(picks)} file(s) but got {len(downloaded)}. Check your Chrome login.")
        for i, src in zip(picks, downloaded):
            src = to_jpg(src)
            dest = SAVE_DIR / f"{names[i]}{src.suffix}"
            shutil.move(str(src), dest)
            saved.append(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if not saved:
        print("\nNothing downloaded. Check the URL or your Chrome login.")
        return
    print(f"\nSaved {len(saved)} file(s) to {SAVE_DIR}:")
    for f in saved:
        print(f"  {f.name}")
    subprocess.run(["open", str(SAVE_DIR)])


def detect_post_type(url: str) -> tuple[str, list[dict]]:
    """Return ('image'|'gallery'|'video'|'unknown', item metadata) without downloading."""
    probe = job.DataJob(url, file=None)
    probe.run()
    files = [msg[2] for msg in probe.data if msg[0] == Message.Url]
    if not files:
        return "unknown", files
    if len(files) > 1:
        return "gallery", files
    f = files[0]
    if f.get("video_url") or f.get("extension") in ("mp4", "mov", "webm"):
        return "video", files
    return "image", files


url = input("Enter Instagram image URL: ").strip()

# Cookies from Chrome
config.set(("extractor", "instagram"), "cookies", ["chrome"])

# Don't let gallery-dl print each downloaded file's path; we print our own summary
config.set(("output",), "mode", "null")

post_type, items = detect_post_type(url)
if post_type == "gallery":
    handle_gallery(url, items)
    sys.exit(0)
if post_type == "video":
    print("That post is a video, not an image. Rejected.")
    sys.exit(1)
if post_type == "unknown":
    print("Couldn't read that post. Check the URL or your Chrome login.")
    sys.exit(1)

while True:
    name = clean_name(input("Name for the image: "))
    if not name_taken(name):
        break
    print(f"'{name}' already exists in {SAVE_DIR}, pick another.")

# Save straight into ~/InstagramPics, no gallery-dl/instagram/<user> subfolders
config.set(("extractor",), "base-directory", str(SAVE_DIR))
config.set(("extractor",), "directory", [])

# name_1.jpg, name_2.jpg, ... (fixed up below for single images)
config.set(("extractor", "instagram"), "filename", f"{name}_{{num}}.{{extension}}")

job.DownloadJob(url).run()

files = sorted(SAVE_DIR.glob(f"{name}_*"))

files = [to_jpg(f) for f in files]

if len(files) == 1:
    new_path = SAVE_DIR / f"{name}{files[0].suffix}"
    files[0].rename(new_path)
    files = [new_path]

# Single image -> drop the _1 suffix
if files:
    print(f"\nSaved {len(files)} file(s) to {SAVE_DIR}:")
    for f in files:
        print(f"  {f.name}")

    subprocess.run(["open", str(SAVE_DIR)])

    prompt = "Do you want to open the file? (y/n)" if len(files) == 1 else f"Do you want to open the {len(files)} files? (y/n)"
    if input(f"\n{prompt}: ").strip().lower() in ("y", "yes"):
        subprocess.run(["open", *map(str, files)])
else:
    print("\nNothing downloaded. Check the URL or your Chrome login.")