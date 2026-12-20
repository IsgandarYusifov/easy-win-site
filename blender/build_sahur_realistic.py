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
    for p in obj.data.polygons:
        p.use_smooth = True


def make_oiled_teak(name, col_dark, col_mid, col_light, roughness=0.33, coat=0.32):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.56
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.24

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (16.0, 16.0, 1.55)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 3.8
    wave.inputs["Distortion"].default_value = 3.6
    wave.inputs["Detail"].default_value = 5.0
    wave.inputs["Detail Scale"].default_value = 2.0

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 24.0
    noise.inputs["Detail"].default_value = 7.0

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.28

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (*col_dark, 1.0)
    e1 = ramp.color_ramp.elements.new(0.50)
    e1.color = (*col_mid, 1.0)
    ramp.color_ramp.elements[-1].position = 0.88
    ramp.color_ramp.elements[-1].color = (*col_light, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.008

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_mat(name, col, roughness=0.25, metallic=0.0, coat=0.0):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.04
    return m


def emp(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def gauss2(x, z, cx, cz, sx, sz):
    return math.exp(-(((x - cx) / sx) ** 2 + ((z - cz) / sz) ** 2))


def build_sculpted_log_torso(mat_wood, parent):
    """Build ONE seamless high-res wooden plank/log with sculpted face directly in its mesh!"""
    segs_u = 64
    segs_v = 56
    height = 1.38
    verts = []
    faces = []

    for iv in range(segs_v + 1):
        v = iv / segs_v  # 0 bottom .. 1 top
        z_base = v * height
        for iu in range(segs_u):
            z = z_base
            ang = (iu / segs_u) * math.tau
            ca = math.cos(ang)
            sa = math.sin(ang)

            # Rounded squircle cross-section (flat-ish front/back plank like original meme!)
            rx = 0.225
            ry = 0.165
            # Superellipse p=2.7
            sx = math.copysign(abs(ca) ** 0.78, ca)
            sy = math.copysign(abs(sa) ** 0.78, sa)

            # Slight organic body flare toward head/shoulders + slight hip taper
            head_swell = math.exp(-((v - 0.76) / 0.17) ** 2) * 0.17
            waist_dip = -math.exp(-((v - 0.36) / 0.22) ** 2) * 0.075
            scale = 1.0 + head_swell + waist_dip

            x = sx * rx * scale
            y = sy * ry * (1.0 + head_swell * 0.55 + waist_dip * 0.5)

            # Soft rounded top dome
            if v > 0.94:
                tk = (v - 0.94) / 0.06
                cap_scale = math.sqrt(max(0.02, 1.0 - tk * tk * 0.92))
                x *= cap_scale
                y *= cap_scale
                z += 0.025 * math.sin(tk * math.pi * 0.5)

            # Soft rounded bottom edge
            if v < 0.03:
                bk = (0.03 - v) / 0.03
                bs = math.sqrt(max(0.08, 1.0 - bk * bk * 0.55))
                x *= bs
                y *= bs

            # === SCULPT THE ICONIC MEME FACE DIRECTLY ON THE FRONT (-Y) ===
            if y < -0.02 and 0.52 < v < 0.95:
                # Front face mask smoothly fades to 0 near sides
                fm = max(0.0, (-y / (ry + 0.02)) ** 1.4)
                disp = 0.0  # negative = protrude forward toward -Y!

                # Forehead / brow ridge
                disp -= 0.028 * gauss2(x, v, -0.095, 0.855, 0.078, 0.026)
                disp -= 0.028 * gauss2(x, v,  0.095, 0.855, 0.078, 0.026)
                # Deep sunken eye sockets
                disp += 0.036 * gauss2(x, v, -0.092, 0.790, 0.064, 0.044)
                disp += 0.036 * gauss2(x, v,  0.092, 0.790, 0.064, 0.044)
                # Pronounced rounded cheekbones (the iconic meme grin-cheeks!)
                disp -= 0.056 * gauss2(x, v, -0.145, 0.720, 0.068, 0.042)
                disp -= 0.056 * gauss2(x, v,  0.145, 0.720, 0.068, 0.042)
                # Smooth nasal bridge + bulbous nose tip
                disp -= 0.042 * gauss2(x, v,  0.0,   0.775, 0.034, 0.052)
                disp -= 0.068 * gauss2(x, v,  0.0,   0.728, 0.044, 0.028)
                # Slight nostril flares
                disp -= 0.024 * gauss2(x, v, -0.036, 0.722, 0.020, 0.015)
                disp -= 0.024 * gauss2(x, v,  0.036, 0.722, 0.020, 0.015)
                # Wide smiling mouth groove (parabolic arc)
                mouth_v = 0.658 + 0.028 * (x / 0.13) ** 2
                mouth_mask = math.exp(-((x / 0.135) ** 2))
                disp += 0.034 * mouth_mask * math.exp(-((v - mouth_v) / 0.012) ** 2)
                # Soft protruding lower lip & chin
                lip_v = 0.636 + 0.020 * (x / 0.11) ** 2
                disp -= 0.024 * math.exp(-((x / 0.105) ** 2)) * math.exp(-((v - lip_v) / 0.015) ** 2)
                disp -= 0.022 * gauss2(x, v, 0.0, 0.600, 0.095, 0.028)

                y += disp * fm

            verts.append((x, y, z))

    # Side faces
    for iv in range(segs_v):
        for iu in range(segs_u):
            iu_next = (iu + 1) % segs_u
            a = iv * segs_u + iu
            b = iv * segs_u + iu_next
            c = (iv + 1) * segs_u + iu_next
            d = (iv + 1) * segs_u + iu
            faces.append((a, b, c, d))

    # Cap bottom & top
    bot_c = len(verts)
    verts.append((0, 0, 0.0))
    top_c = len(verts)
    verts.append((0, 0, height + 0.025))
    for iu in range(segs_u):
        iu_n = (iu + 1) % segs_u
        faces.append((bot_c, iu_n, iu))
        top_row = segs_v * segs_u
        faces.append((top_c, top_row + iu, top_row + iu_n))

    mesh = bpy.data.meshes.new("Torso_Sculpted")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Torso_Sculpted", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_wood)
    set_smooth(obj)
    obj.parent = parent
    return obj


def build_realistic_eyes_and_brows(mat_dark, mat_sclera, mat_iris, mat_pupil, mat_spec, mat_mouth, parent):
    """Expressive glossy unblinking meme eyes seated neatly inside sculpted sockets."""
    face_grp = emp("Face_Details", (0, 0, 0), parent)

    for side in (-1, 1):
        ex = side * 0.092
        ez = 1.090
        ey = -0.150

        # Warm dark-brown orbital rim / eyelid frame
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=0.075, location=(ex, ey + 0.004, ez))
        lid = bpy.context.active_object
        lid.name = f"EyeSocketRim_{'L' if side < 0 else 'R'}"
        lid.scale = (1.06, 0.56, 1.08)
        lid.data.materials.append(mat_dark)
        set_smooth(lid)
        lid.parent = face_grp

        # Glossy eyeball sclera (iconic large unblinking meme stare)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=20, radius=0.068, location=(ex, ey - 0.007, ez))
        eye = bpy.context.active_object
        eye.name = f"Eyeball_{'L' if side < 0 else 'R'}"
        eye.scale = (0.98, 0.62, 1.02)
        eye.data.materials.append(mat_sclera)
        set_smooth(eye)
        eye.parent = face_grp

        # Deep warm-brown iris ring
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.047, location=(ex, ey - 0.039, ez))
        iris = bpy.context.active_object
        iris.name = f"Iris_{'L' if side < 0 else 'R'}"
        iris.scale = (0.98, 0.34, 1.02)
        iris.data.materials.append(mat_iris)
        set_smooth(iris)
        iris.parent = face_grp

        # Huge glossy obsidian pupil
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.037, location=(ex, ey - 0.048, ez))
        pupil = bpy.context.active_object
        pupil.name = f"Pupil_{'L' if side < 0 else 'R'}"
        pupil.scale = (0.98, 0.28, 1.02)
        pupil.data.materials.append(mat_pupil)
        set_smooth(pupil)
        pupil.parent = face_grp

        # Double crisp catchlights (big + small) for living glossy uncanny stare!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.011, location=(ex + 0.015, ey - 0.052, ez + 0.018))
        g1 = bpy.context.active_object
        g1.data.materials.append(mat_spec)
        set_smooth(g1)
        g1.parent = face_grp

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.0055, location=(ex - 0.014, ey - 0.050, ez - 0.014))
        g2 = bpy.context.active_object
        g2.data.materials.append(mat_spec)
        set_smooth(g2)
        g2.parent = face_grp

        # Sculpted arched eyebrow curved tightly over brow ridge
        pts = [
            (ex - side * 0.056, ey - 0.024, ez + 0.088),
            (ex,                ey - 0.040, ez + 0.104),
            (ex + side * 0.058, ey - 0.018, ez + 0.080),
        ]
        curve = bpy.data.curves.new(f"BrowCurve_{'L' if side < 0 else 'R'}", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.014
        curve.bevel_resolution = 5
        spline = curve.splines.new("NURBS")
        spline.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            spline.points[i].co = (*p, 1.0)
        spline.use_endpoint_u = True
        brow = bpy.data.objects.new(f"Brow_{'L' if side < 0 else 'R'}", curve)
        bpy.context.collection.objects.link(brow)
        brow.data.materials.append(mat_dark)
        brow.parent = face_grp

    # Crisp dark smiling crease nestled inside sculpted mouth groove
    m_pts = [
        (-0.112, -0.150, 0.935),
        (-0.055, -0.172, 0.916),
        ( 0.000, -0.178, 0.910),
        ( 0.055, -0.172, 0.916),
        ( 0.112, -0.150, 0.935),
    ]
    mc = bpy.data.curves.new("MouthCrease", "CURVE")
    mc.dimensions = "3D"
    mc.bevel_depth = 0.009
    mc.bevel_resolution = 4
    sp = mc.splines.new("NURBS")
    sp.points.add(len(m_pts) - 1)
    for i, p in enumerate(m_pts):
        sp.points[i].co = (*p, 1.0)
    sp.use_endpoint_u = True
    mo = bpy.data.objects.new("Mouth_Line", mc)
    bpy.context.collection.objects.link(mo)
    mo.data.materials.append(mat_mouth)
    mo.parent = face_grp


def make_tapered_limb(name, profile, segs=20, mat=None, parent=None):
    """Profile = list of (z, rx, ry, y_off) from top to bottom."""
    verts = []
    faces = []
    for z, rx, ry, yo in profile:
        for i in range(segs):
            a = (i / segs) * math.tau
            verts.append((math.cos(a) * rx, math.sin(a) * ry + yo, z))
    for r in range(len(profile) - 1):
        for i in range(segs):
            inext = (i + 1) % segs
            a = r * segs + i
            b = r * segs + inext
            c = (r + 1) * segs + inext
            d = (r + 1) * segs + i
            faces.append((a, b, c, d))
    # Caps
    tc = len(verts); verts.append((0, profile[0][3], profile[0][0]))
    bc = len(verts); verts.append((0, profile[-1][3], profile[-1][0]))
    for i in range(segs):
        inext = (i + 1) % segs
        faces.append((tc, i, inext))
        br = (len(profile) - 1) * segs
        faces.append((bc, br + inext, br + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj)
    if parent:
        obj.parent = parent
    return obj


def build_organic_arm(side, mat_wood, parent):
    lbl = "L" if side < 0 else "R"
    sh = emp(f"Shoulder_{lbl}", (side * 0.21, 0.0, 0.67), parent)
    # Tapered organic upper arm with rounded deltoid
    make_tapered_limb(
        f"UpperArm_{lbl}",
        [
            ( 0.04, 0.022, 0.022, 0),
            ( 0.00, 0.042, 0.039, 0),
            (-0.08, 0.036, 0.034, 0),
            (-0.18, 0.030, 0.029, 0),
            (-0.29, 0.028, 0.027, 0),
            (-0.32, 0.024, 0.024, 0),
        ],
        segs=18, mat=mat_wood, parent=sh
    )
    el = emp(f"Elbow_{lbl}", (0, 0, -0.30), sh)
    make_tapered_limb(
        f"Forearm_{lbl}",
        [
            ( 0.02, 0.028, 0.027, 0),
            (-0.06, 0.031, 0.029, -0.003),
            (-0.16, 0.024, 0.022, 0),
            (-0.26, 0.019, 0.017, 0),
            (-0.29, 0.017, 0.015, 0),
        ],
        segs=18, mat=mat_wood, parent=el
    )
    hand = emp(f"Hand_{lbl}", (0, 0, -0.29), el)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.036, location=(0, -0.008, -0.035))
    palm = bpy.context.active_object
    palm.name = f"Palm_{lbl}"
    palm.scale = (0.78, 0.56, 1.38)
    palm.data.materials.append(mat_wood)
    set_smooth(palm)
    palm.parent = hand
    return sh, el, hand


def build_realistic_bat(mat_bat, mat_grip, parent_hand):
    bp = emp("Bat_Pivot", (0.0, -0.02, -0.04), parent_hand)
    make_tapered_limb(
        "Baseball_Bat",
        [
            ( 0.12, 0.028, 0.028, 0),   # knob flared
            ( 0.10, 0.020, 0.020, 0),   # neck
            ( 0.04, 0.019, 0.019, 0),   # grip
            (-0.18, 0.021, 0.021, 0),   # grip end
            (-0.42, 0.036, 0.036, 0),   # taper
            (-0.72, 0.058, 0.058, 0),   # barrel
            (-0.92, 0.064, 0.064, 0),   # sweet spot
            (-0.99, 0.056, 0.056, 0),   # bevel
            (-1.02, 0.030, 0.030, 0),   # dome
        ],
        segs=28, mat=mat_bat, parent=bp
    )
    # Dark leather grip wrap band
    make_tapered_limb(
        "Bat_Grip",
        [
            ( 0.08, 0.0215, 0.0215, 0),
            (-0.17, 0.0225, 0.0225, 0),
        ],
        segs=22, mat=mat_grip, parent=bp
    )
    return bp


def build_organic_leg(side, mat_wood, parent):
    lbl = "L" if side < 0 else "R"
    hip = emp(f"Hip_{lbl}", (side * 0.115, 0, 0.02), parent)
    # Sculpted slender thigh
    make_tapered_limb(
        f"Thigh_{lbl}",
        [
            ( 0.03, 0.036, 0.036, 0),
            (-0.04, 0.038, 0.040, 0),
            (-0.18, 0.031, 0.033, 0),
            (-0.34, 0.029, 0.031, -0.004),
            (-0.40, 0.032, 0.036, -0.008),
        ],
        segs=18, mat=mat_wood, parent=hip
    )
    knee = emp(f"Knee_{lbl}", (0, 0, -0.39), hip)
    # Sculpted calf & slim ankle
    make_tapered_limb(
        f"Shin_{lbl}",
        [
            ( 0.02, 0.033, 0.037, -0.008),
            (-0.06, 0.031, 0.034, 0.004),
            (-0.16, 0.032, 0.036, 0.010),  # calf bulge
            (-0.28, 0.024, 0.026, 0.004),
            (-0.38, 0.021, 0.022, 0.0),    # ankle
        ],
        segs=18, mat=mat_wood, parent=knee
    )
    foot = emp(f"Foot_{lbl}", (0, -0.01, -0.39), knee)
    # Arching meme bare foot (wider forefoot, rounded heel)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.095, location=(0, -0.088, -0.014))
    sole = bpy.context.active_object
    sole.name = f"FootBody_{lbl}"
    sole.scale = (0.86, 1.66, 0.42)
    sole.data.materials.append(mat_wood)
    set_smooth(sole)
    sole.parent = foot

    # 5 graduated splayed toes
    for t in range(5):
        spread = (t - 2) * 0.027 * (-side)
        tl = [0.066, 0.060, 0.052, 0.044, 0.036][t]
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=12, ring_count=10, radius=0.017,
            location=(spread, -0.228 + t * 0.011, -0.030)
        )
        toe = bpy.context.active_object
        toe.scale = (0.86, tl / 0.024, 0.72)
        toe.data.materials.append(mat_wood)
        set_smooth(toe)
        toe.parent = foot

    return hip, knee, foot


def key_rot(obj, frame, deg):
    obj.rotation_euler = Euler([math.radians(a) for a in deg], "XYZ")
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def key_loc(obj, frame, loc):
    obj.location = Vector(loc)
    obj.keyframe_insert(data_path="location", frame=frame)


def animate_hugo(body, sh_l, el_l, sh_r, el_r, bat, hip_l, kn_l, hip_r, kn_r):
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 192
    keys = [
        (1,   0.65, (-4, 4, -4),   (-16, 56, 0),  (16, -56, 0),  (-14, -52, 0), (14, 52, 0),
              (-18, 72, 10), -58,  (-38, -28, 38), -96,  -18),
        (13,  0.80, (2, -5, 4),    (-4, 8, 0),    (4, -8, 0),    (-4, -10, 0),  (4, 10, 0),
              (-8, 18, 0), -26,    (-14, -12, 10), -38,  -18),
        (25,  0.77, (-4, 3, -2),   (-8, -16, 0),  (8, 28, 0),    (-8, 16, 0),   (8, -28, 0),
              (-8, 24, -6), -24,   (-12, -22, 8), -28,   -20),
        (37,  0.81, (2, -4, 3),    (-6, 4, 0),    (6, -4, 0),    (-4, -12, 0),  (4, 12, 0),
              (-12, 18, 4), -28,   (-14, -16, 14), -44,  -16),
        (49,  0.76, (-5, -2, 2),   (-10, -20, 0), (10, 34, 0),   (-10, 20, 0),  (10, -34, 0),
              (-6, 26, -8), -20,   (-10, -24, 6), -24,   -22),
        (61,  0.80, (0, 2, 0),     (-2, 12, 0),   (2, -12, 0),   (-2, -12, 0),  (2, 12, 0),
              (-6, 20, 0), -20,    (-8, -20, 0), -24,    -18),
        (73,  0.71, (-5, 3, -3),   (-14, 34, 0),  (14, -34, 0),  (-14, -34, 0), (14, 34, 0),
              (-18, 28, 8), -36,   (-22, -24, 16), -58,  -14),
        (85,  0.64, (-6, -4, 5),   (-18, 58, 0),  (18, -58, 0),  (-16, -54, 0), (16, 54, 0),
              (-42, 30, -38), -90, (-22, -70, -10), -54, -22),
        (97,  0.81, (2, 0, 0),     (-2, 10, 0),   (2, -10, 0),   (-2, -10, 0),  (2, 10, 0),
              (-10, 52, 0), -78,   (-10, -52, 0), -78,   -18),
        (109, 0.75, (-4, 3, -2),   (-10, 20, 0),  (10, -20, 0),  (-10, -20, 0), (10, 20, 0),
              (-14, 62, 0), -86,   (-14, -62, 0), -86,   -20),
        (121, 0.81, (4, 0, 0),     (0, 18, 0),    (0, -18, 0),   (0, -18, 0),   (0, 18, 0),
              (-22, 82, 0), -98,   (-22, -82, 0), -98,   -28),
        (133, 0.77, (-2, -10, -8), (-8, 22, 0),   (8, -22, 0),   (-6, -12, 0),  (6, 12, 0),
              (-24, 60, 18), -90,  (-22, -96, -16), -92, -30),
        (145, 0.79, (-2, 4, 2),    (-4, 16, 0),   (4, -16, 0),   (-4, -16, 0),  (4, 16, 0),
              (-10, 26, 0), -28,   (-12, -26, 0), -30,   -16),
        (157, 0.71, (-8, -3, 2),   (-16, 34, 0),  (14, -34, 0),  (-16, -34, 0), (14, 34, 0),
              (-20, 38, 0), -46,   (-22, -38, 0), -48,   -12),
        (169, 0.73, (-22, 10, -6), (-62, 52, 0),  (68, -42, 0),  (-14, -22, 0), (14, 22, 0),
              (-66, -24, 0), -28,  (-66, 24, 0), -30,    -20),
        (181, 0.69, (-26, 8, -4),  (-54, 50, 0),  (62, -40, 0),  (-18, -24, 0), (16, 24, 0),
              (-70, -26, 0), -24,  (-70, 26, 0), -26,    -24),
        (192, 0.65, (-4, 4, -4),   (-16, 56, 0),  (16, -56, 0),  (-14, -52, 0), (14, 52, 0),
              (-18, 72, 10), -58,  (-38, -28, 38), -96,  -18),
    ]
    for (f, bz, brot, hl, kl, hr, kr, sl, elx, sr, erx, bx) in keys:
        key_loc(body, f, (0, 0, bz))
        key_rot(body, f, brot)
        key_rot(hip_l, f, hl); key_rot(kn_l, f, kl)
        key_rot(hip_r, f, hr); key_rot(kn_r, f, kr)
        key_rot(sh_l, f, sl);  key_rot(el_l, f, (elx, 0, 0))
        key_rot(sh_r, f, sr);  key_rot(el_r, f, (erx, 0, 0))
        key_rot(bat, f, (bx, 0, -14))


def setup_stage():
    scene = bpy.context.scene
    w = bpy.data.worlds.new("SahurVioletWorld")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.015, 0.013, 0.028, 1.0)
    bg.inputs["Strength"].default_value = 0.7

    # Warm pos-ronda lantern key
    bpy.ops.object.light_add(type="AREA", location=(-2.4, -2.7, 2.7))
    k = bpy.context.active_object
    k.data.energy = 320; k.data.size = 1.9; k.data.color = (1.0, 0.76, 0.48)
    k.rotation_euler = (math.radians(52), 0, math.radians(-42))

    # Rich violet rim light matching #9b6dff theme!
    bpy.ops.object.light_add(type="AREA", location=(2.6, 1.5, 2.5))
    r = bpy.context.active_object
    r.data.energy = 340; r.data.size = 2.4; r.data.color = (0.64, 0.42, 1.0)
    r.rotation_euler = (math.radians(58), 0, math.radians(130))

    # Soft lavender front fill
    bpy.ops.object.light_add(type="AREA", location=(0.2, -3.5, 1.25))
    f = bpy.context.active_object
    f.data.energy = 85; f.data.size = 2.8; f.data.color = (0.82, 0.74, 1.0)
    f.rotation_euler = (math.radians(82), 0, 0)

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.02))
    g = bpy.context.active_object
    g.data.materials.append(make_mat("Floor", (0.020, 0.017, 0.032), roughness=0.88))

    bpy.ops.object.camera_add(location=(0.12, -4.35, 1.28), rotation=(math.radians(85), 0, math.radians(1.5)))
    cam = bpy.context.active_object
    cam.data.lens = 45
    scene.camera = cam


def main():
    clear_scene()
    mat_wood = make_oiled_teak("Teak_Sculpted", (0.22, 0.09, 0.022), (0.58, 0.27, 0.075), (0.82, 0.46, 0.16), roughness=0.33, coat=0.32)
    mat_bat = make_oiled_teak("Bat_Sculpted", (0.16, 0.06, 0.015), (0.44, 0.19, 0.05), (0.68, 0.36, 0.12), roughness=0.28, coat=0.40)
    mat_grip = make_mat("Grip_Leather", (0.05, 0.04, 0.04), roughness=0.72)
    mat_dark = make_mat("Dark_Wood", (0.10, 0.045, 0.018), roughness=0.45)
    mat_mouth = make_mat("Mouth_Groove", (0.06, 0.022, 0.010), roughness=0.62)
    mat_sclera = make_mat("Sclera", (0.96, 0.94, 0.91), roughness=0.09, coat=0.85)
    mat_iris = make_mat("Iris", (0.18, 0.10, 0.05), roughness=0.06, coat=0.95)
    mat_pupil = make_mat("Pupil", (0.012, 0.010, 0.018), roughness=0.03, coat=1.0)
    mat_spec = make_mat("Catchlight", (1.0, 1.0, 1.0), roughness=0.02)

    root = emp("TungTung_Root", (0, 0, 0))
    body = emp("Body_Pivot", (0, 0, 0.80), root)

    build_sculpted_log_torso(mat_wood, body)
    build_realistic_eyes_and_brows(mat_dark, mat_sclera, mat_iris, mat_pupil, mat_spec, mat_mouth, body)

    sh_l, el_l, _ = build_organic_arm(-1, mat_wood, body)
    sh_r, el_r, hand_r = build_organic_arm(1, mat_wood, body)
    bat = build_realistic_bat(mat_bat, mat_grip, hand_r)

    hip_l, kn_l, _ = build_organic_leg(-1, mat_wood, body)
    hip_r, kn_r, _ = build_organic_leg(1, mat_wood, body)

    animate_hugo(body, sh_l, el_l, sh_r, el_r, bat, hip_l, kn_l, hip_r, kn_r)
    setup_stage()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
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

    for fname, frm in [
        ("realistic_01_front.png", 61),
        ("realistic_02_frog.png", 1),
        ("realistic_03_scoop.png", 169),
    ]:
        scene.frame_set(frm)
        out_p = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        with open(out_p, "rb") as s, open(os.path.join(ART_DIR, fname), "wb") as d:
            d.write(s.read())
        print("RENDERED:", fname, os.path.getsize(out_p), flush=True)
    print("REALISTIC_DONE", flush=True)


if __name__ == "__main__":
    main()
