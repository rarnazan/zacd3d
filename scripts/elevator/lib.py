"""
Shared building blocks for the elevator film.
Channel look (CLAUDE.md "cinematic realistic"), materials, building, shaft,
car, ropes, governor, X-ray material, sparks/dust, cameras, render setup.

Units: metres. Floor k (1..50) has its floor at z = (k-1) * FLOOR_H.
The shaft is centred on x=y=0; the car's origin is the centre of its floor.
"""
import math
import os
import random

import bpy
import bmesh
from mathutils import Matrix, Vector

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS = 30
FLOOR_H = 3.5
FLOORS = 50
TOP_Z = FLOORS * FLOOR_H              # 175 m
SHAFT_X, SHAFT_Y = 1.25, 1.35          # inner half sizes
CAR_W, CAR_D, CAR_H = 1.6, 1.5, 2.45
RAIL_X = 1.02
ROPE_N = 6
ROPE_R = 0.016
GOV_POS = Vector((0.78, -1.05, 0))     # x,y of the yellow governor rope
ACCENT = (0.90, 0.58, 0.01)            # safety yellow #F2B705 (linear-ish)
XRAY_CYAN = (0.25, 0.75, 1.0)


def floor_z(k):
    return (k - 1) * FLOOR_H


# ------------------------------------------------------------------ scene
def reset(frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, frames
    return sc


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def empty(name, loc=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None))
    e.location = loc
    return e


def box(name, size, loc, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        m = o.modifiers.new("Bevel", "BEVEL")
        m.width, m.segments = bevel, 2
    if mat:
        o.data.materials.append(mat)
    return o


def cyl(name, r, depth, loc, mat=None, verts=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=verts, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        o.data.materials.append(mat)
    return o


def segment(name, a, b, r, mat, verts=12):
    """Cylinder from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = cyl(name, r, d.length, (a + b) / 2, mat, verts)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o


def text(name, body, loc, size, mat, rot=(math.radians(90), 0, 0), align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = 0.004
    fp = os.path.join(PROJECT, "assets", "fonts", "Montserrat-ExtraBold.ttf")
    if os.path.exists(fp):
        cu.font = bpy.data.fonts.load(fp, check_existing=True)
    o = link(bpy.data.objects.new(name, cu))
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(mat)
    return o


# ------------------------------------------------------------------ materials
_MATS = {}


def mat(name, color, rough=0.5, metal=0.0, coat=0.0, bump=None, emit=None, emit_strength=0.0):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if bump:
        t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = bump[0]
        t.inputs["Detail"].default_value = 8
        bn = n.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump[1]
        l.new(t.outputs["Fac"], bn.inputs["Height"])
        l.new(bn.outputs["Normal"], b.inputs["Normal"])
    _MATS[name] = m
    return m


def emission(name, color, strength=5.0):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.remove(n["Principled BSDF"])
    e = n.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    l.new(e.outputs[0], n["Material Output"].inputs["Surface"])
    _MATS[name] = m
    return m


def M():
    """The film's standard materials (created on first use)."""
    return dict(
        concrete=mat("Concrete", (0.32, 0.31, 0.29), 0.92, bump=(18, 0.25)),
        dark_concrete=mat("DarkConcrete", (0.12, 0.12, 0.12), 0.95, bump=(18, 0.25)),
        steel=mat("BrushedSteel", (0.55, 0.56, 0.57), 0.32, metal=1.0, bump=(400, 0.03)),
        dark_steel=mat("DarkSteel", (0.12, 0.12, 0.13), 0.4, metal=1.0),
        rope=mat("Rope", (0.22, 0.22, 0.23), 0.38, metal=1.0, bump=(250, 0.4)),
        rail=mat("Rail", (0.18, 0.19, 0.2), 0.35, metal=1.0),
        yellow=mat("SafetyYellow", ACCENT, 0.2, coat=1.0),        # the accent: glossy
        floor_paint=mat("FloorPaint", (0.08, 0.08, 0.08), 0.6),
        white_paint=mat("NumberPaint", (0.62, 0.6, 0.55), 0.7),
        grey_machine=mat("Machine", (0.20, 0.24, 0.26), 0.45, metal=0.6),
    )


def xray(name, color=XRAY_CYAN, core=0.0, outline=6.0):
    """Glass shell with a glowing outline; core>0 makes it glow solidly."""
    key = f"{name}"
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.remove(n["Principled BSDF"])
    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    pw = n.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.0
    l.new(lw.outputs["Facing"], pw.inputs[0])
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    st = n.new("ShaderNodeMath")
    st.operation = "MULTIPLY_ADD"
    st.inputs[1].default_value = outline
    st.inputs[2].default_value = core
    l.new(pw.outputs[0], st.inputs[0])
    l.new(st.outputs[0], em.inputs["Strength"])
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    fac = n.new("ShaderNodeMath")
    fac.operation = "MAXIMUM"
    fac.inputs[1].default_value = 1.0 if core else 0.0
    l.new(pw.outputs[0], fac.inputs[0])
    l.new(fac.outputs[0], mx.inputs["Fac"])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], n["Material Output"].inputs["Surface"])
    m.surface_render_method = "BLENDED"
    m.use_transparency_overlap = True
    _MATS[key] = m
    return m


def set_all_materials(objs, m):
    for o in objs:
        if o.type in ("MESH", "CURVE", "FONT"):
            o.data.materials.clear()
            o.data.materials.append(m)


# ------------------------------------------------------------------ look
def area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    look_at(o, target)
    return o


def point(name, loc, energy, color=(1, 0.9, 0.8), radius=0.1):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = energy, color, radius
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    return o


def key_rim(target, key_dir=(-1.0, -1.3, 1.0), dist=4.0, scale=1.0):
    """Channel rig: warm soft key in front/side/above, cool rim behind on the other side."""
    t = Vector(target)
    kd = Vector(key_dir).normalized()
    rd = Vector((-kd.x, -kd.y, 0.6)).normalized()
    k = area("Key", t + kd * dist, t, 350 * scale * (dist / 4) ** 2, 4.0 * dist / 4, (1.0, 0.93, 0.85))
    r = area("Rim", t + rd * dist, t, 300 * scale * (dist / 4) ** 2, 2.5 * dist / 4, (0.8, 0.9, 1.0))
    return k, r


def world(color=(0.42, 0.45, 0.5), strength=0.35):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    return w


def look_at(o, target):
    d = Vector(target) - o.location
    o.rotation_mode = "XYZ"
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def channel_grade(saturation=0.85, sepia=False, mist=False, glow=False):
    """AgX Medium High Contrast, exposure -0.3, saturation 0.85 (channel look)."""
    sc = bpy.context.scene
    vs = sc.view_settings
    vs.view_transform = "AgX"
    vs.look = "AgX - Medium High Contrast"
    vs.exposure = -0.3
    sc.use_nodes = True
    tree = sc.node_tree
    for nd in list(tree.nodes):
        tree.nodes.remove(nd)
    rl = tree.nodes.new("CompositorNodeRLayers")
    out = tree.nodes.new("CompositorNodeComposite")
    cur = rl.outputs["Image"]
    if mist:
        sc.view_layers[0].use_pass_mist = True
        sc.world.mist_settings.start = 80
        sc.world.mist_settings.depth = 500
        mx = tree.nodes.new("CompositorNodeMixRGB")
        mx.inputs[2].default_value = (0.55, 0.55, 0.52, 1)
        tree.links.new(rl.outputs["Mist"], mx.inputs["Fac"])
        tree.links.new(cur, mx.inputs[1])
        cur = mx.outputs[0]
    if glow:
        g = tree.nodes.new("CompositorNodeGlare")
        for attr, val in (("glare_type", "FOG_GLOW"), ("quality", "MEDIUM")):
            try:
                setattr(g, attr, val)
            except Exception:
                pass
        for sock, val in (("Threshold", 0.5), ("Strength", 1.0)):
            if sock in g.inputs:
                g.inputs[sock].default_value = val
        if hasattr(g, "threshold"):
            g.threshold = 0.5
        tree.links.new(cur, g.inputs["Image"])
        cur = g.outputs["Image"]
    hs = tree.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 0.2 if sepia else saturation
    tree.links.new(cur, hs.inputs["Image"])
    cur = hs.outputs["Image"]
    if sepia:
        cb = tree.nodes.new("CompositorNodeColorBalance")
        cb.correction_method = "LIFT_GAMMA_GAIN"
        cb.gain = (1.08, 1.0, 0.86)
        cb.lift = (1.02, 1.0, 0.97)
        tree.links.new(cur, cb.inputs["Image"])
        cur = cb.outputs["Image"]
    tree.links.new(cur, out.inputs["Image"])


# ------------------------------------------------------------------ building blocks
def shaft(z_lo, z_hi, numbers=None, doors=None, hide=(), mats=None):
    """Concrete shaft walls between z_lo..z_hi, guide rails, floor numbers and
    landing doors for the floors in `numbers`/`doors`. hide: walls to leave out
    ('-y','+y','-x','+x') for cutaway shots."""
    m = mats or M()
    h = z_hi - z_lo
    zc = (z_lo + z_hi) / 2
    t = 0.25
    walls = {}
    spec = {"+y": ((SHAFT_X * 2 + 2 * t, t, h), (0, SHAFT_Y + t / 2, zc)),
            "-y": ((SHAFT_X * 2 + 2 * t, t, h), (0, -SHAFT_Y - t / 2, zc)),
            "+x": ((t, SHAFT_Y * 2, h), (SHAFT_X + t / 2, 0, zc)),
            "-x": ((t, SHAFT_Y * 2, h), (-SHAFT_X - t / 2, 0, zc))}
    for k, (sz, loc) in spec.items():
        if k not in hide:
            walls[k] = box(f"Wall{k}", sz, loc, m["concrete"])
    rails = []
    for sx in (-1, 1):
        x = sx * RAIL_X
        rails.append(box(f"Rail{sx}", (0.03, 0.14, h), (x, 0, zc), m["rail"]))
        rails.append(box(f"RailFoot{sx}", (0.14, 0.03, h), (x + sx * 0.09, 0, zc), m["rail"]))
        rails.append(box(f"RailBracket{sx}", (0.22, 0.04, h), (x + sx * 0.12, 0.05, zc), m["dark_steel"]))
    objs = dict(walls=walls, rails=rails, numbers=[], doors=[])
    for k in numbers or []:
        z = floor_z(k) + 1.4
        if z_lo < z < z_hi and "+y" not in hide:
            objs["numbers"].append(text(f"Num{k}", str(k), (-0.55, SHAFT_Y - 0.002, z), 0.42, m["white_paint"]))
    for k in doors or []:
        z = floor_z(k)
        if z_lo < z + 1.1 < z_hi and "-y" not in hide:
            d = box(f"Door{k}", (1.0, 0.06, 2.15), (0, -SHAFT_Y + 0.02, z + 1.075), m["dark_steel"], 0.01)
            sill = box(f"Sill{k}", (1.2, 0.12, 0.05), (0, -SHAFT_Y + 0.05, z - 0.02), m["steel"])
            objs["doors"] += [d, sill]
    # thin floor-line ledges every floor (give speed cues)
    for k in range(1, FLOORS + 1):
        z = floor_z(k) - 0.15
        if z_lo < z < z_hi and "+x" not in hide:
            objs["doors"].append(box(f"Ledge{k}", (0.06, SHAFT_Y * 2, 0.08), (SHAFT_X - 0.03, 0, z), m["dark_concrete"]))
    return objs


def car(z=0.0, name="Car", mats=None, interior=False):
    """Elevator car: steel cab, crosshead with rope hitch, governor lever and
    yellow safety-gear wedges at both rails. Returns dict of parts parented to root."""
    m = mats or M()
    root = empty(name, (0, 0, z))
    parts = {"root": root}
    cab = box(f"{name}Cab", (CAR_W, CAR_D, CAR_H), (0, 0, CAR_H / 2), m["steel"], 0.02)
    parts["cab"] = cab
    sling = []
    groove = mat("Groove", (0.06, 0.06, 0.065), 0.5, metal=0.8)
    for zz in (0.8, 1.6):                  # horizontal panel grooves on the sides
        for sx in (-1, 1):
            sling.append(box(f"{name}GrooveS{sx}{zz}", (0.006, CAR_D * 0.96, 0.012), (sx * (CAR_W / 2 + 0.002), 0, zz), groove))
        sling.append(box(f"{name}GrooveB{zz}", (CAR_W * 0.96, 0.006, 0.012), (0, CAR_D / 2 + 0.002, zz), groove))
    sling.append(box(f"{name}DoorSeamOut", (0.01, 0.006, 2.1), (0, -CAR_D / 2 - 0.003, 1.05), groove))
    sling.append(box(f"{name}DoorFrame", (1.0, 0.012, 0.04), (0, -CAR_D / 2 - 0.005, 2.12), groove))
    sling.append(box(f"{name}ToeGuard", (1.1, 0.012, 0.3), (0, -CAR_D / 2 - 0.006, -0.15), mat("ToeGuard", (0.3, 0.3, 0.3), 0.4, metal=1.0)))
    for sx in (-1, 1):   # side stiles of the sling frame
        sling.append(box(f"{name}Stile{sx}", (0.08, 0.12, CAR_H + 0.5), (sx * (RAIL_X - 0.13), 0, CAR_H / 2 + 0.05),
                         m["dark_steel"], 0.01))
    sling.append(box(f"{name}Crosshead", (RAIL_X * 2 - 0.2, 0.16, 0.14), (0, 0, CAR_H + 0.25), m["dark_steel"], 0.01))
    sling.append(box(f"{name}Plank", (RAIL_X * 2 - 0.2, 0.16, 0.14), (0, 0, -0.12), m["dark_steel"], 0.01))
    hitch = box(f"{name}Hitch", (0.62, 0.2, 0.1), (0, 0, CAR_H + 0.37), m["steel"], 0.01)
    sling.append(hitch)
    parts["sling"] = sling
    wedges = []
    for sx in (-1, 1):
        housing = box(f"{name}GearHouse{sx}", (0.16, 0.26, 0.28), (sx * (RAIL_X - 0.06), 0, -0.05), m["grey_machine"], 0.01)
        w = box(f"{name}Wedge{sx}", (0.05, 0.1, 0.16), (sx * (RAIL_X - 0.035), 0.0, -0.13), m["yellow"], 0.005)
        wedges.append(w)
        sling.append(housing)
    parts["wedges"] = wedges
    # governor lever on the -x stile, connected to the yellow rope
    lever = box(f"{name}Lever", (0.05, 0.38, 0.05), (GOV_POS.x - 0.02, GOV_POS.y + 0.19, CAR_H * 0.55), m["yellow"], 0.005)
    lever_piv = empty(f"{name}LeverPivot", (GOV_POS.x - 0.02, GOV_POS.y + 0.38, CAR_H * 0.55))
    lever_piv.parent = root
    lever.parent = lever_piv
    lever.location = (0, -0.19, 0)
    parts["lever"], parts["lever_pivot"] = lever, lever_piv
    top_light = box(f"{name}TopLamp", (0.12, 0.12, 0.05), (0.5, 0.45, CAR_H + 0.03), emission("WorkLamp", (1, 0.85, 0.6), 4))
    sling.append(top_light)
    for o in [cab, hitch, top_light] + sling + wedges:
        if o.parent is None:
            o.parent = root
    if interior:
        parts["interior"] = car_interior(root, m)
    return parts


def car_interior(root, m):
    """Inside surfaces of the cab for POV shots (faces point inward)."""
    inner = {}
    w, d, h = CAR_W - 0.06, CAR_D - 0.06, CAR_H - 0.06
    mt = mat("CabInterior", (0.42, 0.41, 0.39), 0.35, metal=0.9, bump=(300, 0.02))
    fl = mat("CabFloor", (0.10, 0.10, 0.10), 0.7, bump=(60, 0.2))
    inner["walls"] = [box("InWallB", (w, 0.01, h), (0, d / 2, h / 2 + 0.03), mt),
                      box("InWallL", (0.01, d, h), (-w / 2, 0, h / 2 + 0.03), mt),
                      box("InWallR", (0.01, d, h), (w / 2, 0, h / 2 + 0.03), mt),
                      box("InFront", (w, 0.01, h), (0, -d / 2, h / 2 + 0.03), mt)]
    inner["floor"] = box("InFloor", (w, d, 0.01), (0, 0, 0.04), fl)
    inner["ceiling"] = box("InCeil", (w, d, 0.01), (0, 0, h + 0.02), mat("CabCeil", (0.3, 0.3, 0.3), 0.6))
    lamp_m = bpy.data.materials.new("CeilLamp")
    lamp_m.use_nodes = True
    n = lamp_m.node_tree.nodes
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)
    b.inputs["Emission Color"].default_value = (1, 0.92, 0.82, 1)
    b.inputs["Emission Strength"].default_value = 2.5
    inner["lamp"] = box("InLamp", (w * 0.7, d * 0.6, 0.01), (0, 0, h + 0.005), lamp_m)
    inner["lamp_mat"] = lamp_m
    inner["light"] = point("CabLight", (0, 0, h - 0.15), 60, (1, 0.92, 0.82), 0.4)
    # door seam + display panel on the front wall
    inner["seam"] = box("DoorSeam", (0.008, 0.02, 2.0), (0, -d / 2 + 0.01, 1.05), m["dark_steel"])
    rail_m = mat("Handrail", (0.6, 0.6, 0.6), 0.2, metal=1.0)
    for sx in (-1, 1):
        hr = cyl(f"Handrail{sx}", 0.018, d * 0.8, (sx * (w / 2 - 0.06), 0, 0.95), rail_m, 16, rot=(math.radians(90), 0, 0))
        hr.parent = root
    inner["panel"] = box("Display", (0.42, 0.02, 0.2), (0, -d / 2 + 0.012, 2.2), mat("DisplayGlass", (0.01, 0.01, 0.01), 0.1))
    for o in inner["walls"] + [inner["floor"], inner["ceiling"], inner["lamp"], inner["seam"], inner["panel"], inner["light"]]:
        o.parent = root
    return inner


def display_numbers(root, values, frame_ranges, depth):
    """Floor display digits: one text per value, visible only in its frame range."""
    em = emission("DisplayDigits", (1.0, 0.95, 0.88), 6)
    objs = []
    for v, (f0, f1) in zip(values, frame_ranges):
        t = text(f"Disp{v}", str(v), (0, -depth / 2 + 0.03, 2.2), 0.14, em,
                 rot=(math.radians(90), 0, math.radians(180)))   # readable from inside
        t.parent = root
        for f, vis in ((f0 - 1, False), (f0, True), (f1, True), (f1 + 1, False)):
            if f < 1:
                continue
            t.hide_render = not vis
            t.keyframe_insert("hide_render", frame=f)
        objs.append(t)
    return objs


def ropes(car_top, top_z, n=ROPE_N, spread=0.25, mats=None, pieces=1, name="Rope"):
    """Hoist ropes from the car hitch up to top_z. pieces>1 splits each rope in
    equal segments (for snapping). Returns list of lists of segments."""
    m = mats or M()
    out = []
    for i in range(n):
        x = -spread + 2 * spread * i / max(n - 1, 1)
        segs = []
        for p in range(pieces):
            a = car_top + (top_z - car_top) * p / pieces
            b = car_top + (top_z - car_top) * (p + 1) / pieces
            segs.append(segment(f"{name}{i}_{p}", (x, 0, a), (x, 0, b), ROPE_R, m["rope"], 10))
        out.append(segs)
    return out


def governor_rope(z_lo, z_hi, mats=None, markers=False):
    m = mats or M()
    r = segment("GovRope", (GOV_POS.x, GOV_POS.y, z_lo), (GOV_POS.x, GOV_POS.y, z_hi), 0.0065, m["yellow"], 10)
    marks = []
    if markers:   # dark bands so rope motion is visible
        mk = mat("RopeMark", (0.05, 0.04, 0.02), 0.5)
        z = z_lo
        while z < z_hi:
            marks.append(cyl(f"Mark{len(marks)}", 0.0075, 0.03, (GOV_POS.x, GOV_POS.y, z), mk, 10))
            z += 0.35
    return r, marks


def governor(center, mats=None, radius=0.32):
    """Overspeed governor: yellow sheave with spokes and two flyweights on
    pivots, a latch (pawl) and a base. Wheel axis along Y. Returns parts."""
    m = mats or M()
    c = Vector(center)
    root = empty("Governor", c)
    wheel = empty("GovWheel", (0, 0, 0))
    wheel.parent = root
    rim = None
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.035, location=(0, 0, 0),
                                     rotation=(math.radians(90), 0, 0), major_segments=48, minor_segments=12)
    rim = bpy.context.active_object
    rim.name = "GovRim"
    bpy.ops.object.shade_smooth()
    rim.data.materials.append(m["yellow"])
    rim.parent = wheel
    hub = cyl("GovHub", 0.06, 0.12, (0, 0, 0), m["yellow"], rot=(math.radians(90), 0, 0))
    hub.parent = wheel
    for k in range(6):
        a = k * math.pi / 3
        sp = segment(f"GovSpoke{k}", (0, 0, 0), (math.cos(a) * radius, 0, math.sin(a) * radius), 0.015, m["yellow"], 8)
        sp.parent = wheel
    weights = []
    for k, a in enumerate((0.0, math.pi)):
        piv = empty(f"FlyPivot{k}", (math.cos(a) * radius * 0.35, -0.07, math.sin(a) * radius * 0.35))
        piv.parent = wheel
        fw = box(f"Flyweight{k}", (0.17, 0.04, 0.06), (0, 0, 0), m["dark_steel"], 0.01)
        fw.parent = piv
        fw.location = (math.cos(a + math.pi / 2) * 0.09, 0, math.sin(a + math.pi / 2) * 0.09)
        fw.rotation_euler = (0, -(a + math.pi / 2), 0)
        weights.append(piv)
    base = box("GovBase", (0.5, 0.3, 0.12), (0, 0, -radius - 0.25), m["grey_machine"], 0.01)
    base.parent = root
    for sx in (-1, 1):
        post = box(f"GovPost{sx}", (0.06, 0.06, radius + 0.25), (0, sx * 0.1, -(radius + 0.25) / 2), m["grey_machine"])
        post.parent = root
    latch_piv = empty("LatchPivot", (radius + 0.12, -0.07, radius * 0.6))
    latch_piv.parent = root
    latch = box("Latch", (0.05, 0.04, 0.2), (0, 0, -0.08), m["dark_steel"], 0.01)
    latch.parent = latch_piv
    return dict(root=root, wheel=wheel, weights=weights, latch=latch_piv, rim=rim)


def spin(obj, f0, f1, rev_per_s0, rev_per_s1, axis=1):
    """Rotate obj around its local axis with speed ramping linearly (per-frame keys)."""
    ang = 0.0
    for f in range(f0, f1 + 1):
        t = (f - f0) / max(f1 - f0, 1)
        w = rev_per_s0 + (rev_per_s1 - rev_per_s0) * t
        ang += w * 2 * math.pi / FPS
        r = list(obj.rotation_euler)
        r[axis] = ang
        obj.rotation_euler = r
        obj.keyframe_insert("rotation_euler", frame=f)


# ------------------------------------------------------------------ physics helpers
def bake_rigid(frames):
    """Simulate rigid bodies frame by frame, store as keyframes, disable world.
    (Order-independent playback; see CLAUDE.md technical notes.)"""
    sc = bpy.context.scene
    if not sc.rigidbody_world:
        return {}
    movers = [o for o in sc.objects if o.rigid_body and o.rigid_body.type == "ACTIVE"]
    track = {}
    for f in range(1, frames + 1):
        sc.frame_set(f)
        for o in movers:
            track.setdefault(o.name, []).append(o.matrix_world.copy())
    sc.rigidbody_world.enabled = False
    for o in movers:
        par = o.parent
        o.animation_data_clear()
        o.parent = None
        o.rotation_mode = "QUATERNION"
        for f, mw in enumerate(track[o.name], start=1):
            loc, rot, _ = mw.decompose()
            o.location, o.rotation_quaternion = loc, rot
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_set(1)
    return track


def rigid_world(frames, slowmo=None):
    sc = bpy.context.scene
    if not sc.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world
    w.substeps_per_frame = 15
    w.solver_iterations = 15
    w.point_cache.frame_start, w.point_cache.frame_end = 1, frames
    for f, v in (slowmo or []):
        w.time_scale = v
        w.keyframe_insert("time_scale", frame=f)
    return w


def make_rigid(o, kind="ACTIVE", mass=1.0, shape="BOX", friction=0.5, bounce=0.2, release=None):
    """release=frame: object is held (kinematic, follows its animation) until then."""
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.rigidbody.object_add(type=kind)
    o.select_set(False)
    rb = o.rigid_body
    rb.mass, rb.collision_shape, rb.friction, rb.restitution = mass, shape, friction, bounce
    rb.collision_margin = 0.001
    if release:
        rb.kinematic = True
        rb.keyframe_insert("kinematic", frame=1)
        rb.keyframe_insert("kinematic", frame=release - 1)
        rb.kinematic = False
        rb.keyframe_insert("kinematic", frame=release)
    return rb


def sparks(origin, f0, count=40, speed=4.0, spread=1.0, direction=(0, 0, 0), life=18, seed=1,
           gravity=9.81, time_scale=1.0, size=0.012, frames=None):
    """Ballistic spark streaks (python physics, keyframed: order-independent).
    time_scale<1 = slow motion."""
    rnd = random.Random(seed)
    em = emission("Spark", (1.0, 0.62, 0.18), 40)
    out = []
    dt = time_scale / FPS
    for i in range(count):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * speed * rnd.uniform(0.4, 1.0) * spread
        v += Vector(direction)
        p = Vector(origin)
        start = f0 + rnd.randint(0, 3)
        lf = int(life * rnd.uniform(0.6, 1.2) / max(time_scale, 0.25))
        s = segment(f"Spark{seed}_{i}", (0, 0, -0.5), (0, 0, 0.5), size, em, 6)
        s.rotation_mode = "QUATERNION"
        s.scale = (0.001, 0.001, 0.001)        # invisible until it is emitted
        s.location = p
        s.keyframe_insert("scale", frame=max(start - 1, 1))
        for f in range(start, start + lf + 1):
            if frames and f > frames:
                break
            s.location = p
            s.rotation_quaternion = (v.normalized() if v.length else Vector((0, 0, 1))).to_track_quat("Z", "Y")
            s.scale = (1, 1, max(size * 3, min(size * 12, v.length * dt * 1.5)))
            fade = 1 - (f - start) / lf
            s.scale = (fade, fade, s.scale[2])
            s.keyframe_insert("location", frame=f)
            s.keyframe_insert("rotation_quaternion", frame=f)
            s.keyframe_insert("scale", frame=f)
            p = p + v * dt
            v.z -= gravity * dt
        s.scale = (0.001, 0.001, 0.001)
        s.keyframe_insert("scale", frame=min(start + lf + 1, frames or 10 ** 6))
        out.append(s)
    return out


def dust(center, size, count=60, f_range=(1, 90), drift=(0, 0, 0.05), seed=3, radius=0.006):
    """Floating dust motes drifting slowly (keyframed)."""
    rnd = random.Random(seed)
    m = mat("Dust", (0.8, 0.75, 0.65), 0.9, emit=(1, 0.9, 0.75), emit_strength=0.6)
    out = []
    for i in range(count):
        p = Vector(center) + Vector([rnd.uniform(-s / 2, s / 2) for s in size])
        bpy.ops.mesh.primitive_ico_sphere_add(radius=radius * rnd.uniform(0.5, 1.5), subdivisions=1, location=p)
        o = bpy.context.active_object
        o.name = f"Dust{i}"
        o.data.materials.append(m)
        v = Vector(drift) + Vector([rnd.gauss(0, 0.02) for _ in range(3)])
        f0, f1 = f_range
        o.keyframe_insert("location", frame=f0)
        o.location = p + v * (f1 - f0) / FPS
        o.keyframe_insert("location", frame=f1)
        out.append(o)
    return out


# ------------------------------------------------------------------ cameras
def camera(name="Cam", lens=35, fstop=None, focus=None, sensor=36):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = lens, sensor
    cd.clip_start, cd.clip_end = 0.02, 2000
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        if isinstance(focus, bpy.types.Object):
            cd.dof.focus_object = focus
        elif focus is not None:
            cd.dof.focus_distance = focus
    cam = link(bpy.data.objects.new(name, cd))
    bpy.context.scene.camera = cam
    return cam


def aim(cam, target_obj):
    c = cam.constraints.new("TRACK_TO")
    c.target = target_obj
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    return c


def path(obj, keys, interp="BEZIER"):
    """keys: list of (frame, (x,y,z)). Smooth ease by default."""
    for f, loc in keys:
        obj.location = loc
        obj.keyframe_insert("location", frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def _fcurves(action):
    try:
        return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out += list(bag.fcurves)
        return out


def shake(cam, f0, f1, amp=0.03, seed=5, rot_amp=0.0):
    """Decaying camera shake added as a child offset (keeps the camera's own path)."""
    rnd = random.Random(seed)
    holder = empty(f"{cam.name}Shake")
    # insert holder between camera and world: camera follows holder offset via parent
    holder.location = (0, 0, 0)
    cam_parent = cam.parent
    holder.parent = cam_parent
    cam.parent = holder
    holder.keyframe_insert("location", frame=max(f0 - 1, 1))
    for f in range(f0, f1 + 1):
        a = amp * (1 - (f - f0) / max(f1 - f0, 1))
        holder.location = (rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(-a, a))
        holder.keyframe_insert("location", frame=f)
    holder.location = (0, 0, 0)
    holder.keyframe_insert("location", frame=f1 + 1)
    return holder


def free_fall_keys(obj, f0, f1, z0, v0=0.0, g=9.81, time_scale=1.0, xy=None):
    """Keyframe z(t) = z0 - v0 t - g t^2/2 for every frame (time_scale<1 = slow-mo)."""
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS * time_scale
        loc = list(obj.location) if xy is None else [xy[0], xy[1], 0]
        loc[2] = z0 - v0 * t - 0.5 * g * t * t
        obj.location = loc
        obj.keyframe_insert("location", frame=f)


# ------------------------------------------------------------------ render
def render_setup(shot, frames, samples=16, motion_blur=False, percent=50):
    sc = bpy.context.scene
    r = sc.render
    r.engine = "BLENDER_EEVEE_NEXT"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, percent
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    r.use_motion_blur = motion_blur
    if motion_blur:
        r.motion_blur_shutter = 0.5
    r.use_overwrite = False          # resumable (CLAUDE.md)
    r.use_placeholder = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    out = os.path.join(PROJECT, "renders", "previews", "elevator", f"shot_{shot:02d}")
    os.makedirs(out, exist_ok=True)
    r.filepath = os.path.join(out, "")
    sc.frame_start, sc.frame_end = 1, frames
    return out
