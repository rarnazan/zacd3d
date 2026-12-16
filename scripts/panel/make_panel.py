"""
Builds the live render panel (panel/index.html) from the render folders.
Run with plain python3:  python3 scripts/panel/make_panel.py
Reads renders/previews/looks/<look>/####.png and renders/previews/looks/status.json
"""
import base64
import glob
import html
import json
import os
import subprocess
import time

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOOK_DIR = os.path.join(PROJECT, "renders", "previews", "looks")
OUT = os.path.join(PROJECT, "panel", "index.html")
LOOKS = [
    ("clay", "Kil (stop-motion)", "Elle yoğrulmuş hamur, parmak izleri, saniyede 15 kare"),
    ("cinematic", "Sinematik gerçekçi", "Kanalın ana görünümü: yumuşak ışık, sönük renkler, kırmızı vurgu"),
    ("toon", "Çizgi film", "Düz renk bantları ve kalın siyah çizgiler"),
    ("paper", "Kâğıt / low-poly", "Katlanmış kâğıt, köşeli top, pastel renkler"),
    ("xray", "Röntgen hologram", "Parlayan cam kabuklar, karanlık zemin, turuncu çekirdek"),
]
TOTAL = {"clay": 120}  # clay renders every 2nd frame (on twos)
# seconds per frame measured in test renders (no GPU); corrected live by the measured speed
EXPECTED = {"clay": 11.0, "cinematic": 4.0, "toon": 3.0, "paper": 3.0, "xray": 3.0}


def thumb(path):
    try:
        data = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=180:-1", "-q:v", "6", "-f", "mjpeg", "-"],
            capture_output=True, check=True).stdout
        return "data:image/jpeg;base64," + base64.b64encode(data).decode()
    except Exception:
        return ""


def main():
    status = {}
    sp = os.path.join(LOOK_DIR, "status.json")
    if os.path.exists(sp):
        status = json.load(open(sp))
    now = time.time()
    rows, done_total, all_total = [], 0, 0
    rates = []
    for key, name, desc in LOOKS:
        frames = sorted(glob.glob(os.path.join(LOOK_DIR, key, "[0-9][0-9][0-9][0-9].png")))
        total = TOTAL.get(key, 240)
        n = min(len(frames), total)
        st = status.get(key, {})
        state = st.get("state", "wait")
        if state == "run" and n > 5:   # speed from the frame files' own timestamps
            t = sorted(os.path.getmtime(f) for f in frames[-30:])
            gaps = sorted(b - a for a, b in zip(t, t[1:]))
            rates.append(gaps[len(gaps) // 2])   # median: ignores pauses/restarts
        done_total += n
        all_total += total
        img = thumb(frames[-1]) if frames else ""
        rows.append(dict(key=key, name=name, desc=desc, n=n, total=total, state=state, img=img,
                         video=st.get("video", "")))
    ratio = 1.0
    run = [r for r in rows if r["state"] == "run"]
    if rates and run:
        ratio = rates[0] / EXPECTED[run[0]["key"]]
    remaining = sum((r["total"] - r["n"]) * EXPECTED[r["key"]] * ratio + 40
                    for r in rows if r["state"] != "done")
    finished = all(r["state"] == "done" for r in rows) and status.get("_final") == "done"
    stopped = status.get("_final") == "stopped"
    eta = 0 if (finished or stopped) else now + remaining
    data = dict(updated=time.strftime("%H:%M", time.gmtime(now)), now=now, eta=eta, done=done_total,
                total=all_total, finished=finished, stopped=stopped, rows=rows, step=status.get("_step", "Hazırlanıyor"))
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")).read()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    payload = json.dumps(data).replace("</", "<\\/")
    open(OUT, "w").write(tpl.replace("/*DATA*/null", payload))
    print("panel:", done_total, "/", all_total, "frames, eta in", round(remaining / 60, 1), "min")


main()
