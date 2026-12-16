# 3D YouTube Shorts studio (Blender + Python)

Every scene is built and rendered by Python scripts with Blender 4.5 LTS (Eevee), so any shot can be rebuilt.
The channel rules (format, look, camera, story, captions) are in `CLAUDE.md`.

- `scripts/elevator/`: the film "50. katta asansör halatı koparsa?" (`plan.md`, shot code, render and assembly scripts)
- `scripts/looks/`: the look test; the approved channel look is `look_cinematic()`
- `scripts/panel/`: the live production panel generator
- `scenes/`: saved `.blend` files · `renders/`: preview and final videos
- `assets/fonts/`: Montserrat ExtraBold (SIL Open Font License) for captions

Render one shot: `blender -b -P scripts/elevator/build_shot.py -- <shot>`
All previews: `scripts/elevator/render_all.sh` · Assemble with captions: `python3 scripts/elevator/assemble.py preview`
