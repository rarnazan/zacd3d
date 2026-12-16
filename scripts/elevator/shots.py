"""
The 24 shots of the elevator film. Each function builds one shot's scene
(geometry, animation, physics, camera, lights, grade) and returns options
for the renderer. Shot numbers match scripts/elevator/plan.md.
"""
import math
import random

import bpy
from mathutils import Vector

import lib as L
from shotlist import frames

Z50 = L.floor_z(50)                    # car floor at floor 50
HITCH = L.CAR_H + 0.42                 # hitch height above the car floor
SHEAVE_Z = L.TOP_Z + 4.5               # traction sheave in the machine room


def base(n, world=True):
    L._MATS.clear()
    L.reset(frames(n))
    if world:
        L.world()
    return L.M()


def hide_render(objs):
    for o in objs:
        o.hide_render = True


def sheave(z, m):
    s = L.cyl("Sheave", 0.4, 0.5, (0, 0, z), m["grey_machine"], 48, rot=(0, math.radians(90), 0))
    return s


def machine_floor(z, m):
    """Machine-room slab with an opening over the shaft, plus a ceiling."""
    t = 0.3
    L.box("MRCeiling", (8, 8, t), (0, 0, z + 4.5), m["concrete"])
    L.box("SlabN", (8, 3, t), (0, L.SHAFT_Y + 1.5, z), m["concrete"])
    L.box("SlabS", (8, 3, t), (0, -L.SHAFT_Y - 1.5, z), m["concrete"])
    L.box("SlabE", (3, L.SHAFT_Y * 2, t), (L.SHAFT_X + 1.5, 0, z), m["concrete"])
    L.box("SlabW", (3, L.SHAFT_Y * 2, t), (-L.SHAFT_X - 1.5, 0, z), m["concrete"])


def snap_ropes(car_top, snap_z, top_z, release, m, n_pieces=4, gap=0.004, recoil=0.35, slow=0.3):
    """Hoist ropes that snap at snap_z on frame `release`: the lower parts become
    rigid bodies (falling/slack), the upper stubs recoil upward."""
    lower, upper = [], []
    for i in range(L.ROPE_N):
        x = -0.25 + 0.5 * i / (L.ROPE_N - 1)
        seg_len = (snap_z - car_top) / n_pieces
        for p in range(n_pieces):
            a = car_top + p * seg_len + gap
            b = car_top + (p + 1) * seg_len - gap
            s = L.segment(f"RopeLo{i}_{p}", (x, 0, a), (x, 0, b), L.ROPE_R, m["rope"], 10)
            lower.append(s)
        u = L.segment(f"RopeUp{i}", (x, 0, snap_z + gap), (x, 0, top_z), L.ROPE_R, m["rope"], 10)
        u.keyframe_insert("location", frame=release)
        u.location.z += recoil
        u.location.x += random.Random(i).uniform(-0.06, 0.06)
        u.keyframe_insert("location", frame=release + int(6 / slow))
        upper.append(u)
    return lower, upper


# ======================================================================= 1
def shot01():
    """Hook: low angle up the dark shaft, push-in; ropes snap in slow motion,
    only the thin yellow governor rope stays."""
    m = base(1)
    F = frames(1)
    zc = Z50
    L.shaft(zc - 20, SHEAVE_Z + 1, numbers=[49, 50], doors=[49, 50])
    parts = L.car(zc)
    sheave(SHEAVE_Z, m)
    machine_floor(L.TOP_Z + 2.4, m)
    L.governor_rope(zc - 20, SHEAVE_Z + 0.5)
    snap = 50
    L.rigid_world(F, slowmo=[(snap - 2, 1.0), (snap, 0.3)])
    lower, upper = snap_ropes(zc + HITCH, L.TOP_Z + 1.6, SHEAVE_Z, snap, m)
    roof = L.box("RoofCollider", (L.CAR_W, L.CAR_D, 0.1), (0, 0, zc + L.CAR_H + 0.3))
    roof.hide_render = True
    L.make_rigid(roof, "PASSIVE")
    for s in lower:
        L.make_rigid(s, mass=0.6, shape="CYLINDER", release=snap, bounce=0.1)
    L.bake_rigid(F)
    for i in range(L.ROPE_N):
        x = -0.25 + 0.5 * i / (L.ROPE_N - 1)
        L.sparks((x, 0, L.TOP_Z + 1.6), snap, count=10, speed=3, time_scale=0.3, seed=10 + i, frames=F)
    cam = L.camera("Cam", 22, fstop=2.8, focus=3.5)
    tgt = L.empty("Target")
    L.path(cam, [(1, (-1.05, -1.22, zc + 2.7)), (F, (-0.95, -1.1, zc + 3.9))])
    L.path(tgt, [(1, (0, 0, L.TOP_Z + 0.5)), (F, (0, 0, L.TOP_Z + 1.6))])
    L.aim(cam, tgt)
    L.shake(cam, snap, snap + 20, amp=0.025)
    L.key_rim((0, 0, L.TOP_Z + 1.2), key_dir=(-0.6, -1.0, -0.8), dist=3)
    L.point("TopLamp", (0.9, 1.0, L.TOP_Z + 2.0), 40, (1, 0.85, 0.6))
    L.channel_grade()


# ======================================================================= 2
def tower_material(lit=True, stone=False):
    mname = "Facade1945" if stone else "Curtain"
    if mname in L._MATS:
        return L._MATS[mname]
    m = bpy.data.materials.new(mname)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs[0])
    add = n.new("ShaderNodeMath")
    add.operation = "ADD"
    l.new(sep.outputs[0], add.inputs[0])
    l.new(sep.outputs[1], add.inputs[1])
    comb = n.new("ShaderNodeCombineXYZ")
    du = n.new("ShaderNodeMath")
    du.operation = "DIVIDE"
    du.inputs[1].default_value = 1.6
    l.new(add.outputs[0], du.inputs[0])
    dv = n.new("ShaderNodeMath")
    dv.operation = "DIVIDE"
    dv.inputs[1].default_value = L.FLOOR_H
    l.new(sep.outputs[2], dv.inputs[0])
    l.new(du.outputs[0], comb.inputs[0])
    l.new(dv.outputs[0], comb.inputs[1])
    br = n.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.09 if not stone else 0.3
    br.inputs["Color1"].default_value = (1, 1, 1, 1)
    br.inputs["Color2"].default_value = (0, 0, 0, 1)
    br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    l.new(comb.outputs[0], br.inputs["Vector"])
    if stone:
        mix = n.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (0.5, 0.47, 0.42, 1)     # stone
        mix.inputs[7].default_value = (0.08, 0.08, 0.09, 1)    # dark window
        win = n.new("ShaderNodeMath")
        win.operation = "SUBTRACT"
        win.inputs[0].default_value = 1.0
        l.new(br.outputs["Fac"], win.inputs[1])
        l.new(win.outputs[0], mix.inputs["Factor"])
        l.new(mix.outputs[2], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.85
    else:
        b.inputs["Base Color"].default_value = (0.05, 0.07, 0.09, 1)
        b.inputs["Metallic"].default_value = 0.85
        b.inputs["Roughness"].default_value = 0.12
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[1].position = 0.62 if lit else 1.0
        l.new(br.outputs["Color"], ramp.inputs["Fac"])
        mm = n.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        mm.inputs[1].default_value = 3.0
        l.new(ramp.outputs["Color"], mm.inputs[0])
        b.inputs["Emission Color"].default_value = (1.0, 0.78, 0.5, 1)
        l.new(mm.outputs[0], b.inputs["Emission Strength"])
    L._MATS[mname] = m
    return m


def dusk_world():
    w = bpy.data.worlds.new("Dusk")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.85, 0.45, 0.22, 1)
    e[1].position, e[1].color = 0.4, (0.06, 0.09, 0.22, 1)
    l.new(sep.outputs[2], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], n["Background"].inputs["Color"])
    n["Background"].inputs["Strength"].default_value = 0.9
    return w


def shot02():
    """Exterior: slow descending drone shot down the glass tower at dusk."""
    base(2, world=False)
    F = frames(2)
    dusk_world()
    tm = tower_material()
    tower = L.box("Tower", (32, 32, L.TOP_Z), (0, 0, L.TOP_Z / 2), tm)
    L.box("Crown", (28, 28, 4), (0, 0, L.TOP_Z + 2), L.mat("CrownDark", (0.06, 0.06, 0.07), 0.5, metal=0.5))
    rnd = random.Random(4)
    for i in range(9):
        h = rnd.uniform(30, 110)
        x, y = rnd.choice([-1, 1]) * rnd.uniform(40, 120), rnd.uniform(-20, 160)
        L.box(f"Nb{i}", (rnd.uniform(18, 30), rnd.uniform(18, 30), h), (x, y, h / 2), tm)
    L.box("Ground", (2000, 2000, 1), (0, 0, -0.5), L.mat("Ground", (0.05, 0.05, 0.05), 0.9))
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.5, (1.0, 0.68, 0.42), math.radians(3)
    so = L.link(bpy.data.objects.new("Sun", sun))
    so.rotation_euler = (math.radians(82), 0, math.radians(-60))
    L.area("Rim", (-120, 160, 150), (0, 0, 150), 400000, 60, (0.8, 0.9, 1.0))
    cam = L.camera("Cam", 30)
    tgt = L.empty("Target")
    L.path(cam, [(1, (55, -95, 200)), (F, (48, -85, 158))])
    L.path(tgt, [(1, (0, 0, 168)), (F, (0, 0, 150))])
    L.aim(cam, tgt)
    L.channel_grade()


# ======================================================================= 3
def xray_world():
    L.world((0.004, 0.008, 0.02), 1.0)


def shot03():
    """X-ray: the tower turns to glass, the shaft glows, a tiny car at the top."""
    base(3, world=False)
    F = frames(3)
    xray_world()
    L.box("TowerX", (32, 32, L.TOP_Z), (0, 0, L.TOP_Z / 2), L.xray("XTower", outline=2.5))
    for k in range(0, 51, 5):
        L.box(f"Slab{k}", (32, 32, 0.25), (0, 0, L.floor_z(k + 1)), L.xray("XSlab", outline=1.2))
    L.box("ShaftX", (2.6, 2.8, L.TOP_Z + 4), (0, 0, L.TOP_Z / 2 + 2), L.xray("XShaft", outline=6))
    L.box("CarX", (1.8, 1.7, 2.6), (0, 0, Z50 + 1.3), L.xray("XCarCore", (1, 0.97, 0.9), core=8))
    halo = L.point("CarHalo", (0, -3, Z50 + 1.3), 2000, (1, 0.95, 0.85), 1)
    L.segment("RopesX", (0, 0, Z50 + 2.6), (0, 0, SHEAVE_Z), 0.15, L.xray("XRope", (1, 0.97, 0.9), core=3))
    cam = L.camera("Cam", 35)
    tgt = L.empty("Target")
    pts = []
    for f in range(1, F + 1, 3):
        t = (f - 1) / (F - 1)
        a = math.radians(-105 + 45 * t)
        r = 230 - 90 * t
        pts.append((f, (math.cos(a) * r, math.sin(a) * r, 105 + 40 * t)))
    L.path(cam, pts, "LINEAR")
    L.path(tgt, [(1, (0, 0, 92)), (F, (0, 0, 140))])
    L.aim(cam, tgt)
    L.channel_grade(glow=True)


# ======================================================================= 4
def shot04():
    """Dolly-in to the car roof: the steel ropes fixed to the hitch."""
    m = base(4)
    F = frames(4)
    zc = Z50
    L.shaft(zc - 15, SHEAVE_Z + 1, numbers=[49, 50, 51], doors=[49, 50])
    parts = L.car(zc)
    L.ropes(zc + HITCH, SHEAVE_Z)
    sheave(SHEAVE_Z, m)
    L.governor_rope(zc - 15, SHEAVE_Z)
    hitch = parts["sling"][-3] if False else bpy.data.objects["CarHitch"]
    cam = L.camera("Cam", 24, fstop=2.8, focus=hitch)
    tgt = L.empty("Target")
    L.path(cam, [(1, (-0.95, -1.15, zc + 4.8)), (F, (-0.8, -0.95, zc + 3.55))])
    L.path(tgt, [(1, (0, 0, zc + HITCH + 0.6)), (F, (0, 0, zc + HITCH + 0.1))])
    L.aim(cam, tgt)
    L.key_rim((0, 0, zc + HITCH), key_dir=(-0.8, -1.0, 0.9), dist=2.2)
    L.channel_grade()


# ======================================================================= 5
def helix_strand(name, r_helix, r_wire, z0, z1, phase, pitch, m):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r_wire
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    steps = max(4, int((z1 - z0) / pitch * 24))
    sp.points.add(steps)
    for i in range(steps + 1):
        z = z0 + (z1 - z0) * i / steps
        a = phase + 2 * math.pi * z / pitch
        sp.points[i].co = (math.cos(a) * r_helix, math.sin(a) * r_helix, z, 1)
    o = L.link(bpy.data.objects.new(name, cu))
    o.data.materials.append(m)
    return o


def shot05():
    """Macro: one rope frays strand by strand and snaps (slow motion)."""
    m = base(5)
    F = frames(5)
    rope = L.mat("RopeMacro", (0.3, 0.3, 0.31), 0.3, metal=1.0, bump=(900, 0.25))
    pieces = []
    for k in range(6):
        ph = k * math.pi / 3
        lo = helix_strand(f"StrandLo{k}", 0.011, 0.0052, -0.2, -0.0015 - 0.001 * k, ph, 0.1, rope)
        up = helix_strand(f"StrandUp{k}", 0.011, 0.0052, 0.0015 + 0.001 * k, 0.2, ph, 0.1, rope)
        pieces.append((k, ph, lo, up))
    core_lo = helix_strand("CoreLo", 0.0, 0.005, -0.2, -0.002, 0, 0.1, rope)
    core_up = helix_strand("CoreUp", 0.0, 0.005, 0.002, 0.2, 0, 0.1, rope)
    for k, ph, lo, up in pieces:      # strands break one after another
        f = 6 + 7 * k
        out = Vector((math.cos(ph + 0.3), math.sin(ph + 0.3), 0))
        for o, sgn in ((lo, -1), (up, 1)):
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
            o.location = out * 0.004 + Vector((0, 0, sgn * 0.004))
            o.rotation_euler = (sgn * 0.08 * out.y, -sgn * 0.08 * out.x, 0)
            o.keyframe_insert("location", frame=f + 8)
            o.keyframe_insert("rotation_euler", frame=f + 8)
        L.sparks((math.cos(ph) * 0.012, math.sin(ph) * 0.012, 0), f, count=5, speed=0.25, size=0.0007,
                 gravity=1.0, time_scale=0.3, seed=50 + k, frames=F)
    snap = 50
    for o, sgn in [(p[2], -1) for p in pieces] + [(p[3], 1) for p in pieces] + [(core_lo, -1), (core_up, 1)]:
        o.keyframe_insert("location", frame=snap)
        loc = o.location.copy()
        o.location = loc + Vector((0, 0, sgn * 0.12))
        o.keyframe_insert("location", frame=F)
    L.sparks((0, 0, 0), snap, count=25, speed=0.5, size=0.0008, gravity=1.0, time_scale=0.3, seed=99, frames=F)
    for i, x in enumerate((-0.08, 0.06, 0.12)):    # other ropes, out of focus
        L.segment(f"BgRope{i}", (x, 0.12 + 0.05 * i, -0.4), (x, 0.12 + 0.05 * i, 0.4), L.ROPE_R, m["rope"], 16)
    L.box("BgWall", (2, 0.05, 2), (0, 0.9, 0), m["concrete"])
    cam = L.camera("Cam", 85, fstop=2.8, focus=0.15)
    tgt = L.empty("Target", (0, 0, 0))
    L.path(cam, [(1, (0.02, -0.17, 0.01)), (F, (0.0, -0.135, 0.0))])
    L.aim(cam, tgt)
    L.shake(cam, snap, F, amp=0.002)
    L.key_rim((0, 0, 0), key_dir=(-1, -1.2, 0.8), dist=0.8)
    L.channel_grade()


# ======================================================================= 6
def shot06():
    """Orbit: one rope is broken, the others hold; the car barely sways."""
    m = base(6)
    F = frames(6)
    zc = Z50
    L.shaft(zc - 12, SHEAVE_Z + 1, numbers=[49, 50, 51], doors=[], hide=("-y", "-x"))
    parts = L.car(zc)
    rp = L.ropes(zc + HITCH, SHEAVE_Z)
    broken = rp[2][0]
    broken.hide_render = True
    stub = L.segment("BrokenStub", (0, 0, 0), (0, 0, 0.9), L.ROPE_R, m["rope"], 10)
    piv = L.empty("StubPivot", (-0.05, 0, zc + HITCH))
    stub.parent = piv
    piv.parent = parts["root"]
    piv.location = (-0.05, 0, HITCH)
    for f in range(1, F + 1):       # damped sway of the car and the slack stub
        t = (f - 1) / L.FPS
        a = math.radians(0.8) * math.exp(-0.8 * t) * math.sin(2 * math.pi * 0.9 * t)
        parts["root"].rotation_euler = (a * 0.5, a, 0)
        parts["root"].keyframe_insert("rotation_euler", frame=f)
        piv.rotation_euler = (0, math.radians(160) + 0.4 * math.exp(-0.6 * t) * math.sin(2 * math.pi * 0.7 * t), 0)
        piv.keyframe_insert("rotation_euler", frame=f)
    L.governor_rope(zc - 12, SHEAVE_Z)
    cam = L.camera("Cam", 35)
    tgt = L.empty("Target", (0, 0, zc + 2.2))
    pts = []
    for f in range(1, F + 1, 3):
        a = math.radians(-140 + 50 * (f - 1) / (F - 1))
        pts.append((f, (math.cos(a) * 5.2, math.sin(a) * 5.2, zc + 3.0)))
    L.path(cam, pts, "LINEAR")
    L.aim(cam, tgt)
    L.key_rim((0, 0, zc + 2), key_dir=(-1, -1.3, 1), dist=4)
    L.channel_grade()


# ======================================================================= 7
def shot07():
    """X-ray: the ropes light up in the accent colour one by one (1..6)."""
    base(7, world=False)
    F = frames(7)
    xray_world()
    zc = Z50
    cx = L.xray("XCar", outline=6)
    parts = L.car(zc)
    L.set_all_materials([o for o in bpy.context.scene.objects if o.name.startswith("Car")], cx)
    dim = L.xray("XRopeDim", outline=3)
    hot = L.xray("XRopeHot", L.ACCENT, core=4)
    nums = L.emission("Count", L.ACCENT, 6)
    for i in range(L.ROPE_N):
        x = -0.25 + 0.5 * i / (L.ROPE_N - 1)
        L.segment(f"RopeDim{i}", (x, 0, zc + HITCH), (x, 0, zc + HITCH + 6), L.ROPE_R * 1.3, dim, 10)
        h = L.segment(f"RopeHot{i}", (x, 0, zc + HITCH), (x, 0, zc + HITCH + 6), L.ROPE_R * 1.6, hot, 10)
        t = L.text(f"N{i}", str(i + 1), (x, -0.05, zc + HITCH + 0.75 + 0.12 * (i % 2)), 0.09, nums,
                   rot=(math.radians(90), 0, 0))
        f = 10 + 9 * i
        for o in (h, t):
            o.scale = (0.001, 0.001, 0.001) if o is t else (0.001, 0.001, 1)
            o.keyframe_insert("scale", frame=f - 1)
            o.scale = (1, 1, 1)
            o.keyframe_insert("scale", frame=f + 2)
    cam = L.camera("Cam", 35)
    tgt = L.empty("Target", (0, 0, zc + HITCH + 0.6))
    pts = []
    for f in range(1, F + 1, 3):
        a = math.radians(-110 + 30 * (f - 1) / (F - 1))
        pts.append((f, (math.cos(a) * 2.6, math.sin(a) * 2.6, zc + HITCH + 0.2)))
    L.path(cam, pts, "LINEAR")
    L.aim(cam, tgt)
    L.channel_grade(glow=True)


# ======================================================================= 8
def shot08():
    """All ropes fade away except one; the car still hangs. Slow push-in."""
    m = base(8)
    F = frames(8)
    zc = Z50
    L.shaft(zc - 12, SHEAVE_Z + 1, numbers=[49, 50, 51], hide=("-y", "-x"))
    L.car(zc)
    rp = L.ropes(zc + HITCH, SHEAVE_Z)
    keep = 3
    for i, segs in enumerate(rp):
        if i == keep:
            continue
        s = segs[0]
        f = 12 + 5 * (i if i < keep else i - 1)
        s.keyframe_insert("scale", frame=f)
        s.scale = (0.001, 0.001, 1)
        s.keyframe_insert("scale", frame=f + 10)
    L.governor_rope(zc - 12, SHEAVE_Z)
    cam = L.camera("Cam", 35)
    tgt = L.empty("Target")
    L.path(cam, [(1, (-2.6, -4.6, zc + 3.6)), (F, (-1.9, -3.4, zc + 3.3))])
    L.path(tgt, [(1, (0, 0, zc + 2.6)), (F, (0, 0, zc + 2.9))])
    L.aim(cam, tgt)
    L.key_rim((0, 0, zc + 2.5), key_dir=(-1, -1.3, 1), dist=4)
    L.channel_grade()


# ======================================================================= 9
def shot09():
    """From the machine room looking down: all ropes snap at once, the car drops."""
    m = base(9)
    F = frames(9)
    zc = Z50
    L.shaft(zc - 40, L.TOP_Z + 2.2, numbers=list(range(44, 51)), doors=list(range(44, 51)))
    machine_floor(L.TOP_Z + 2.4, m)
    parts = L.car(zc)
    snap = 22
    slow = 0.3
    L.rigid_world(F, slowmo=[(snap - 2, 1.0), (snap, slow)])
    lower, upper = snap_ropes(zc + HITCH, L.TOP_Z + 2.0, SHEAVE_Z, snap, m)
    for s in lower:
        L.make_rigid(s, mass=0.5, shape="CYLINDER", release=snap)
    root = parts["root"]
    root.keyframe_insert("location", frame=1)
    root.keyframe_insert("location", frame=snap)
    L.free_fall_keys(root, snap, F, zc, time_scale=slow)
    L.bake_rigid(F)
    sheave(SHEAVE_Z, m)
    L.governor_rope(zc - 40, SHEAVE_Z)
    for i in range(L.ROPE_N):
        x = -0.25 + 0.5 * i / (L.ROPE_N - 1)
        L.sparks((x, 0, L.TOP_Z + 2.0), snap, count=8, speed=3, time_scale=slow, seed=20 + i, frames=F)
    cam = L.camera("Cam", 22, fstop=4, focus=4.0)
    tgt = L.empty("Target")
    L.path(cam, [(1, (0.55, -0.85, L.TOP_Z + 3.4)), (F, (0.5, -0.8, L.TOP_Z + 3.1))])
    L.path(tgt, [(1, (0, 0, zc + 2.0)), (F, (0, 0, zc - 1.0))])
    L.aim(cam, tgt)
    L.shake(cam, snap, snap + 22, amp=0.03)
    L.key_rim((0, 0, zc + 3), key_dir=(0.6, -1, 1.5), dist=4)
    L.point("RoomLamp", (-1.5, 1.5, L.TOP_Z + 5), 300, (1, 0.85, 0.65), 0.5)
    L.channel_grade()


# ======================================================================= POV helpers
def pov_car(z, n):
    m = L.M()
    parts = L.car(z, interior=True)
    parts["cab"].hide_render = True
    inner = parts["interior"]
    return parts, inner


def flicker(inner, f0, f1, seed=2, base_e=2.5, base_w=60, off_chance=0.3):
    rnd = random.Random(seed)
    lamp = inner["lamp_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    light = inner["light"].data
    for f in range(f0, f1 + 1):
        k = 0.15 if rnd.random() < off_chance else rnd.uniform(0.7, 1.0)
        lamp.default_value = base_e * k
        lamp.keyframe_insert("default_value", frame=f)
        light.energy = base_w * k
        light.keyframe_insert("energy", frame=f)


def pov_camera(root, lens=18, focus=1.2):
    cam = L.camera("Cam", lens, fstop=2.8, focus=focus)
    cam.parent = root
    cam.location = (0.55, 0.62, 1.5)
    tgt = L.empty("Target")
    tgt.parent = root
    tgt.location = (-0.1, -L.CAR_D / 2, 1.55)
    L.aim(cam, tgt)
    return cam, tgt


# ======================================================================= 10
def shot10():
    """POV inside the car: the floor display races 50 -> 47, lights flicker."""
    base(10)
    F = frames(10)
    z0 = Z50 - 0.5
    parts, inner = pov_car(z0, 10)
    root = parts["root"]
    L.free_fall_keys(root, 1, F, z0, v0=1.0)
    L.display_numbers(root, [50, 49, 48, 47], [(1, 18), (19, 38), (39, 56), (57, F)], L.CAR_D - 0.06)
    flicker(inner, 1, F, off_chance=0.25)
    cam, tgt = pov_camera(root)
    cam.keyframe_insert("location", frame=1)
    cam.location.z += 0.08                       # you start to float
    cam.keyframe_insert("location", frame=F)
    L.shake(cam, 1, F, amp=0.012, seed=11)
    L.channel_grade()


# ======================================================================= 11
def wall_lamps(z_lo, z_hi):
    em = L.emission("WallLamp", (1, 0.85, 0.6), 8)
    out = []
    for k in range(1, L.FLOORS + 1):
        z = L.floor_z(k) + 2.6
        if z_lo < z < z_hi:
            out.append(L.box(f"WLamp{k}", (0.05, 0.25, 0.08), (L.SHAFT_X - 0.03, 0.9, z), em))
    return out


def shot11():
    """Tracking beside the falling car (hypothetical: nothing stops it)."""
    m = base(11)
    F = frames(11)
    z0 = L.floor_z(47)
    v0 = 10.0
    zend = z0 - v0 * F / L.FPS - 0.5 * 9.81 * (F / L.FPS) ** 2
    L.shaft(zend - 10, z0 + 12, numbers=range(25, 50), hide=("-y", "-x"))
    wall_lamps(zend - 10, z0 + 12)
    parts = L.car(z0)
    root = parts["root"]
    L.free_fall_keys(root, 1, F, z0, v0=v0)
    rp = L.ropes(z0 + HITCH, z0 + HITCH + 3)        # slack broken rope ends ride along
    for segs in rp:
        for s in segs:
            s.parent = root
            s.location -= Vector((0, 0, z0))
    cam = L.camera("Cam", 32)
    tgt = L.empty("Target")
    tgt.parent = root
    tgt.location = (0, 0, 1.4)
    for f in range(1, F + 1, 2):
        t = (f - 1) / L.FPS
        zc = z0 - v0 * t - 0.5 * 9.81 * t * t
        cam.location = (-2.2 - 0.3 * t, -4.2 + 0.4 * t, zc + 1.3 + 1.2 * t)
        cam.keyframe_insert("location", frame=f)
    L.aim(cam, tgt)
    k, r = L.key_rim((0, 0, z0 + 1.2), key_dir=(-1, -1.3, 0.8), dist=4)
    k.parent = root
    r.parent = root
    k.location -= Vector((0, 0, z0))
    r.location -= Vector((0, 0, z0))
    L.channel_grade()
    return dict(motion_blur=True)


# ======================================================================= 12 / 21
def machine_room(m, warm=1.0):
    L.box("MRFloor", (8, 8, 0.2), (0, 0, -0.1), m["concrete"])
    L.box("MRWallN", (8, 0.2, 4), (0, 3, 2), m["concrete"])
    L.box("MRWallE", (0.2, 8, 4), (3.2, 0, 2), m["concrete"])
    L.box("MRWallW", (0.2, 8, 4), (-3.2, 0, 2), m["concrete"])
    L.box("Hole", (0.5, 0.4, 0.01), (0, -0.05, 0.005), L.mat("Hole", (0.01, 0.01, 0.01), 1.0))
    mach = L.cyl("Machine", 0.5, 0.7, (-1.5, 0.6, 0.75), m["grey_machine"], 48, rot=(0, math.radians(90), 0))
    L.box("Motor", (0.7, 0.8, 0.8), (-2.2, 0.6, 0.6), m["grey_machine"], 0.03)
    L.box("Cabinet", (0.9, 0.4, 1.8), (1.9, 2.6, 0.9), L.mat("Cabinet", (0.35, 0.36, 0.34), 0.5), 0.02)
    g = L.governor((0, 0, 0.75), m)
    r = 0.32
    for sx in (-1, 1):
        L.segment(f"GovRope{sx}", (sx * r, 0, 0.75), (sx * r, 0, -3), 0.0065, m["yellow"], 10)
    L.key_rim((0, 0, 0.75), key_dir=(-0.9, -1.2, 0.9), dist=3, scale=warm)
    return g


def shot12():
    """Machine room: the yellow governor wheel spins faster and faster. Push-in."""
    m = base(12)
    F = frames(12)
    g = machine_room(m)
    L.spin(g["wheel"], 1, F, 0.4, 2.6)
    cam = L.camera("Cam", 40, fstop=2.8, focus=g["rim"])
    tgt = L.empty("Target", (0, 0, 0.75))
    L.path(cam, [(1, (1.5, -2.5, 1.35)), (F, (0.75, -1.35, 1.0))])
    L.aim(cam, tgt)
    L.channel_grade()


def shot21():
    """Calm ending for the explainer: the governor turns slowly in warm light."""
    m = base(21)
    F = frames(21)
    g = machine_room(m, warm=1.4)
    L.spin(g["wheel"], 1, F, 0.25, 0.25)
    cam = L.camera("Cam", 50, fstop=2.0, focus=g["rim"])
    tgt = L.empty("Target", (0, 0, 0.75))
    L.path(cam, [(1, (-1.4, -2.0, 1.2)), (F, (-0.95, -1.4, 1.05))])
    L.aim(cam, tgt)
    L.channel_grade(saturation=0.9)


# ======================================================================= 13
def shot13():
    """X-ray close-up: the flyweights swing out and trip the latch (slow motion)."""
    m = base(13, world=False)
    F = frames(13)
    xray_world()
    g = L.governor((0, 0, 0), m)
    cyan = L.xray("XGov", outline=5)
    hot = L.xray("XHot", L.ACCENT, core=4)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            name = o.name
            o.data.materials.clear()
            o.data.materials.append(hot if name.startswith(("Flyweight", "Latch")) else cyan)
    L.spin(g["wheel"], 1, F, 1.2, 1.2)
    for k, piv in enumerate(g["weights"]):
        piv.keyframe_insert("rotation_euler", frame=12)
        piv.rotation_euler = (0, -math.radians(55), 0)
        piv.keyframe_insert("rotation_euler", frame=34)
    lp = g["latch"]
    lp.keyframe_insert("rotation_euler", frame=36)
    lp.rotation_euler = (0, math.radians(35), 0)
    lp.keyframe_insert("rotation_euler", frame=40)
    cam = L.camera("Cam", 50)
    tgt = L.empty("Target", (0.05, 0, 0.02))
    L.path(cam, [(1, (0.1, -1.25, 0.05)), (F, (0.05, -1.0, 0.02))])
    L.aim(cam, tgt)
    L.channel_grade(glow=True)


# ======================================================================= 14
def shot14():
    """Low angle along the yellow rope: it locks and yanks the lever on the car."""
    m = base(14)
    F = frames(14)
    v = 7.0
    z0 = L.floor_z(49)
    lock = 26
    zend = z0 - v * F / L.FPS
    L.shaft(zend - 6, z0 + 8, doors=range(44, 51))
    parts = L.car(z0)
    root = parts["root"]
    for f in range(1, F + 1):
        root.location.z = z0 - v * (f - 1) / L.FPS
        root.keyframe_insert("location", frame=f)
    rope, marks = L.governor_rope(zend - 6, z0 + 8, markers=True)
    for mk in marks:            # rope moves with the car until the governor locks it
        zm = mk.location.z
        for f in (1, lock):
            mk.location.z = zm - v * (f - 1) / L.FPS
            mk.keyframe_insert("location", frame=f)
        mk.keyframe_insert("location", frame=F)
        for fc in L._fcurves(mk.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    lp = parts["lever_pivot"]
    lp.keyframe_insert("rotation_euler", frame=lock)
    lp.rotation_euler = (math.radians(38), 0, 0)
    lp.keyframe_insert("rotation_euler", frame=lock + 5)
    cam = L.camera("Cam", 24, fstop=2.8, focus=1.0)
    cam.parent = root
    cam.location = (0.35, -1.2, 0.55)
    tgt = L.empty("Target")
    tgt.parent = root
    tgt.location = (L.GOV_POS.x, L.GOV_POS.y + 0.1, 1.9)
    L.aim(cam, tgt)
    L.shake(cam, lock, lock + 12, amp=0.012)
    k, r = L.key_rim((L.GOV_POS.x, L.GOV_POS.y, z0 + 1.4), key_dir=(-1, 0.6, 0.5), dist=1.6)
    for lt in (k, r):
        lt.parent = root
        lt.location -= Vector((0, 0, z0))
    L.channel_grade()


# ======================================================================= 15
def shot15():
    """X-ray under the car: yellow brake wedges bite the rails, sparks (slow-mo)."""
    m = base(15, world=False)
    F = frames(15)
    xray_world()
    z0 = L.floor_z(49)
    bite = 26
    parts = L.car(z0)
    root = parts["root"]
    cyan = L.xray("XCar", outline=5)
    for o in bpy.context.scene.objects:
        if o.name.startswith("Car") and o.type == "MESH" and "Wedge" not in o.name:
            o.data.materials.clear()
            o.data.materials.append(cyan)
    hot = L.xray("XWedge", L.ACCENT, core=5)
    for w in parts["wedges"]:
        w.data.materials.clear()
        w.data.materials.append(hot)
    zpos, v = z0, 2.0                  # slow motion: 2 m/s on screen, decelerating
    for f in range(1, F + 1):
        if f > bite:
            v = max(0.15, v - 0.06)
        zpos -= v / L.FPS
        root.location.z = zpos
        root.keyframe_insert("location", frame=f)
    for w in parts["wedges"]:
        w.keyframe_insert("location", frame=bite - 6)
        sx = 1 if w.location.x > 0 else -1
        w.location.z += 0.07
        w.location.x += sx * 0.012
        w.keyframe_insert("location", frame=bite)
    rx = L.xray("XRail", outline=4)
    for sx in (-1, 1):
        L.box(f"RailX{sx}", (0.03, 0.14, 30), (sx * L.RAIL_X, 0, z0 - 10), rx)
    for k in range(5):
        for sx in (-1, 1):
            L.sparks((sx * (L.RAIL_X - 0.02), 0, 0), bite + k * 10, count=10, speed=1.5, direction=(0, 0, 1.5),
                     time_scale=0.3, seed=200 + k * 2 + (sx > 0), frames=F, size=0.005)
    spk = [o for o in bpy.context.scene.objects if o.name.startswith("Spark")]
    for s in spk:           # sparks travel with the car (origin is car-relative)
        s.parent = root
    cam = L.camera("Cam", 28)
    cam.parent = root
    cam.location = (-0.35, -1.05, -0.55)
    tgt = L.empty("Target")
    tgt.parent = root
    tgt.location = (-L.RAIL_X + 0.05, 0, -0.08)
    L.aim(cam, tgt)
    L.shake(cam, bite, bite + 25, amp=0.01)
    L.channel_grade(glow=True)


# ======================================================================= 16
def shot16():
    """Side tracking: the car brakes, sparks trail along the rails, it stops."""
    m = base(16)
    F = frames(16)
    zs = L.floor_z(48)
    v = 7.0
    f_brake, a = 14, 9.81
    t_stop = v / a
    f_stop = f_brake + int(t_stop * L.FPS)
    z_brake = zs + v * v / (2 * a)
    z_start = z_brake + v * (f_brake - 1) / L.FPS
    L.shaft(zs - 8, z_start + 10, numbers=range(45, 52), hide=("-y", "-x"))
    wall_lamps(zs - 8, z_start + 10)
    parts = L.car(z_start)
    root = parts["root"]
    for f in range(1, F + 1):
        if f <= f_brake:
            z = z_start - v * (f - 1) / L.FPS
        elif f <= f_stop:
            t = (f - f_brake) / L.FPS
            z = z_brake - v * t + 0.5 * a * t * t
        else:
            t = (f - f_stop) / L.FPS
            z = zs + 0.02 * math.exp(-4 * t) * math.sin(2 * math.pi * 3 * t)
        root.location.z = z
        root.keyframe_insert("location", frame=f)
    for k in range(f_brake, f_stop, 2):
        t = (k - f_brake) / L.FPS
        zk = z_brake - v * t + 0.5 * a * t * t
        for sx in (-1, 1):
            L.sparks((sx * (L.RAIL_X - 0.02), 0, zk - 0.1), k, count=6, speed=2.5, direction=(0, 0, 2),
                     seed=300 + k * 2 + (sx > 0), frames=F, size=0.008)
    cam = L.camera("Cam", 32)
    tgt = L.empty("Target")
    for f in range(1, F + 1, 2):
        sc = bpy.context.scene
        sc.frame_set(f)
        zc = root.location.z
        cam.location = (-2.4, -3.8, zc + 1.6 + 0.6 * (1 - min(1, f / f_stop)))
        cam.keyframe_insert("location", frame=f)
        tgt.location = (0, 0, zc + 0.9)
        tgt.keyframe_insert("location", frame=f)
    bpy.context.scene.frame_set(1)
    L.aim(cam, tgt)
    L.shake(cam, f_brake, f_stop + 8, amp=0.03)
    L.governor_rope(zs - 8, z_start + 10)
    L.key_rim((0, 0, zs + 1.2), key_dir=(-1, -1.3, 0.8), dist=4.5)
    L.channel_grade()


# ======================================================================= 17
def shot17():
    """POV: the display freezes at 48, the light steadies, dust drifts."""
    base(17)
    F = frames(17)
    z = L.floor_z(48)
    parts, inner = pov_car(z, 17)
    root = parts["root"]
    L.display_numbers(root, [48], [(1, F)], L.CAR_D - 0.06)
    flicker(inner, 1, 18, off_chance=0.4, seed=7)
    dust_objs = L.dust((0, 0, z + 1.6), (1.2, 1.0, 0.9), count=50, f_range=(1, F), drift=(0, 0, -0.04))
    cam, tgt = pov_camera(root)
    L.shake(cam, 1, 30, amp=0.008, seed=17)
    L.channel_grade()


# ======================================================================= 18 / 19 helpers
def striped():
    if "Striped" in L._MATS:
        return L._MATS["Striped"]
    m = bpy.data.materials.new("Striped")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.35
    w = n.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 3
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (*L.ACCENT, 1)
    tc = n.new("ShaderNodeTexCoord")
    l.new(tc.outputs["Object"], w.inputs["Vector"])
    l.new(w.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    L._MATS["Striped"] = m
    return m


def buffer_unit(x, floor, m):
    """Oil buffer: striped cylinder, chrome plunger, rubber pad. Returns plunger."""
    body = L.cyl(f"Buffer{x}", 0.13, 0.75, (x, 0, floor + 0.375), striped(), 32)
    pl = L.cyl(f"Plunger{x}", 0.075, 0.4, (x, 0, floor + 0.75 + 0.2), m["steel"], 32)
    pad = L.cyl(f"Pad{x}", 0.11, 0.06, (0, 0, 0.2 + 0.03), L.mat("Rubber", (0.04, 0.04, 0.04), 0.8), 32)
    pad.parent = pl
    pad.location = (0, 0, 0.23)
    return pl


def pit(m, floor=-1.5):
    L.box("PitFloor", (4, 4, 0.2), (0, 0, floor - 0.1), m["dark_concrete"])


# ======================================================================= 18
def shot18():
    """Low angle in the dark pit: yellow-black buffers, the shaft vanishes upward."""
    m = base(18)
    F = frames(18)
    floor = -1.5
    pit(m, floor)
    L.shaft(floor - 0.2, 70, doors=range(1, 21))
    for x in (-0.45, 0.45):
        buffer_unit(x, floor, m)
    L.governor_rope(floor, 70)
    tension = L.cyl("GovTension", 0.15, 0.05, (L.GOV_POS.x, L.GOV_POS.y + 0.15, floor + 0.4), m["yellow"],
                    32, rot=(0, math.radians(90), 0))
    L.point("FarLamp", (0.5, 0.8, 45), 300, (1, 0.85, 0.6), 0.3)
    wall_lamps(0, 70)
    cam = L.camera("Cam", 16, fstop=4, focus=1.3)
    tgt = L.empty("Target")
    L.path(cam, [(1, (-1.05, -1.2, floor + 0.3)), (F, (-0.95, -1.1, floor + 0.6))])
    L.path(tgt, [(1, (0.1, 0.15, floor + 2.2)), (F, (0.05, 0.2, floor + 4.5))])
    L.aim(cam, tgt)
    L.key_rim((0, 0, floor + 0.8), key_dir=(-0.8, -1, 0.6), dist=2.0)
    L.channel_grade()


# ======================================================================= 19
def shot19():
    """A slow test car settles onto a buffer: buffers are for slow impacts only."""
    m = base(19)
    F = frames(19)
    floor = -1.5
    pit(m, floor)
    L.shaft(floor - 0.2, 12, hide=("-y",))
    pls = [buffer_unit(x, floor, m) for x in (-0.45, 0.45)]
    parts = L.car(1.0)
    root = parts["root"]
    top = floor + 0.75 + 0.4 + 0.06        # top of pad
    contact_z = top + 0.19
    z, v = 1.0, 0.55
    contact = None
    for f in range(1, F + 1):
        if z <= contact_z:
            contact = contact or f
            v = max(0.0, v - 0.016)
        z -= v / L.FPS
        root.location.z = z
        root.keyframe_insert("location", frame=f)
        for pl in pls:
            pl.location.z = floor + 0.95 - max(0.0, contact_z - z)
            pl.keyframe_insert("location", frame=f)
    cam = L.camera("Cam", 50, fstop=2.8, focus=pls[0])
    tgt = L.empty("Target")
    L.path(cam, [(1, (-1.0, -2.4, floor + 1.1)), (F, (-0.75, -1.6, floor + 0.95))])
    L.path(tgt, [(1, (-0.4, 0, floor + 1.0)), (F, (-0.45, 0, floor + 0.9))])
    L.aim(cam, tgt)
    L.key_rim((-0.45, 0, floor + 0.9), key_dir=(-1, -1, 0.7), dist=2.0)
    L.channel_grade()


# ======================================================================= 20
def shot20():
    """POV in the falling car: a phone and keys float up, weightless."""
    base(20)
    F = frames(20)
    z0 = L.floor_z(49)
    parts, inner = pov_car(z0, 20)
    root = parts["root"]
    L.free_fall_keys(root, 1, F, z0, v0=3.0)
    L.display_numbers(root, [49], [(1, F)], L.CAR_D - 0.06)
    flicker(inner, 1, F, off_chance=0.15, seed=9)
    phone = L.box("Phone", (0.075, 0.155, 0.009), (0, 0, 0), L.mat("PhoneBody", (0.04, 0.04, 0.045), 0.3, metal=0.5), 0.004)
    screen = L.box("Screen", (0.068, 0.145, 0.001), (0, 0, 0.005), L.mat("PhoneScreen", (0.01, 0.01, 0.012), 0.05,
                                                                          emit=(0.5, 0.6, 0.8), emit_strength=0.6))
    screen.parent = phone
    keys = L.empty("Keys")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.0018, location=(0, 0, 0))
    ring = bpy.context.active_object
    ring.data.materials.append(L.M()["steel"])
    ring.parent = keys
    for j in range(2):
        k = L.box(f"Key{j}", (0.012, 0.055, 0.002), (0.01 * j, 0.04, 0), L.M()["steel"], 0.001)
        k.parent = keys
        k.rotation_euler = (0, 0, 0.4 * j)
    rnd = random.Random(20)
    for o, start, spin_ax in ((phone, Vector((-0.12, -0.1, 0.95)), (2.0, 0.7, 1.2)),
                              (keys, Vector((0.12, -0.15, 1.0)), (1.5, 2.2, 0.5))):
        o.parent = root
        for f in range(1, F + 1, 2):
            t = (f - 1) / L.FPS
            o.location = start + Vector((0.02 * t, -0.03 * t, 0.22 * t))
            o.rotation_euler = (spin_ax[0] * t, spin_ax[1] * t, spin_ax[2] * t)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    cam = L.camera("Cam", 22, fstop=2.0, focus=0.6)
    cam.parent = root
    cam.location = (0.15, 0.4, 1.45)
    tgt = L.empty("Target")
    tgt.parent = root
    tgt.location = (0, -0.3, 1.1)
    L.aim(cam, tgt)
    L.shake(cam, 1, F, amp=0.008, seed=21)
    L.channel_grade()


# ======================================================================= 22
def shot22():
    """1945: a misty, sepia 1940s skyscraper; slow upward dolly (no plane shown)."""
    base(22, world=False)
    F = frames(22)
    L.world((0.55, 0.55, 0.52), 0.8)
    stone = tower_material(stone=True)
    tiers = [(60, 40, 85), (48, 32, 70), (36, 24, 60), (26, 18, 50), (16, 12, 35)]
    z = 0
    for i, (w, d, h) in enumerate(tiers):
        L.box(f"Tier{i}", (w, d, h), (0, 0, z + h / 2), stone)
        z += h
    L.box("Cap", (8, 8, 8), (0, 0, z + 4), stone)
    rnd = random.Random(45)
    for i in range(10):
        h = rnd.uniform(25, 90)
        L.box(f"Old{i}", (rnd.uniform(20, 40), rnd.uniform(20, 40), h),
              (rnd.choice([-1, 1]) * rnd.uniform(45, 110), rnd.uniform(-30, 140), h / 2), stone)
    L.box("Street", (2000, 2000, 1), (0, 0, -0.5), L.mat("Street", (0.18, 0.17, 0.16), 0.9))
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.0, (1, 0.95, 0.85), math.radians(10)
    so = L.link(bpy.data.objects.new("Sun", sun))
    so.rotation_euler = (math.radians(55), 0, math.radians(30))
    cam = L.camera("Cam", 28)
    tgt = L.empty("Target")
    L.path(cam, [(1, (18, -140, 3)), (F, (14, -118, 22))])
    L.path(tgt, [(1, (0, 0, 120)), (F, (0, 0, 175))])
    L.aim(cam, tgt)
    L.channel_grade(sepia=True, mist=True)


# ======================================================================= 23
def coil_pile(floor, m_obj):
    cu = bpy.data.curves.new("Coil", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.022
    cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    rnd = random.Random(8)
    n = 600
    sp.points.add(n - 1)
    for i in range(n):
        t = i / n
        a = t * 2 * math.pi * 14
        r = 0.25 + 0.5 * rnd.random() ** 0.5 * 0 + 0.45 * (0.5 + 0.5 * math.sin(t * 9))
        sp.points[i].co = (math.cos(a) * r, math.sin(a) * r * 0.9, floor + 0.05 + 0.5 * t, 1)
    o = L.link(bpy.data.objects.new("CoilPile", cu))
    o.data.materials.append(m_obj)
    return o


def shot23():
    """X-ray pit: the falling car slows over coiled cable and compressed air."""
    m = base(23, world=False)
    F = frames(23)
    xray_world()
    floor = -1.5
    L.box("PitX", (2.5, 2.7, 0.1), (0, 0, floor), L.xray("XPit", outline=3))
    for k, sz, loc in (("+y", (2.5, 0.1, 9), (0, 1.35, 3)), ("+x", (0.1, 2.7, 9), (1.25, 0, 3)),
                       ("-x", (0.1, 2.7, 9), (-1.25, 0, 3))):
        L.box(f"WallX{k}", sz, loc, L.xray("XWall", outline=2))
    coil_pile(floor, L.xray("XCoil", L.ACCENT, core=2.5))
    air = L.box("AirCushion", (2.4, 2.6, 1.0), (0, 0, 0), L.xray("XAir", L.ACCENT, outline=3))
    parts = L.car(5.0)
    root = parts["root"]
    cyan = L.xray("XCar", outline=5)
    for o in bpy.context.scene.objects:
        if o.name.startswith("Car") and o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(cyan)
    z, v = 5.0, 3.0                       # slow motion
    stop_z = floor + 0.75
    for f in range(1, F + 1):
        brake = max(0.0, min(1.0, (2.2 - z) / 2.0))
        v = max(0.05, v - 0.02 - 0.12 * brake)
        z = max(stop_z, z - v / L.FPS)
        root.location.z = z
        root.keyframe_insert("location", frame=f)
        h = max(0.15, z - 0.2 - (floor + 0.55))
        air.location.z = floor + 0.55 + h / 2
        air.scale.z = h
        air.keyframe_insert("location", frame=f)
        air.keyframe_insert("scale", frame=f)
    cam = L.camera("Cam", 30)
    tgt = L.empty("Target")
    L.path(cam, [(1, (3.6, -4.6, 2.2)), (F, (3.0, -3.8, 0.9))])
    L.path(tgt, [(1, (0, 0, 2.0)), (F, (0, 0, 0.2))])
    L.aim(cam, tgt)
    L.channel_grade(glow=True)


# ======================================================================= 24
def shot24():
    """The car rests in dust; the light flickers on, the door opens, warm light spills out."""
    m = base(24)
    F = frames(24)
    floor = -1.5
    pit(m, floor)
    L.shaft(floor - 0.2, 10, hide=("-y",))
    cz = floor + 0.75
    parts = L.car(cz, interior=True)
    root = parts["root"]
    root.rotation_euler = (math.radians(1.5), math.radians(-2), 0)
    parts["cab"].hide_render = True
    inner = parts["interior"]
    inner["walls"][3].hide_render = True              # open front
    st = m["steel"]
    shell = [L.box("ShellB", (L.CAR_W, 0.03, L.CAR_H), (0, L.CAR_D / 2, L.CAR_H / 2), st),
             L.box("ShellL", (0.03, L.CAR_D, L.CAR_H), (-L.CAR_W / 2, 0, L.CAR_H / 2), st),
             L.box("ShellR", (0.03, L.CAR_D, L.CAR_H), (L.CAR_W / 2, 0, L.CAR_H / 2), st),
             L.box("ShellT", (L.CAR_W, L.CAR_D, 0.03), (0, 0, L.CAR_H), st),
             L.box("FrontL", (0.32, 0.03, L.CAR_H), (-0.64, -L.CAR_D / 2, L.CAR_H / 2), st),
             L.box("FrontR", (0.32, 0.03, L.CAR_H), (0.64, -L.CAR_D / 2, L.CAR_H / 2), st),
             L.box("FrontTop", (L.CAR_W, 0.03, 0.35), (0, -L.CAR_D / 2, L.CAR_H - 0.175), st)]
    for s in shell:
        s.parent = root
    doors = []
    for sx in (-1, 1):
        d = L.box(f"DoorPanel{sx}", (0.48, 0.025, 2.1), (sx * 0.24, -L.CAR_D / 2 - 0.03, 1.05),
                  L.mat("DoorSteel", (0.5, 0.5, 0.5), 0.3, metal=1.0, bump=(300, 0.03)))
        d.parent = root
        d.keyframe_insert("location", frame=40)
        d.location.x = sx * 0.7
        d.keyframe_insert("location", frame=75)
        doors.append(d)
    lamp = inner["lamp_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    light = inner["light"].data
    rnd = random.Random(24)
    for f in range(1, F + 1):
        if f < 18:
            k = 0.0
        elif f < 34:
            k = rnd.choice([0.0, 0.2, 0.9])
        else:
            k = min(1.0, 0.6 + (f - 34) / 40)
        lamp.default_value = 8 * k
        lamp.keyframe_insert("default_value", frame=f)
        light.energy = 120 * k
        light.keyframe_insert("energy", frame=f)
    spill = L.area("Spill", (0, -0.2, cz + 1.2), (0, -3, cz + 0.3), 0, 1.2, (1, 0.85, 0.62))
    for f, e in ((40, 0), (75, 220), (F, 260)):
        spill.data.energy = e
        spill.data.keyframe_insert("energy", frame=f)
    coil_pile(floor, m["rope"])
    L.dust((0, -1.5, floor + 1.2), (2.4, 2.0, 2.2), count=90, f_range=(1, F), drift=(0, 0, -0.05))
    L.world((0.06, 0.07, 0.09), 1.0)
    L.area("Rim", (1.2, 1.6, floor + 3.5), (0, 0, cz + 1), 120, 2.5, (0.8, 0.9, 1.0))
    L.area("Key", (-2.0, -3.0, floor + 2.5), (0, 0, cz + 1), 40, 4.0, (1.0, 0.93, 0.85))
    cam = L.camera("Cam", 35, fstop=2.8, focus=3.5)
    tgt = L.empty("Target")
    L.path(cam, [(1, (0.4, -5.0, floor + 1.0)), (F, (0.15, -3.4, floor + 1.25))])
    L.path(tgt, [(1, (0, -0.75, cz + 1.0)), (F, (0, -0.75, cz + 1.1))])
    L.aim(cam, tgt)
    L.channel_grade()


SHOTS = {i: globals()[f"shot{i:02d}"] for i in range(1, 25)}
