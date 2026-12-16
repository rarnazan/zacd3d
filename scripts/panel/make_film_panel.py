"""
Builds the live film panel (panel/index.html) for the elevator film.
    python3 scripts/panel/make_film_panel.py
Reads renders/previews/elevator/status.json and the PNG frames per shot.
"""
import base64, glob, json, os, subprocess, sys, time

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PROJECT, "scripts", "elevator"))
from shotlist import SHOTS, frames  # noqa: E402

PREV = os.path.join(PROJECT, "renders", "previews", "elevator")
OUT = os.path.join(PROJECT, "panel", "index.html")
DEFAULT_SPF = 7.0      # seconds per frame on this machine (no GPU)
BUILD_SEC = 240        # rough time to build + test one shot


def thumb(path):
    try:
        data = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=160:-1", "-q:v", "6",
                               "-f", "mjpeg", "-"], capture_output=True, check=True).stdout
        return "data:image/jpeg;base64," + base64.b64encode(data).decode()
    except Exception:
        return ""


def main():
    sp = os.path.join(PREV, "status.json")
    st = json.load(open(sp)) if os.path.exists(sp) else {}
    now = time.time()
    rows, done, total, gaps = [], 0, 0, []
    for i, (sec, title, say, key) in enumerate(SHOTS, start=1):
        d = os.path.join(PREV, f"shot_{i:02d}")
        fr = sorted(f for f in glob.glob(os.path.join(d, "[0-9][0-9][0-9][0-9].png")) if os.path.getsize(f) > 0)
        tot = frames(i)
        n = min(len(fr), tot)
        s = st.get("shots", {}).get(str(i), {}).get("state", "wait")
        if s == "render" and n > 3:
            t = sorted(os.path.getmtime(f) for f in fr[-20:])
            gaps += [b - a for a, b in zip(t, t[1:])]
        tests = sorted(glob.glob(os.path.join(d, "test_*.png")))
        img = thumb(fr[-1]) if fr else (thumb(tests[-1]) if tests else "")
        rows.append(dict(i=i, title=title, say=say, key=key, sec=str(sec).replace(".", ","),
                         n=n, total=tot, state=s, img=img))
        done += n
        total += tot
    gaps.sort()
    spf = gaps[len(gaps) // 2] if gaps else st.get("spf", DEFAULT_SPF)
    unbuilt = sum(1 for r in rows if r["state"] in ("wait", "build", "test"))
    remaining = (total - done) * spf + (unbuilt * BUILD_SEC if st.get("phase") == "build" else 0)
    finished = st.get("phase") == "review" and done >= total
    stopped = st.get("phase") == "stopped"
    data = dict(updated=time.strftime("%H:%M", time.gmtime(now)), eta=0 if finished or stopped else now + remaining,
                done=done, total=total, finished=finished, stopped=stopped, rows=rows,
                phase=st.get("phase", "plan"), step=st.get("step", "Hazırlanıyor"))
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "film_template.html")).read()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write(tpl.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/")))
    print(f"panel: {done}/{total} frames, {round(remaining / 60)} min left, spf {spf:.1f}")


main()
