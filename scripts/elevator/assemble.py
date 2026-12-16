"""
Assemble the elevator film from the rendered PNG sequences with ffmpeg.

    python3 scripts/elevator/assemble.py [preview|final]

- one MP4 per shot:  renders/<previews|final>/elevator/clips/shot_XX.mp4
- the whole film with word-by-word captions (key word in the accent colour):
      preview -> renders/previews/elevator/elevator_preview.mp4
      final   -> renders/final/elevator.mp4
Captions: Montserrat ExtraBold, white with a black outline, centred in the lower third.
Shots that are not rendered yet are skipped (the film is shorter).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shotlist import SHOTS, FPS, ACCENT_HEX, frames  # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(HERE))
FONT_DIR = os.path.join(PROJECT, "assets", "fonts")


def ass_color(hexcol):
    h = hexcol.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&"


def ts(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def caption_events(sentence, key, t0, dur):
    """Word-by-word: the full sentence is laid out from the start (no jumping),
    unspoken words are fully transparent; each new word appears in turn."""
    words = sentence.split()
    n = len(words)
    speak = dur * 0.82
    times = [t0 + 0.08 + speak * i / n for i in range(n)] + [t0 + dur]
    accent = ass_color(ACCENT_HEX)
    events = []
    for i in range(n):
        parts = []
        for j, w in enumerate(words):
            clean = w.strip(".,?!:;'\"").lower()
            is_key = clean == key.lower() or clean.startswith(key.lower())
            col = f"\\c{accent}" if is_key else "\\c&H00FFFFFF&"
            alpha = "\\alpha&H00&" if j <= i else "\\alpha&HFF&"
            parts.append(f"{{{col}{alpha}}}{w}")
        events.append((times[i], times[i + 1], " ".join(parts)))
    return events


def write_ass(path, rendered):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Montserrat ExtraBold,82,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,7,2,2,90,90,360,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    t = 0.0
    for i in rendered:
        sec, title, say, key = SHOTS[i - 1]
        for a, b, txt in caption_events(say, key, t, sec):
            lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}")
        t += sec
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")


def run(cmd):
    subprocess.run(cmd, check=True)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    root = os.path.join(PROJECT, "renders", "previews" if mode == "preview" else "final", "elevator")
    clips = os.path.join(root, "clips")
    os.makedirs(clips, exist_ok=True)
    rendered = []
    for i in range(1, len(SHOTS) + 1):
        d = os.path.join(root, f"shot_{i:02d}")
        pngs = [f for f in os.listdir(d) if f[:4].isdigit() and f.endswith(".png")] if os.path.isdir(d) else []
        if len(pngs) < frames(i):
            print(f"shot {i}: {len(pngs)}/{frames(i)} frames, skipped")
            continue
        out = os.path.join(clips, f"shot_{i:02d}.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(d, "%04d.png"),
             "-frames:v", str(frames(i)), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out])
        rendered.append(i)
    if not rendered:
        print("nothing rendered yet")
        return
    lst = os.path.join(clips, "list.txt")
    open(lst, "w").write("".join(f"file 'shot_{i:02d}.mp4'\n" for i in rendered))
    raw = os.path.join(clips, "all_raw.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
    ass = os.path.join(clips, "captions.ass")
    write_ass(ass, rendered)
    final = os.path.join(root, "elevator_preview.mp4") if mode == "preview" else os.path.join(PROJECT, "renders", "final", "elevator.mp4")
    esc = lambda p: p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", f"ass='{esc(ass)}':fontsdir='{esc(FONT_DIR)}'",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", final])
    print("film:", final, "shots:", rendered)


main()
