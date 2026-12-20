import math
import os
import sys
import bpy
from mathutils import Euler

OUT_DIR = r"C:\Users\aurabook\OneDrive\Desktop\EASY WIn\blender"
BLEND = os.path.join(OUT_DIR, "tung_tung_sahur.blend")
ART_DIR = r"C:\Users\aurabook\.gemini\antigravity\brain\4804e49f-2add-4c56-a802-27af42f44660"

print("STEP 1: Opening blend", flush=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
print("STEP 2: Configuring Cycles CPU", flush=True)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 2
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 1
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.threads_mode = "AUTO"

# Remove subsurf so BVH builds instantly
torso = bpy.data.objects.get("Torso_Kentongan")
if torso:
    for m in list(torso.modifiers):
        if m.type == "SUBSURF":
            torso.modifiers.remove(m)

# Simplify wood shader slightly? No, Cycles CPU handles Wave+Noise super fast!
root = bpy.data.objects.get("TungTung_Root")
if root and root.animation_data:
    root.animation_data_clear()

shots = [
    ("render_front.png", 1, 0),
    ("render_swing.png", 48, -28),
    ("render_impact.png", 56, 22),
]

for filename, frame, yaw_deg in shots:
    if root:
        root.rotation_euler = Euler((0, 0, math.radians(yaw_deg)), "XYZ")
    scene.frame_set(frame)
    out_path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = out_path
    print(f"STEP 3: Rendering {filename} (frame {frame})...", flush=True)
    bpy.ops.render.render(write_still=True)
    with open(out_path, "rb") as src, open(os.path.join(ART_DIR, filename), "wb") as dst:
        dst.write(src.read())
    print("RENDERED:", filename, os.path.getsize(out_path), flush=True)

print("ALL_DONE", flush=True)
