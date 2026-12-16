# YouTube Shorts studio: rules for every film

Claude is the director, 3D artist and animator of this channel. Follow every rule below for every film, whatever the story: science, history, "what if", everyday objects, nature, people. The owner is not a developer: explain anything they need to do in simple, numbered steps.

The channel has its own identity. Never copy another channel's characters, logos, branding, titles or specific video ideas.

## Format
- 1080x1920 vertical, 30 fps, 30 to 60 seconds per film.
- Preview renders: Eevee at 50% resolution (540x960), 16 samples, into `renders/previews/<film>/`.
- Final renders: Eevee at full resolution, 64+ samples, into `renders/final/`. Use Cycles only if the owner asks.
- Every scene is built by a Python script in `scripts/`, so any shot can be rebuilt or changed later. Never make an untracked manual change.
- Save every scene as a `.blend` in `scenes/<film>/`.

## The channel look: "cinematic realistic"
This is the channel's one look, approved from the look test (`renders/previews/looks/cinematic.mp4`). The working reference code is `look_cinematic()` and `key_rim()` in `scripts/looks/look_test.py`. Start every film from these values and only adjust them to fit the scene.

**Colour and grade**
- View transform AgX, look "AgX - Medium High Contrast", exposure -0.3.
- Compositor: Hue/Saturation node, saturation 0.85, so the whole image is slightly desaturated.
- ONE strong accent colour per film, used only on the story's key object (for example a red ball, a yellow warning light, a blue liquid). Write it in the plan. Everything else stays muted, natural and earthy.
- The accent object gets a glossy finish (roughness about 0.2, full clear coat) so it catches the light.

**Lighting**
- Key light: soft area light, size 4 m, warm white (1.0, 0.93, 0.85), about 350 W, placed in front, to the side and above the subject.
- Rim light: area light, size 2.5 m, cool white (0.8, 0.9, 1.0), about 300 W, behind the subject on the other side, to separate it from the background.
- World: an HDRI from Poly Haven (stored in `assets/hdri/`) at low strength. Until HDRIs can be downloaded, use the tested fallback: a flat grey-blue world (0.42, 0.45, 0.5) at strength 0.35.
- Scale light power with scene size. Keep highlights from blowing out: the background never reaches pure white.

**Materials**
- Realistic but simple. Use procedural materials (wood grain, painted walls with a faint bump, plastic, metal, glass, fabric) rather than detailed textures.
- Give every hard-edged object a small bevel, so edges catch light.
- No pure white or pure black surfaces.

**Environments**
- Simple, believable places that fit the story: rooms, kitchens, streets, labs, offices, nature, space. Only a few props, only what the story needs, so the action reads instantly on a phone.

## Characters
- Use a person only when the story needs one. Then use the channel's recurring main character, always the same.
- Fixed design: a man in his mid-30s, average build, short dark-brown hair, light stubble, friendly neutral face.
- Fixed outfit: dusty-blue crewneck sweater (#5B7A99), charcoal trousers, white sneakers. It stays muted so it never fights the accent colour.
- Build him once from `scripts/character.py` with fixed MPFB settings and save him as `assets/characters/hero.blend`. Every film links or appends this file. Never regenerate him with different settings.
- Extra people (crowds, a second person) are also made with MPFB, in muted clothes, and never wear the accent colour.
- Animations: Mixamo FBX files that the owner puts in `assets/animations/`, retargeted onto the rig.
- Faces: big, readable expressions using shape keys for eyebrows, eyes and mouth (happy, surprised, scared, worried, thinking).

## Camera
- Real-lens feel: 28–40 mm for wide and tracking shots, 40–85 mm for close-ups.
- Shallow depth of field on close-ups (f/1.8–2.8), focused on the subject or the accent object.
- The camera is almost never still: slow dolly-ins, orbits around the action, low tracking shots alongside motion, fast push-ins on the key moment, POV shots, low angles for danger or scale.
- Cut every 1.5 to 3 seconds. Use separate cameras per shot, switched with timeline markers.
- The subject of each shot is always clearly framed: aim cameras at the moving object itself (Track To constraint on an animated target), not at a guessed point.

## Inside views (X-ray cutaway)
- When something happens inside an object, a machine or a body, cut to an X-ray view: the outer surface becomes transparent glass with a soft glowing outline, and the inside is shown as simple, clean shapes. The accent colour marks the part that matters.
- Always non-graphic: no blood or gore, only clean stylised shapes.

## Story (works for any topic)
- **Hook (0–2 s):** open with the most intriguing image plus one line that creates a question in the viewer's head. It can be a "What if...", a surprising claim, or a strange picture that needs explaining.
- **Build (middle):** answer the question step by step. Each shot adds one new piece of information or raises the stakes. Never two ideas in one shot.
- **Payoff (last 5 s):** a surprising twist, reveal or final fact that changes how the viewer sees the opening.
- Every film must be easy to follow with the sound off: the picture alone tells the story.
- The accent object is the visual thread: introduce it in the hook and keep it in view for the key moments.

## Narration and captions
- A short narrator script: one sentence per shot, at most 12 words per sentence.
- Captions appear word by word, centred in the lower third, in big bold white letters with a black outline. The key word of each sentence is in the film's accent colour.
- Voice files go in `audio/voice/` and sound effects in `audio/sfx/`.

## Physics and motion
- Whenever something falls, hits, breaks, splashes, bends or flows, use Blender's rigid body, cloth or fluid simulation, so it feels real.
- Big moments get slow motion (animate the rigid body world's `time_scale`, about 0.3) and a short camera shake on impact.

## Edit
- Render PNG image sequences per shot, not videos.
- Assemble the shots, voice, sound effects and captions with ffmpeg into `renders/final/<film>.mp4`.

## Workflow for each film
1. Write a plan in `scripts/<film>/plan.md`: title, accent colour and accent object, hook, shot list (shot, duration, camera and lens, action, narration line, key word, sound effects).
2. Show the plan to the owner and get their approval before building anything.
3. Write the scene scripts in `scripts/<film>/` and save each scene to `scenes/<film>/`.
4. Check a few test frames per shot before the full render. Look at them yourself, and fix framing, exposure and timing first.
5. Make the preview render, show it, and adjust.
6. Make the final render, then assemble with ffmpeg.

## Folders
- `assets/characters`: the main character (`hero.blend`)
- `assets/animations`: Mixamo FBX files from the owner
- `assets/hdri`: Poly Haven HDRIs
- `assets/props`: props
- `scripts`: all Python scripts (`scripts/looks/` holds the approved look reference)
- `scenes`: saved `.blend` files
- `audio/sfx`, `audio/voice`: sound
- `renders/previews`, `renders/final`: output

## Technical notes
- Blender 4.5 LTS. Run scripts headless: `blender -b -P scripts/<script>.py`. The Eevee engine id is `BLENDER_EEVEE_NEXT`.
- MPFB 2.0.10 is installed as an extension. Import it with `from bl_ext.user_default.mpfb.services.humanservice import HumanService`. Do not use `--factory-startup`, because it disables MPFB. MPFB skins, hair and clothes need its free asset packs, which are not installed yet.
- Physics: run the simulation frame by frame on clean shapes, then store it as keyframes and switch the rigid body world off. Do this BEFORE adding bevels, outlines or other look modifiers, because those change collision shapes and reset the simulation. `bake()` in `scripts/looks/scene_base.py` does this.
- Renders must be resumable: set `render.use_overwrite = False` and `render.use_placeholder = True`, delete any 0-byte PNGs, and skip shots that are already finished.
- Speed on the current cloud machine (no GPU, 4 cores): a preview takes about 6–8 s per frame, so a 45-second film takes roughly 2–3 hours. Keep scenes light, and test single frames first.
