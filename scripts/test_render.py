"""
Test render: a floor, a cube, one light and a slowly moving camera.
Renders 2 seconds of vertical (1080x1920) video with Eevee.

Run from the project folder:
    blender -b -P scripts/test_render.py
Output:
    renders/previews/test_render.mp4
"""
import math
import os

import bpy

# ---------- Settings you can change ----------
FPS = 30
SECONDS = 2
WIDTH, HEIGHT = 1080, 1920          # vertical video for YouTube Shorts
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_FILE = os.path.join(PROJECT_DIR, "renders", "previews", "test_render.mp4")
# ---------------------------------------------

# Start from an empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def make_material(name, color, roughness=0.5, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


# Floor
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
floor = bpy.context.active_object
floor.name = "Floor"
floor.data.materials.append(make_material("FloorMat", (0.35, 0.37, 0.4), roughness=0.8))

# Cube (slightly raised so it sits on the floor, and slowly spinning)
bpy.ops.mesh.primitive_cube_add(size=1.5, location=(0, 0, 0.75))
cube = bpy.context.active_object
cube.name = "Cube"
cube.data.materials.append(make_material("CubeMat", (0.9, 0.25, 0.1), roughness=0.3))
bpy.ops.object.modifier_add(type="BEVEL")
cube.modifiers["Bevel"].width = 0.05
cube.modifiers["Bevel"].segments = 3

# One light (sun with soft shadows)
bpy.ops.object.light_add(type="SUN", location=(4, -4, 8))
sun = bpy.context.active_object
sun.data.energy = 4.0
sun.data.angle = math.radians(8)
sun.rotation_euler = (math.radians(45), 0, math.radians(35))

# Soft grey sky so the shadows aren't pitch black
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.28, 0.33, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6

# Camera that always looks at the cube
bpy.ops.object.camera_add()
cam = bpy.context.active_object
cam.data.lens = 35
scene.camera = cam
track = cam.constraints.new(type="TRACK_TO")
track.target = cube
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"

# ---------- Animation ----------
total_frames = FPS * SECONDS
scene.frame_start = 1
scene.frame_end = total_frames
scene.render.fps = FPS

# Camera slowly orbits a quarter turn around the cube and drifts closer
for frame, angle_deg, dist, height in [(1, -110, 7.5, 3.0), (total_frames, -70, 6.5, 2.4)]:
    a = math.radians(angle_deg)
    cam.location = (dist * math.cos(a), dist * math.sin(a), height)
    cam.keyframe_insert("location", frame=frame)

# Cube turns 45 degrees
cube.rotation_euler = (0, 0, 0)
cube.keyframe_insert("rotation_euler", frame=1)
cube.rotation_euler = (0, 0, math.radians(45))
cube.keyframe_insert("rotation_euler", frame=total_frames)

# ---------- Render settings ----------
r = scene.render
eevee_ids = [e.identifier for e in r.bl_rna.properties["engine"].enum_items]
r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eevee_ids else "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 32
r.resolution_x = WIDTH
r.resolution_y = HEIGHT
r.resolution_percentage = 100

r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
r.ffmpeg.constant_rate_factor = "HIGH"
r.ffmpeg.ffmpeg_preset = "GOOD"
r.filepath = OUTPUT_FILE

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
print(f"Rendering {total_frames} frames with {r.engine} to {OUTPUT_FILE}")
bpy.ops.render.render(animation=True)
print(f"DONE: {OUTPUT_FILE}")
