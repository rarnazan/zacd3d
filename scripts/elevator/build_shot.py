"""
Build (and optionally render) one shot of the elevator film.

    blender -b -P scripts/elevator/build_shot.py -- <shot> [--test 1,30,60] [--no-render]

--test renders only the given frames as test_XXXX.png (for checking framing).
Without it, renders the whole shot as a resumable PNG sequence:
    renders/previews/elevator/shot_XX/####.png
Scene saved to scenes/elevator/shot_XX.blend
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib as L          # noqa: E402
import shots             # noqa: E402
from shotlist import frames  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    n = int(argv[0])
    test = None
    if "--test" in argv:
        test = [int(x) for x in argv[argv.index("--test") + 1].split(",")]
    opts = shots.SHOTS[n]() or {}
    F = frames(n)
    out = L.render_setup(n, F, motion_blur=opts.get("motion_blur", False))
    os.makedirs(os.path.join(L.PROJECT, "scenes", "elevator"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(L.PROJECT, "scenes", "elevator", f"shot_{n:02d}.blend"))
    if "--no-render" in argv:
        return
    sc = bpy.context.scene
    if test:
        sc.render.use_overwrite = True
        for f in test:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(out, f"test_{f:04d}")
            bpy.ops.render.render(write_still=True)
    else:
        for f in range(1, F + 1):          # skip existing frames (resume)
            p = os.path.join(out, f"{f:04d}.png")
            if os.path.exists(p) and os.path.getsize(p) > 0:
                continue
            sc.frame_set(f)
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
    print("SHOT_DONE", n)


main()
