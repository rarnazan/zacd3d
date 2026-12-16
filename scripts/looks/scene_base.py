"""
Shared 8-second look-test shot: a curved line of dominoes falls and the last
one knocks a red ball off the table. Real rigid-body physics, 4 camera cuts.

This module only builds geometry, physics and cameras. Each "look" (materials,
lights, world, post effects) is applied by scripts/looks/look_test.py.
"""
import math

import bpy
from mathutils import Vector

FPS = 30
FRAMES = 240                      # 8 seconds
TABLE_TOP = 0.0
TABLE_X, TABLE_Y = 2.6, 1.3       # half sizes of the table top
FLOOR_Z = -1.6
N_DOMINOES = 20
DOM_SIZE = (0.07, 0.24, 0.46)     # thickness (along path), width, height
BALL_R = 0.13
PUSH_FRAME = 45                   # first domino is tipped here (after the hook)
SLOWMO_SPEED = 0.3                # physics speed while the ball falls (slow motion)
SLOWMO_KEYS = [(140, 1.0), (146, SLOWMO_SPEED), (212, SLOWMO_SPEED), (222, 1.0)]


def _raw_point(u):
    x = -2.3 + 4.0 * u
    y = -0.2 + 0.55 * math.sin(u * math.pi * 2.2)
    return Vector((x, y, TABLE_TOP))


_SAMPLES = [_raw_point(i / 400) for i in range(401)]
_CUM = [0.0]
for _a, _b in zip(_SAMPLES, _SAMPLES[1:]):
    _CUM.append(_CUM[-1] + (_b - _a).length)


def path_point(t):
    """S-curve across the table, sampled at equal arc length, t in 0..1."""
    target = t * _CUM[-1]
    for i in range(400):
        if _CUM[i + 1] >= target:
            f = (target - _CUM[i]) / max(_CUM[i + 1] - _CUM[i], 1e-9)
            return _SAMPLES[i].lerp(_SAMPLES[i + 1], f)
    return _SAMPLES[-1].copy()


def path_dir(t):
    d = path_point(min(t + 0.001, 1)) - path_point(max(t - 0.001, 0))
    d.z = 0
    return d.normalized()


def add_box(name, size, loc, rot_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.rotation_euler.z = rot_z
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


def rigid(o, kind="ACTIVE", mass=1.0, friction=0.5, bounce=0.1, shape="BOX"):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.rigidbody.object_add(type=kind)
    rb = o.rigid_body
    rb.mass = mass
    rb.friction = friction
    rb.restitution = bounce
    rb.collision_shape = shape
    rb.collision_margin = 0.001
    o.select_set(False)
    return rb


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FRAMES
    objs = {"dominoes": []}

    # --- Room ---
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, FLOOR_Z))
    floor = bpy.context.active_object
    floor.name = "Floor"
    objs["floor"] = floor
    wall = add_box("Wall", (40, 0.2, 14), (0, 4.0, FLOOR_Z + 7))
    objs["wall"] = wall

    # --- Table ---
    top = add_box("TableTop", (TABLE_X * 2, TABLE_Y * 2, 0.12), (0, 0, TABLE_TOP - 0.06))
    objs["table"] = [top]
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg_h = TABLE_TOP - 0.12 - FLOOR_Z
            leg = add_box("TableLeg", (0.12, 0.12, leg_h),
                          (sx * (TABLE_X - 0.25), sy * (TABLE_Y - 0.25), FLOOR_Z + leg_h / 2))
            objs["table"].append(leg)

    # --- Dominoes along the curve ---
    for i in range(N_DOMINOES):
        t = i / (N_DOMINOES - 1)
        p = path_point(t)
        d = path_dir(t)
        rot = math.atan2(d.y, d.x)
        dom = add_box(f"Domino_{i:02d}", DOM_SIZE, p + Vector((0, 0, DOM_SIZE[2] / 2)), rot)
        objs["dominoes"].append(dom)

    # --- Ball, just past the last domino ---
    end = path_point(1.0)
    dend = path_dir(1.0)
    ball_loc = end + dend * 0.40 + Vector((0, 0, BALL_R))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=BALL_R, location=ball_loc, segments=48, ring_count=24)
    ball = bpy.context.active_object
    ball.name = "Ball"
    bpy.ops.object.shade_smooth()
    objs["ball"] = ball

    # --- Physics ---
    bpy.ops.rigidbody.world_add()
    rbw = scene.rigidbody_world
    rbw.substeps_per_frame = 20
    rbw.solver_iterations = 20
    rbw.point_cache.frame_start, rbw.point_cache.frame_end = 1, FRAMES

    rigid(floor, "PASSIVE", friction=0.6, bounce=0.5)
    rigid(wall, "PASSIVE", bounce=0.3)
    rigid(top, "PASSIVE", friction=0.5, bounce=0.2)
    for i, dom in enumerate(objs["dominoes"]):
        rb = rigid(dom, "ACTIVE", mass=0.2, friction=0.4, bounce=0.05)
        rb.linear_damping = 0.05
        rb.angular_damping = 0.05
    rb = rigid(ball, "ACTIVE", mass=0.25, friction=0.25, bounce=0.55, shape="SPHERE")
    rb.angular_damping = 0.02
    rb.linear_damping = 0.02

    # First domino: animated (kinematic) tip forward, then released to physics.
    first = objs["dominoes"][0]
    first.rigid_body.kinematic = True
    first.keyframe_insert("rotation_euler", frame=PUSH_FRAME)
    first.rigid_body.keyframe_insert("kinematic", frame=PUSH_FRAME)
    d0 = path_dir(0.0)
    axis = Vector((-d0.y, d0.x, 0))  # tip toward the next domino
    pivot_angle = math.radians(14)
    base = first.matrix_world.copy()
    from mathutils import Matrix
    tip = Matrix.Translation(first.location - Vector((0, 0, DOM_SIZE[2] / 2)) + d0 * DOM_SIZE[0] / 2) \
        @ Matrix.Rotation(pivot_angle, 4, axis) \
        @ Matrix.Translation(-(first.location - Vector((0, 0, DOM_SIZE[2] / 2)) + d0 * DOM_SIZE[0] / 2))
    first.matrix_world = tip @ base
    first.keyframe_insert("location", frame=PUSH_FRAME + 5)
    first.keyframe_insert("rotation_euler", frame=PUSH_FRAME + 5)
    first.matrix_world = base
    first.keyframe_insert("location", frame=PUSH_FRAME)
    first.rigid_body.kinematic = False
    first.rigid_body.keyframe_insert("kinematic", frame=PUSH_FRAME + 6)

    # Slow motion: animate the physics speed around the fall
    for f, v in SLOWMO_KEYS:
        rbw.time_scale = v
        rbw.keyframe_insert("time_scale", frame=f)

    return objs


def bake(scene=None):
    """Run the rigid-body simulation frame by frame, then store the result as
    ordinary keyframes and switch the simulation off. The .blend then plays back
    identically in any order (needed for stepped renders and single frames).
    Call BEFORE adding look modifiers (outlines, bevels) so collisions use clean shapes."""
    scene = scene or bpy.context.scene
    movers = [o for o in scene.objects if o.rigid_body and o.rigid_body.type == "ACTIVE"]
    track = {}
    for f in range(1, FRAMES + 1):
        scene.frame_set(f)
        for o in movers:
            track.setdefault(o.name, []).append(o.matrix_world.copy())
    scene.rigidbody_world.enabled = False
    for o in movers:
        o.animation_data_clear()
        o.rotation_mode = "QUATERNION"
        for f, m in enumerate(track[o.name], start=1):
            loc, rot, _ = m.decompose()
            o.location, o.rotation_quaternion = loc, rot
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
    scene.frame_set(1)
    return track


def _empty(name):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    return e


def _camera(name, lens, target):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cam = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(cam)
    c = cam.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    return cam


def _smooth(points, k=4):
    out = []
    for i in range(len(points)):
        win = points[max(0, i - k): i + k + 1]
        out.append(sum(win, Vector()) / len(win))
    return out


def setup_cameras(objs, track):
    """Four shots, cuts every ~1.5-3 s. Returns info about key moments."""
    scene = bpy.context.scene
    up = Vector((0, 0, 1))
    rest = [track[d.name][0].translation.copy() for d in objs["dominoes"]]
    fall = []
    for d in objs["dominoes"]:
        ms = track[d.name]
        fall.append(next((i + 1 for i, m in enumerate(ms) if (m.to_3x3() @ up).z < 0.7), FRAMES))
    ball = [m.translation.copy() for m in track["Ball"]]
    land = next((i + 1 for i, p in enumerate(ball) if p.z < FLOOR_Z + BALL_R + 0.03), FRAMES - 30)
    hit = fall[-1]
    cuts = [1, 55, hit - 5, 160]
    info = {"fall": fall, "land": land, "hit": hit, "cuts": cuts}

    def ball_at(f):
        return ball[min(max(f, 1), FRAMES) - 1]

    def key(obj, f, loc):
        obj.location = loc
        obj.keyframe_insert("location", frame=f)

    # --- Shot A: hook. Low wide shot along the still line, slow dolly-in.
    ta = _empty("TargetA")
    cam_a = _camera("CamA", 30, ta)
    d0 = path_dir(0.0)
    side = Vector((-d0.y, d0.x, 0))
    key(cam_a, cuts[0], rest[0] - d0 * 2.6 - side * 1.3 + Vector((0, 0, 0.30)))
    key(cam_a, cuts[1], rest[0] - d0 * 1.5 - side * 0.8 + Vector((0, 0, 0.18)))
    key(ta, cuts[0], path_point(0.35) + Vector((0, 0, 0.15)))
    key(ta, cuts[1], path_point(0.2) + Vector((0, 0, 0.18)))

    # --- Shot B: low tracking shot riding beside the wave of falling dominoes.
    tb = _empty("TargetB")
    cam_b = _camera("CamB", 28, tb)
    fronts = []
    for f in range(cuts[1], cuts[2] + 1):
        # fractional index of the domino falling right now
        idx = 0.0
        for i in range(len(fall) - 1):
            if fall[i] <= f < fall[i + 1]:
                idx = i + (f - fall[i]) / max(fall[i + 1] - fall[i], 1)
                break
            if f >= fall[-1]:
                idx = len(fall) - 1
        i0 = int(idx)
        i1 = min(i0 + 1, len(rest) - 1)
        fronts.append(rest[i0].lerp(rest[i1], idx - i0))
    fronts = _smooth(fronts, 6)
    for j, f in enumerate(range(cuts[1], cuts[2] + 1)):
        p = fronts[j]
        key(tb, f, Vector((p.x, p.y, 0.12)))
        key(cam_b, f, Vector((p.x - 0.9, p.y - 1.25, 0.10)))

    # --- Shot C: orbit around the last domino and ball, fast push-in at the hit.
    tc = _empty("TargetC")
    cam_c = _camera("CamC", 35, tc)
    center = ball_at(hit)
    n = cuts[3] - cuts[2]
    for j, f in enumerate(range(cuts[2], cuts[3] + 1)):
        t = j / n
        ang = math.radians(-130 + 60 * t)
        push = 1.0 if f < hit else max(0.0, 1 - (f - hit) / 6)       # fast push-in on the hit
        radius = 1.0 + 0.8 * push
        key(tc, f, ball_at(f) + Vector((0, 0, 0.02)))
        key(cam_c, f, center + Vector((math.cos(ang) * radius, math.sin(ang) * radius, 0.25 + 0.2 * push)))

    # --- Shot D: low angle from the floor, ball falls toward us in slow motion,
    #     camera shake on the landing, shallow depth of field.
    td = _empty("TargetD")
    cam_d = _camera("CamD", 40, td)
    cam_d.data.dof.use_dof = True
    cam_d.data.dof.focus_object = objs["ball"]
    cam_d.data.dof.aperture_fstop = 1.8
    lp = ball_at(land)
    base = Vector((lp.x + 1.3, lp.y - 2.0, FLOOR_Z + 0.20))   # outside the table, clear view
    tpts = _smooth([ball_at(f) for f in range(cuts[3], FRAMES + 1)], 3)
    import random
    rnd = random.Random(7)
    for j, f in enumerate(range(cuts[3], FRAMES + 1)):
        drift = (f - cuts[3]) / (FRAMES - cuts[3])
        loc = base + Vector((-0.2 * drift, 0.5 * drift, 0))
        if land <= f < land + 14:                                   # camera shake
            amp = 0.05 * (1 - (f - land) / 14)
            loc += Vector((rnd.uniform(-amp, amp), rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)))
        key(cam_d, f, loc)
        key(td, f, tpts[j])

    for f, cam in zip(cuts, (cam_a, cam_b, cam_c, cam_d)):
        m = scene.timeline_markers.new(cam.name, frame=f)
        m.camera = cam
    scene.camera = cam_a
    return info
