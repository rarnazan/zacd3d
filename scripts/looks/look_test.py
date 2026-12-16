"""
Render the same 8-second domino shot in one of five 3D looks.

    blender -b -P scripts/looks/look_test.py -- <look> [--frames 30,100] [--no-render]

Looks: cinematic, clay, toon, paper, xray
Output: renders/previews/looks/<look>/####.png  (preview: 540x960, Eevee)
Scene:  scenes/looks/look_<look>.blend
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_base as sb  # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ACCENT = (0.85, 0.06, 0.04)  # the film's one accent colour (the ball)


# ---------------------------------------------------------------- helpers
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links


def principled(name, color, rough=0.5, metal=0.0, coat=0.0, sss=0.0, bump=None):
    """bump = (noise_scale, strength) or None."""
    m, n, l = new_mat(name)
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.3, 0.15, 0.1)
        b.inputs["Subsurface Scale"].default_value = 0.05
    if bump:
        tex = n.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = bump[0]
        tex.inputs["Detail"].default_value = 6
        bn = n.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump[1]
        l.new(tex.outputs["Fac"], bn.inputs["Height"])
        l.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def wood(name, c1, c2, scale=3.0, rough=0.45):
    m, n, l = new_mat(name)
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    w = n.new("ShaderNodeTexWave")
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = 6
    w.inputs["Detail"].default_value = 4
    w.bands_direction = "X"
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].color = (*c2, 1)
    l.new(w.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def world_color(color, strength=1.0):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    return w


def area_light(name, loc, target, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    sb.look_at(o, target)
    return o


def key_rim(key_e=350, rim_e=300, key_col=(1, 0.93, 0.85), rim_col=(0.8, 0.9, 1)):
    """The channel's standard rig: one key light and one rim light."""
    area_light("Key", (-3.5, -4.5, 4.0), (0, 0, 0), key_e, 4.0, key_col)
    area_light("Rim", (3.5, 3.0, 2.5), (0, 0, 0), rim_e, 2.5, rim_col)


def modifier(obj, kind, **props):
    m = obj.modifiers.new(kind.title(), kind)
    for k, v in props.items():
        setattr(m, k, v)
    return m


def compositor():
    scene = bpy.context.scene
    scene.use_nodes = True
    tree = scene.node_tree
    for nd in list(tree.nodes):
        tree.nodes.remove(nd)
    rl = tree.nodes.new("CompositorNodeRLayers")
    out = tree.nodes.new("CompositorNodeComposite")
    return tree, rl, out


def glare(tree, src, dst, size=7, threshold=0.6):
    g = tree.nodes.new("CompositorNodeGlare")
    for attr, val in (("glare_type", "FOG_GLOW"), ("size", size), ("threshold", threshold), ("quality", "MEDIUM")):
        if hasattr(g, attr):
            try:
                setattr(g, attr, val)
            except Exception:
                pass
    for sock, val in (("Threshold", threshold), ("Size", size / 9.0), ("Strength", 1.0)):
        if sock in g.inputs:
            g.inputs[sock].default_value = val
    tree.links.new(src, g.inputs["Image"])
    tree.links.new(g.outputs["Image"], dst)
    return g


def look_view(view="AgX", look="None", exposure=0.0):
    vs = bpy.context.scene.view_settings
    vs.view_transform = view
    try:
        vs.look = look
    except TypeError:
        vs.look = "None"
    vs.exposure = exposure


# ---------------------------------------------------------------- looks
def look_cinematic(o):
    """The channel look: realistic, soft light, desaturated, one red accent, DOF."""
    world_color((0.42, 0.45, 0.5), 0.35)
    key_rim()
    assign(o["floor"], wood("FloorWood", (0.16, 0.10, 0.06), (0.28, 0.18, 0.11), 1.2, 0.55))
    assign(o["wall"], principled("WallPaint", (0.52, 0.52, 0.50), 0.9, bump=(40, 0.05)))
    tw = wood("TableWood", (0.30, 0.17, 0.08), (0.45, 0.28, 0.14), 2.5, 0.35)
    for t in o["table"]:
        assign(t, tw)
    dm = principled("Ivory", (0.78, 0.75, 0.68), 0.25, coat=0.3)
    for d in o["dominoes"]:
        modifier(d, "BEVEL", width=0.008, segments=2)
        assign(d, dm)
    assign(o["ball"], principled("RedGloss", ACCENT, 0.18, coat=1.0))
    look_view("AgX", "AgX - Medium High Contrast", -0.3)
    tree, rl, out = compositor()
    hs = tree.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 0.85
    tree.links.new(rl.outputs["Image"], hs.inputs["Image"])
    tree.links.new(hs.outputs["Image"], out.inputs["Image"])


def look_clay(o):
    """Stop-motion clay: lumpy matte plasticine, fingerprints, pastel set, on twos."""
    world_color((0.9, 0.7, 0.5), 0.3)
    area_light("Key", (-3, -4, 5), (0, 0, 0), 450, 3.0, (1, 0.93, 0.85))
    area_light("Rim", (3.5, 3.0, 2.5), (0, 0, 0), 250, 2.0, (1, 0.85, 0.7))

    def clay(name, col):
        m, n, l = new_mat(name)
        b = n["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value = 0.55
        b.inputs["Subsurface Weight"].default_value = 0.25
        b.inputs["Subsurface Scale"].default_value = 0.03
        v = n.new("ShaderNodeTexVoronoi")          # fingerprint dents
        v.inputs["Scale"].default_value = 14
        nz = n.new("ShaderNodeTexNoise")           # soft lumps
        nz.inputs["Scale"].default_value = 4
        mix = n.new("ShaderNodeMath")
        mix.operation = "ADD"
        l.new(v.outputs["Distance"], mix.inputs[0])
        l.new(nz.outputs["Fac"], mix.inputs[1])
        bn = n.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = 0.6
        l.new(mix.outputs["Value"], bn.inputs["Height"])
        l.new(bn.outputs["Normal"], b.inputs["Normal"])
        return m

    tex = bpy.data.textures.new("Lumps", "CLOUDS")
    tex.noise_scale = 0.25

    def squish(obj, strength=0.02, levels=2):
        modifier(obj, "BEVEL", width=0.02, segments=2)
        modifier(obj, "SUBSURF", levels=levels, render_levels=levels)
        modifier(obj, "DISPLACE", texture=tex, strength=strength, mid_level=0.5)

    assign(o["floor"], clay("ClayFloor", (0.75, 0.45, 0.2)))
    assign(o["wall"], clay("ClayWall", (0.2, 0.45, 0.55)))
    tm = clay("ClayTable", (0.2, 0.45, 0.2))
    for t in o["table"]:
        squish(t, 0.03, 1)
        assign(t, tm)
    cols = [(0.95, 0.45, 0.15), (0.95, 0.75, 0.1), (0.15, 0.35, 0.85), (0.9, 0.88, 0.8)]
    for i, d in enumerate(o["dominoes"]):
        squish(d, 0.02, 2)
        assign(d, clay(f"ClayDom{i % 4}", cols[i % 4]) if i < 4 else bpy.data.materials[f"ClayDom{i % 4}"])
    modifier(o["ball"], "DISPLACE", texture=tex, strength=0.03)
    assign(o["ball"], clay("ClayBall", (0.9, 0.12, 0.08)))
    look_view("AgX", "AgX - Base Contrast")
    bpy.context.scene.frame_step = 2   # stop-motion "on twos"


def look_toon(o):
    """Cel-shaded cartoon: flat colour bands and bold black outlines."""
    world_color((0.55, 0.8, 1.0), 1.0)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4
    so = bpy.data.objects.new("Sun", sun)
    bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))

    def toon(name, col):
        m, n, l = new_mat(name)
        n.remove(n["Principled BSDF"])
        dif = n.new("ShaderNodeBsdfDiffuse")
        s2r = n.new("ShaderNodeShaderToRGB")
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        e = ramp.color_ramp.elements
        e[0].color = (0.45, 0.45, 0.55, 1)
        e[1].position = 0.12
        e[1].color = (1, 1, 1, 1)
        mul = n.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs[7].default_value = (*col, 1)
        em = n.new("ShaderNodeEmission")
        l.new(dif.outputs[0], s2r.inputs[0])
        l.new(s2r.outputs["Color"], ramp.inputs["Fac"])
        l.new(ramp.outputs["Color"], mul.inputs[6])
        l.new(mul.outputs[2], em.inputs["Color"])
        l.new(em.outputs[0], n["Material Output"].inputs["Surface"])
        return m

    ink, n, l = new_mat("Ink")
    n.remove(n["Principled BSDF"])
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0, 0, 0, 1)
    l.new(em.outputs[0], n["Material Output"].inputs["Surface"])
    ink.use_backface_culling = True

    def outline(obj, mat, thick=0.012):
        assign(obj, mat)
        obj.data.materials.append(ink)
        modifier(obj, "SOLIDIFY", thickness=thick, offset=1, use_flip_normals=True, material_offset=1)

    outline(o["floor"], toon("ToonFloor", (0.95, 0.85, 0.6)), 0)
    assign(o["wall"], toon("ToonWall", (1.0, 0.65, 0.55)))
    tm = toon("ToonTable", (0.6, 0.35, 0.2))
    for t in o["table"]:
        outline(t, tm, 0.025)
    dm = toon("ToonDom", (1, 1, 1))
    for d in o["dominoes"]:
        outline(d, dm, 0.012)
    outline(o["ball"], toon("ToonBall", (1.0, 0.1, 0.05)), 0.012)
    look_view("Standard")


def look_paper(o):
    """Low-poly papercraft: faceted folded paper, soft pastel colours, paper grain."""
    world_color((0.98, 0.9, 0.8), 0.3)
    area_light("Key", (-3, -4, 5), (0, 0, 0), 450, 1.0, (1, 0.95, 0.88))
    area_light("Rim", (3.5, 3.0, 2.5), (0, 0, 0), 200, 1.5)

    def paper(name, col):
        return principled(name, col, 0.95, bump=(180, 0.12))

    # Faceted low-poly ball and folded backdrop
    bm = bpy.data.meshes.new("IcoBall")
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=1, radius=sb.BALL_R)
    b.to_mesh(bm)
    b.free()
    o["ball"].data = bm
    assign(o["floor"], paper("PaperFloor", (0.35, 0.6, 0.55)))
    modifier(o["wall"], "SUBSURF", subdivision_type="SIMPLE", levels=3, render_levels=3)
    tex = bpy.data.textures.new("Folds", "VORONOI")
    tex.noise_scale = 1.4
    modifier(o["wall"], "DISPLACE", texture=tex, strength=0.4, direction="Y")
    assign(o["wall"], paper("PaperWall", (0.95, 0.6, 0.35)))
    tm = paper("PaperTable", (0.25, 0.35, 0.7))
    for t in o["table"]:
        assign(t, tm)
    cols = [(0.95, 0.93, 0.85), (0.98, 0.8, 0.25)]
    mats = [paper(f"PaperDom{i}", c) for i, c in enumerate(cols)]
    for i, d in enumerate(o["dominoes"]):
        assign(d, mats[i % 2])
    assign(o["ball"], paper("PaperBall", (0.9, 0.15, 0.1)))
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH":
            for p in ob.data.polygons:
                p.use_smooth = False
    look_view("AgX", "AgX - Base Contrast")


def look_xray(o):
    """X-ray hologram: glass shells with glowing outlines on dark, glowing core."""
    world_color((0.005, 0.01, 0.025), 1.0)

    def glass(name, col, core=0.0, floor_grid=False):
        m, n, l = new_mat(name)
        n.remove(n["Principled BSDF"])
        lw = n.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.25
        pw = n.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = 2.0
        l.new(lw.outputs["Facing"], pw.inputs[0])
        em = n.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*col, 1)
        tr = n.new("ShaderNodeBsdfTransparent")
        mix = n.new("ShaderNodeMixShader")
        strength = n.new("ShaderNodeMath")
        strength.operation = "MULTIPLY_ADD"
        strength.inputs[1].default_value = 6.0
        strength.inputs[2].default_value = core
        l.new(pw.outputs[0], strength.inputs[0])
        l.new(strength.outputs[0], em.inputs["Strength"])
        fac = n.new("ShaderNodeMath")
        fac.operation = "MAXIMUM"
        fac.inputs[1].default_value = 1.0 if core else 0.0
        l.new(pw.outputs[0], fac.inputs[0])
        l.new(fac.outputs[0], mix.inputs["Fac"])
        l.new(tr.outputs[0], mix.inputs[1])
        l.new(em.outputs[0], mix.inputs[2])
        l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
        m.surface_render_method = "BLENDED"
        m.use_transparency_overlap = True
        return m

    def grid(name, col):
        m, n, l = new_mat(name)
        n.remove(n["Principled BSDF"])
        tc = n.new("ShaderNodeTexCoord")
        bricks = n.new("ShaderNodeTexBrick")
        bricks.offset = 0
        bricks.squash = 1
        bricks.inputs["Mortar Size"].default_value = 0.03
        bricks.inputs["Scale"].default_value = 1.0
        bricks.inputs["Color1"].default_value = (0, 0, 0, 1)
        bricks.inputs["Color2"].default_value = (0, 0, 0, 1)
        bricks.inputs["Mortar"].default_value = (*col, 1)
        bricks.inputs["Row Height"].default_value = 0.5
        bricks.inputs["Brick Width"].default_value = 0.5
        em = n.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.5
        l.new(tc.outputs["Object"], bricks.inputs["Vector"])
        l.new(bricks.outputs["Color"], em.inputs["Color"])
        l.new(em.outputs[0], n["Material Output"].inputs["Surface"])
        return m

    cyan = (0.1, 0.75, 1.0)
    assign(o["floor"], grid("Grid", (0.02, 0.15, 0.25)))
    o["wall"].hide_render = True
    tm = glass("GlassTable", cyan)
    for t in o["table"]:
        assign(t, tm)
    dm = glass("GlassDom", cyan)
    for d in o["dominoes"]:
        assign(d, dm)
    assign(o["ball"], glass("Core", (1.0, 0.35, 0.05), core=3.0))
    look_view("AgX", "AgX - High Contrast")
    tree, rl, out = compositor()
    glare(tree, rl.outputs["Image"], out.inputs["Image"], size=8, threshold=0.4)


LOOKS = {"cinematic": look_cinematic, "clay": look_clay, "toon": look_toon,
         "paper": look_paper, "xray": look_xray}


# ---------------------------------------------------------------- main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["cinematic"]
    look = argv[0]
    frames = None
    if "--frames" in argv:
        frames = [int(x) for x in argv[argv.index("--frames") + 1].split(",")]
    no_render = "--no-render" in argv

    objs = sb.build()
    track = sb.bake()          # physics on clean shapes, stored as keyframes
    info = sb.setup_cameras(objs, track)
    LOOKS[look](objs)          # then the look (safe: the simulation is now keyframes)

    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_EEVEE_NEXT"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 50   # preview: half res
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_shadows = True
    r.use_overwrite = False      # resume: skip frames that already exist
    r.use_placeholder = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    out_dir = os.path.join(PROJECT, "renders", "previews", "looks", look)
    os.makedirs(out_dir, exist_ok=True)
    r.filepath = os.path.join(out_dir, "")

    blend_dir = os.path.join(PROJECT, "scenes", "looks")
    os.makedirs(blend_dir, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, f"look_{look}.blend"))
    print("KEY MOMENTS", info)
    if no_render:
        return
    if frames:
        for f in frames:
            scene.frame_set(f)
            r.filepath = os.path.join(out_dir, f"test_{f:04d}")
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
    print("DONE", look)


main()
