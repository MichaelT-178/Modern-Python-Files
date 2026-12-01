"""
Download the subtitles for a YouTube video and save them as a
cleaned-up .txt transcript.

Prompts for a YouTube URL and an output filename (".txt" is added if
missing). Uses yt-dlp to fetch the video's subtitles in WebVTT
format, uploaded captions or auto-generated ones, without downloading
the video. It then:

    - removes inline word-level timestamps and formatting tags
      (<c>, <i>, <b>, etc.)
    - removes cue settings such as "align:start position:0%"
    - removes the repeated lines produced by YouTube's rolling
      auto-captions, keeping each spoken line once
    - converts HTML entities (&amp;, &gt;, ...) to plain characters

Each line is written under the timestamp of the cue where it first
appears, so sections of the video stay easy to find.

Exits without writing if the output file already exists. Prints a
message if no English subtitles are available.
"""

import html
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def clean_vtt(raw: str) -> str:
    cues = []
    current = None

    for line in raw.splitlines():
        if "-->" in line:
            start, end = line.split("-->")
            current = {"time": f"{start.strip()} --> {end.split()[0]}", "lines": []}
            cues.append(current)
        elif current is not None:
            text = html.unescape(re.sub(r"<[^>]+>", "", line)).strip()
            if text:
                current["lines"].append(text)

    blocks = []
    previous = []

    for cue in cues:
        if not cue["lines"]:
            continue

        new_lines = [line for line in cue["lines"] if line not in previous]
        previous = cue["lines"]

        if new_lines:
            blocks.append(cue["time"] + "\n" + "\n".join(new_lines))

    return "\n\n".join(blocks) + "\n"


url = input("Enter YouTube URL: ").strip()
filename = input("Enter filename: ").strip()

if not filename.endswith(".txt"):
    filename += ".txt"

output = Path(filename).expanduser().resolve()

if output.exists():
    print("Error: File already exists.")
    raise SystemExit(1)

with TemporaryDirectory() as temp:
    command = [
        "yt-dlp",
        "--skip-download",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "en",
        "--sub-format", "vtt",
        "--quiet",
        "--no-warnings",
        "-o", str(Path(temp) / "transcript"),
        "--", url
    ]

    subprocess.run(command, check=True)

    subtitles = list(Path(temp).glob("*.vtt"))

    if subtitles:
        content = subtitles[0].read_text(encoding="utf-8")
        output.write_text(clean_vtt(content), encoding="utf-8")
        print(f"\nTranscript saved to: {output}")
    else:
        print("\nNo English subtitles found.")