# Single image -> https://www.instagram.com/p/DhDPFOnnb6_/

# Gallery Images -> https://www.instagram.com/p/Dg-TPfRDeg6/?img_index=1

import re
from pathlib import Path
import subprocess

from gallery_dl import job, config

SAVE_DIR = Path.home() / "InstagramPics"
SAVE_DIR.mkdir(exist_ok=True)


def clean_name(raw: str) -> str:
    # Keep it filesystem/format-safe: letters, digits, space, - _ .
    name = re.sub(r"[^\w\-. ]", "", raw).strip()
    return name or "instagram"


def name_taken(name: str) -> bool:
    return any(SAVE_DIR.glob(f"{name}.*")) or any(SAVE_DIR.glob(f"{name}_*"))


url = input("Enter Instagram image URL: ").strip()

while True:
    name = clean_name(input("Name for the image: "))
    if not name_taken(name):
        break
    print(f"'{name}' already exists in {SAVE_DIR}, pick another.")

# Cookies from Chrome
config.set(("extractor", "instagram"), "cookies", ["chrome"])

# Save straight into ~/InstagramPics, no gallery-dl/instagram/<user> subfolders
config.set(("extractor",), "base-directory", str(SAVE_DIR))
config.set(("extractor",), "directory", [])

# name_1.jpg, name_2.jpg, ... (fixed up below for single images)
config.set(("extractor", "instagram"), "filename", f"{name}_{{num}}.{{extension}}")

job.DownloadJob(url).run()

files = sorted(SAVE_DIR.glob(f"{name}_*"))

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