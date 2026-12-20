import math
import os
import bpy
from mathutils import Euler, Vector

OUT_DIR = r"C:\Users\aurabook\OneDrive\Desktop\EASY WIn\blender"
ART_DIR = r"C:\Users\aurabook\.gemini\antigravity\brain\4804e49f-2add-4c56-a802-27af42f44660"
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj):
    if obj.type != "MESH":
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True


def make_wood_material(name, col_a, col_b, roughness=0.48, scale_z=2.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14.0, 14.0, scale_z)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 4.6
    wave.inputs["Detail"].default_value = 4.0

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0

    mix_fac = nt.nodes.new("ShaderNodeMix")
    mix_fac.data_type = "FLOAT"
    mix_fac.inputs["Factor"].default_value = 0.35

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.01

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_fac.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_fac.inputs["B"])
    nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_solid_material(name, color, roughness=0.3, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def create_empty(name, loc=(0, 0, 0), parent=None):
    emp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(emp)
    emp.location = loc
    if parent:
        emp.parent = parent
    return emp


def build_torso(mat_wood, parent):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.22, depth=1.34, location=(0, 0, 0.67))
    torso = bpy.context.active_object
    torso.name = "Torso_Kentongan"
    mesh = torso.data
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=6)
    bpy.ops.object.mode_set(mode="OBJECT")

    for v in mesh.vertices:
        z_norm = (v.co.z + 0.67) / 1.34
        cheek = math.exp(-((z_norm - 0.72) / 0.14) ** 2) * 0.14
        taper = 1.0 + cheek - 0.06 * math.sin(z_norm * math.pi)
        v.co.x *= 1.04 * taper
        v.co.y *= 0.86 * (1.0 + cheek * 0.6)
        if z_norm > 0.96:
            r = math.hypot(v.co.x, v.co.y)
            v.co.z += 0.035 * max(0.0, 1.0 - (r / 0.24) ** 2)

    mesh.update()
    bevel = torso.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.025
    bevel.segments = 3
    torso.data.materials.append(mat_wood)
    set_smooth(torso)
    torso.parent = parent
    return torso


def build_face(mat_wood, mat_dark, mat_sclera, mat_pupil, mat_spec, mat_lip, parent):
    face_root = create_empty("Face_Root", (0, -0.185, 0.98), parent)

    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.075, location=(side * 0.11, 0.015, -0.055))
        cheek = bpy.context.active_object
        cheek.name = f"Cheek_{'L' if side < 0 else 'R'}"
        cheek.scale = (1.15, 0.72, 0.75)
        cheek.data.materials.append(mat_wood)
        set_smooth(cheek)
        cheek.parent = face_root

        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.068, minor_radius=0.016,
            major_segments=32, minor_segments=12,
            location=(side * 0.092, -0.018, 0.065),
            rotation=(math.radians(90), 0, math.radians(side * -10))
        )
        lid = bpy.context.active_object
        lid.name = f"Eyelid_{'L' if side < 0 else 'R'}"
        lid.scale = (1.0, 1.08, 0.9)
        lid.data.materials.append(mat_dark)
        set_smooth(lid)
        lid.parent = face_root

        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=20, radius=0.066, location=(side * 0.092, -0.014, 0.065))
        eye = bpy.context.active_object
        eye.name = f"Eye_{'L' if side < 0 else 'R'}"
        eye.scale = (0.98, 0.72, 1.08)
        eye.data.materials.append(mat_sclera)
        set_smooth(eye)
        eye.parent = face_root

        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.036, location=(side * 0.092, -0.056, 0.065))
        pupil = bpy.context.active_object
        pupil.name = f"Pupil_{'L' if side < 0 else 'R'}"
        pupil.scale = (0.98, 0.35, 1.08)
        pupil.data.materials.append(mat_pupil)
        set_smooth(pupil)
        pupil.parent = face_root

        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.011, location=(side * 0.092 + 0.014, -0.068, 0.082))
        glint = bpy.context.active_object
        glint.name = f"Glint_{'L' if side < 0 else 'R'}"
        glint.data.materials.append(mat_spec)
        set_smooth(glint)
        glint.parent = face_root

        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.018, depth=0.145, location=(side * 0.094, -0.032, 0.165))
        brow = bpy.context.active_object
        brow.name = f"Brow_{'L' if side < 0 else 'R'}"
        brow.rotation_euler = (0, math.radians(90 + side * 14), math.radians(side * -12))
        brow.scale = (0.9, 0.7, 1.0)
        brow.data.materials.append(mat_dark)
        set_smooth(brow)
        brow.parent = face_root

    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.048, radius2=0.022, depth=0.17, location=(0, -0.045, 0.01))
    nose = bpy.context.active_object
    nose.name = "Nose"
    nose.rotation_euler = (math.radians(-16), 0, 0)
    nose.scale = (0.95, 1.15, 1.0)
    nose.data.materials.append(mat_wood)
    set_smooth(nose)
    nose.parent = face_root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.042, location=(0, -0.068, -0.045))
    tip = bpy.context.active_object
    tip.name = "Nose_Tip"
    tip.scale = (1.15, 0.85, 0.75)
    tip.data.materials.append(mat_wood)
    set_smooth(tip)
    tip.parent = face_root

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.115, minor_radius=0.011,
        major_segments=32, minor_segments=10,
        location=(0, -0.02, -0.04),
        rotation=(math.radians(82), 0, 0)
    )
    mouth = bpy.context.active_object
    mouth.name = "Mouth_Crease"
    for v in mouth.data.vertices:
        if v.co.z > -0.01:
            v.co.z = -0.01
    mouth.scale = (1.02, 0.9, 0.42)
    mouth.location = (0, -0.045, -0.068)
    mouth.data.materials.append(mat_lip)
    set_smooth(mouth)
    mouth.parent = face_root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.035, location=(0, -0.038, -0.145))
    lip_low = bpy.context.active_object
    lip_low.name = "Chin_Lip"
    lip_low.scale = (2.1, 0.7, 0.45)
    lip_low.data.materials.append(mat_wood)
    set_smooth(lip_low)
    lip_low.parent = face_root


def build_arm(side, mat_wood, parent):
    label = "L" if side < 0 else "R"
    shoulder = create_empty(f"Shoulder_{label}", (side * 0.215, 0.0, 0.67), parent)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.036, location=(0, 0, 0))
    sj = bpy.context.active_object
    sj.name = f"ShoulderJoint_{label}"
    sj.data.materials.append(mat_wood)
    set_smooth(sj)
    sj.parent = shoulder

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.030, depth=0.30, location=(side * 0.02, 0, -0.15))
    upper = bpy.context.active_object
    upper.name = f"UpperArm_{label}"
    upper.data.materials.append(mat_wood)
    set_smooth(upper)
    upper.parent = shoulder

    elbow = create_empty(f"Elbow_{label}", (side * 0.02, 0, -0.30), shoulder)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.034, location=(0, 0, 0))
    ej = bpy.context.active_object
    ej.name = f"ElbowJoint_{label}"
    ej.data.materials.append(mat_wood)
    set_smooth(ej)
    ej.parent = elbow

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.026, depth=0.28, location=(0, 0, -0.14))
    fore = bpy.context.active_object
    fore.name = f"Forearm_{label}"
    fore.data.materials.append(mat_wood)
    set_smooth(fore)
    fore.parent = elbow

    hand = create_empty(f"Hand_{label}", (0, 0, -0.28), elbow)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.036, location=(0, 0, -0.02))
    palm = bpy.context.active_object
    palm.name = f"Palm_{label}"
    palm.scale = (0.9, 0.65, 1.25)
    palm.data.materials.append(mat_wood)
    set_smooth(palm)
    palm.parent = hand

    return shoulder, elbow, hand


def build_bat(mat_bat, parent_hand):
    bat_pivot = create_empty("Bat_Pivot", (0.0, -0.02, -0.03), parent_hand)
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.062, radius2=0.019, depth=0.96, location=(0, 0, -0.38))
    bat = bpy.context.active_object
    bat.name = "Baseball_Bat"
    bat.data.materials.append(mat_bat)
    set_smooth(bat)
    bat.parent = bat_pivot

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.026, location=(0, 0, 0.10))
    knob = bpy.context.active_object
    knob.name = "Bat_Knob"
    knob.scale = (1.0, 1.0, 0.65)
    knob.data.materials.append(mat_bat)
    set_smooth(knob)
    knob.parent = bat_pivot

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.062, location=(0, 0, -0.86))
    cap = bpy.context.active_object
    cap.name = "Bat_Cap"
    cap.scale = (1.0, 1.0, 0.55)
    cap.data.materials.append(mat_bat)
    set_smooth(cap)
    cap.parent = bat_pivot
    return bat_pivot


def build_articulated_leg(side, mat_wood, parent):
    """Articulated Hip -> Thigh -> Knee -> Shin -> Ankle/Foot for Hugo Hilaire frog squat & knock-knees!"""
    label = "L" if side < 0 else "R"
    hip = create_empty(f"Hip_{label}", (side * 0.115, 0, 0.02), parent)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.034, location=(0, 0, 0))
    hj = bpy.context.active_object
    hj.name = f"HipJoint_{label}"
    hj.data.materials.append(mat_wood)
    set_smooth(hj)
    hj.parent = hip

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.030, depth=0.38, location=(0, 0, -0.19))
    thigh = bpy.context.active_object
    thigh.name = f"Thigh_{label}"
    thigh.data.materials.append(mat_wood)
    set_smooth(thigh)
    thigh.parent = hip

    # Separate knee joint pivot
    knee = create_empty(f"Knee_{label}", (0, 0, -0.38), hip)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.037, location=(0, -0.01, 0))
    kj = bpy.context.active_object
    kj.name = f"KneeJoint_{label}"
    kj.scale = (0.95, 1.1, 1.15)
    kj.data.materials.append(mat_wood)
    set_smooth(kj)
    kj.parent = knee

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.025, depth=0.38, location=(0, 0, -0.19))
    shin = bpy.context.active_object
    shin.name = f"Shin_{label}"
    shin.data.materials.append(mat_wood)
    set_smooth(shin)
    shin.parent = knee

    foot = create_empty(f"Foot_{label}", (0, -0.02, -0.38), knee)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.095, location=(0, -0.08, -0.015))
    sole = bpy.context.active_object
    sole.name = f"Sole_{label}"
    sole.scale = (0.85, 1.55, 0.42)
    sole.data.materials.append(mat_wood)
    set_smooth(sole)
    sole.parent = foot

    for t in range(5):
        spread = (t - 2) * 0.026 * (-side)
        length = 0.055 if t in (0, 1) else 0.046
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=12, ring_count=8, radius=0.016,
            location=(spread, -0.22 + abs(t - 1) * 0.012, -0.032)
        )
        toe = bpy.context.active_object
        toe.name = f"Toe_{label}_{t}"
        toe.scale = (0.85, length / 0.025, 0.72)
        toe.data.materials.append(mat_wood)
        set_smooth(toe)
        toe.parent = foot

    return hip, knee, foot


def key_rot(obj, frame, rot_deg):
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def key_loc(obj, frame, loc):
    obj.location = Vector(loc)
    obj.keyframe_insert(data_path="location", frame=frame)


def animate_hugo_dance(body, sh_l, el_l, sh_r, el_r, bat, hip_l, kn_l, hip_r, kn_r):
    """Exact 16-beat choreography extracted from YouTube ref 1J-q8iX_Lv8 (Hugo Hilaire Dance Meme)."""
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 192  # 8-second loop

    # In Blender coords (facing -Y):
    #   rotation_euler.x < 0 tilts forward? Let's verify sign:
    #   For a cylinder pointing along -Z: rot_y > 0 swings -Z toward -X (LEFT of screen).
    #   For LEFT leg (side=-1, at -X): frog-outward = rot_y > 0 (thigh goes -X), shin counters rot_y < 0 (straight down)!
    #   For RIGHT leg (side=+1, at +X): frog-outward = rot_y < 0 (thigh goes +X), shin counters rot_y > 0 (straight down)!
    #   Knock-knees inward: LEFT rot_y < 0 (thigh goes inward +X), RIGHT rot_y > 0 (thigh goes inward -X)!
    #   rot_x < 0 bends forward/up toward -Y (camera)? Right-hand rule around +X: -Z rotated by -90° around X -> -Y (front!).
    #   Wait: right-hand rule around +X: +Y -> +Z, +Z -> -Y, -Z -> +Y. So rot_x > 0 brings -Z forward toward -Y (front!).
    #   For arms: pointing -Z. rot_y > 0 raises LEFT arm OUT to -X! rot_y < 0 raises RIGHT arm OUT to +X!

    # Tuples: (frame, body_z, body_rot(x,y,z),
    #          hipL(x,y,z), knL(x,y,z), hipR(x,y,z), knR(x,y,z),
    #          shL(x,y,z), elL_x, shR(x,y,z), elR_x, bat_x)
    # Sign note (Blender facing -Y): rot_x < 0 brings -Z limbs/torso FORWARD toward camera!
    keys = [
        # 1. HUGE WIDE FROG SQUAT #1 (Row 1 Col 1)
        (1,   0.64, (-4, 4, -4),   (-16, 56, 0),  (16, -56, 0),  (-14, -52, 0), (14, 52, 0),
              (-18, 72, 10), -58,  (-38, -28, 38), -96,  -18),
        # 2. Snap UP narrow bounce (Row 1 Col 2)
        (13,  0.79, (2, -5, 4),    (-4, 8, 0),    (4, -8, 0),    (-4, -10, 0),  (4, 10, 0),
              (-8, 18, 0), -26,    (-14, -12, 10), -38,  -18),
        # 3. KNOCK-KNEES IN #1 (Row 1 Col 3)
        (25,  0.76, (-4, 3, -2),   (-8, -16, 0),  (8, 28, 0),    (-8, 16, 0),   (8, -28, 0),
              (-8, 24, -6), -24,   (-12, -22, 8), -28,   -20),
        # 4. Pop up + hip shift (Row 1 Col 4)
        (37,  0.80, (2, -4, 3),    (-6, 4, 0),    (6, -4, 0),    (-4, -12, 0),  (4, 12, 0),
              (-12, 18, 4), -28,   (-14, -16, 14), -44,  -16),
        # 5. DEEP KNOCK-KNEES X-STANCE #2 (Row 2 Col 1)
        (49,  0.75, (-5, -2, 2),   (-10, -20, 0), (10, 34, 0),   (-10, 20, 0),  (10, -34, 0),
              (-6, 26, -8), -20,   (-10, -24, 6), -24,   -22),
        # 6. Upright neutral wide (Row 2 Col 2)
        (61,  0.79, (0, 2, 0),     (-2, 12, 0),   (2, -12, 0),   (-2, -12, 0),  (2, 12, 0),
              (-6, 20, 0), -20,    (-8, -20, 0), -24,    -18),
        # 7. Dip outward bow-leg (Row 2 Col 3)
        (73,  0.70, (-5, 3, -3),   (-14, 34, 0),  (14, -34, 0),  (-14, -34, 0), (14, 34, 0),
              (-18, 28, 8), -36,   (-22, -24, 16), -58,  -14),
        # 8. HUGE WIDE FROG SQUAT #2 (Row 2 Col 4)
        (85,  0.63, (-6, -4, 5),   (-18, 58, 0),  (18, -58, 0),  (-16, -54, 0), (16, 54, 0),
              (-42, 30, -38), -90, (-22, -70, -10), -54, -22),
        # 9. Chicken-wing elbows pop (Row 3 Col 1)
        (97,  0.80, (2, 0, 0),     (-2, 10, 0),   (2, -10, 0),   (-2, -10, 0),  (2, 10, 0),
              (-10, 52, 0), -78,   (-10, -52, 0), -78,   -18),
        # 10. Low chicken-wing pulse (Row 3 Col 2)
        (109, 0.74, (-4, 3, -2),   (-10, 20, 0),  (10, -20, 0),  (-10, -20, 0), (10, 20, 0),
              (-14, 62, 0), -86,   (-14, -62, 0), -86,   -20),
        # 11. WIDE "WHOA" SHRUG POP (Row 3 Col 3 — forearms UP in front!)
        (121, 0.80, (4, 0, 0),     (0, 18, 0),    (0, -18, 0),   (0, -18, 0),   (0, 18, 0),
              (-22, 82, 0), -98,   (-22, -82, 0), -98,   -28),
        # 12. Lean sway right + raised fists (Row 3 Col 4)
        (133, 0.76, (-2, -10, -8), (-8, 22, 0),   (8, -22, 0),   (-6, -12, 0),  (6, 12, 0),
              (-24, 60, 18), -90,  (-22, -96, -16), -92, -30),
        # 13. Transition wide step (Row 4 Col 1)
        (145, 0.78, (-2, 4, 2),    (-4, 16, 0),   (4, -16, 0),   (-4, -16, 0),  (4, 16, 0),
              (-10, 26, 0), -28,   (-12, -26, 0), -30,   -16),
        # 14. Load low bow-leg dip (Row 4 Col 2)
        (157, 0.70, (-8, -3, 2),   (-16, 34, 0),  (14, -34, 0),  (-16, -34, 0), (14, 34, 0),
              (-20, 38, 0), -46,   (-22, -38, 0), -48,   -12),
        # 15. ICONIC SIDE-LUNGE SCOOP + HIGH KICK (Row 4 Col 3 — leaning FORWARD, hands between thighs!)
        (169, 0.72, (-22, 10, -6), (-62, 52, 0),  (68, -42, 0),  (-14, -22, 0), (14, 22, 0),
              (-66, -24, 0), -28,  (-66, 24, 0), -30,    -20),
        # 16. Low scoop bounce pulse (Row 4 Col 4)
        (181, 0.68, (-26, 8, -4),  (-54, 50, 0),  (62, -40, 0),  (-18, -24, 0), (16, 24, 0),
              (-70, -26, 0), -24,  (-70, 26, 0), -26,    -24),
        # Seamless loop back to frame 1
        (192, 0.64, (-4, 4, -4),   (-16, 56, 0),  (16, -56, 0),  (-14, -52, 0), (14, 52, 0),
              (-18, 72, 10), -58,  (-38, -28, 38), -96,  -18),
    ]

    for (f, bz, brot, hl, kl, hr, kr, sl, elx, sr, erx, bx) in keys:
        key_loc(body, f, (0, 0, bz))
        key_rot(body, f, brot)
        key_rot(hip_l, f, hl)
        key_rot(kn_l, f, kl)
        key_rot(hip_r, f, hr)
        key_rot(kn_r, f, kr)
        key_rot(sh_l, f, sl)
        key_rot(el_l, f, (elx, 0, 0))
        key_rot(sh_r, f, sr)
        key_rot(el_r, f, (erx, 0, 0))
        key_rot(bat, f, (bx, 0, -14))


def setup_lighting_and_camera():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("SahurWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.015, 0.018, 0.028, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    bpy.ops.object.light_add(type="AREA", location=(-2.4, -2.8, 2.8))
    key = bpy.context.active_object
    key.data.energy = 280
    key.data.size = 2.0
    key.data.color = (1.0, 0.80, 0.56)
    key.rotation_euler = (math.radians(52), 0, math.radians(-42))

    bpy.ops.object.light_add(type="AREA", location=(2.8, 1.6, 2.4))
    rim = bpy.context.active_object
    rim.data.energy = 260
    rim.data.size = 2.4
    rim.data.color = (0.42, 0.66, 1.0)
    rim.rotation_euler = (math.radians(60), 0, math.radians(130))

    bpy.ops.object.light_add(type="AREA", location=(0.2, -3.5, 1.1))
    fill = bpy.context.active_object
    fill.data.energy = 90
    fill.data.size = 2.8
    fill.data.color = (0.85, 0.90, 1.0)
    fill.rotation_euler = (math.radians(82), 0, 0)

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0, 0, -0.02))
    ground = bpy.context.active_object
    ground.name = "Ground_Shadow"
    ground.data.materials.append(make_solid_material("Ground_Mat", (0.02, 0.024, 0.036), roughness=0.92))

    bpy.ops.object.camera_add(location=(0.15, -4.65, 1.25), rotation=(math.radians(85), 0, math.radians(2)))
    cam = bpy.context.active_object
    cam.data.lens = 42
    scene.camera = cam
    return cam


def main():
    clear_scene()
    mat_wood = make_wood_material("Teak_Wood", (0.34, 0.16, 0.05), (0.76, 0.44, 0.16), roughness=0.46, scale_z=1.8)
    mat_bat = make_wood_material("Bat_Wood", (0.24, 0.11, 0.03), (0.58, 0.30, 0.10), roughness=0.38, scale_z=2.6)
    mat_dark = make_solid_material("Wood_Dark", (0.14, 0.07, 0.03), roughness=0.58)
    mat_lip = make_solid_material("Mouth_Dark", (0.09, 0.04, 0.02), roughness=0.65)
    mat_sclera = make_solid_material("Eye_Sclera", (0.95, 0.94, 0.92), roughness=0.14)
    mat_pupil = make_solid_material("Eye_Pupil", (0.02, 0.02, 0.03), roughness=0.06)
    mat_spec = make_solid_material("Eye_Spec", (1.0, 1.0, 1.0), roughness=0.02)

    root = create_empty("TungTung_Root", (0, 0, 0))
    body = create_empty("Body_Pivot", (0, 0, 0.78), root)

    build_torso(mat_wood, body)
    build_face(mat_wood, mat_dark, mat_sclera, mat_pupil, mat_spec, mat_lip, body)

    sh_l, el_l, _ = build_arm(-1, mat_wood, body)
    sh_r, el_r, hand_r = build_arm(1, mat_wood, body)
    bat = build_bat(mat_bat, hand_r)

    hip_l, kn_l, _ = build_articulated_leg(-1, mat_wood, body)
    hip_r, kn_r, _ = build_articulated_leg(1, mat_wood, body)

    animate_hugo_dance(body, sh_l, el_l, sh_r, el_r, bat, hip_l, kn_l, hip_r, kn_r)
    setup_lighting_and_camera()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.render.resolution_x = 560
    scene.render.resolution_y = 560
    scene.render.image_settings.file_format = "PNG"

    blend_path = os.path.join(OUT_DIR, "tung_tung_sahur.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("SAVED_BLEND:", blend_path, flush=True)

    glb_path = os.path.join(OUT_DIR, "tung_tung_sahur.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_animations=True,
        export_yup=True,
        export_apply=False,
    )
    print("SAVED_GLB:", glb_path, flush=True)

    # Render the 4 signature Hugo Hilaire poses!
    shots = [
        ("hugo_01_frog_squat.png", 1),
        ("hugo_02_knock_knees.png", 49),
        ("hugo_03_shrug_pop.png", 121),
        ("hugo_04_side_kick_scoop.png", 169),
    ]
    for fname, frm in shots:
        scene.frame_set(frm)
        out_p = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        with open(out_p, "rb") as s, open(os.path.join(ART_DIR, fname), "wb") as d:
            d.write(s.read())
        print("RENDERED:", fname, os.path.getsize(out_p), flush=True)

    print("HUGO_ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
