import json
import math
import os
import bpy
from mathutils import Quaternion, Vector

OUT_DIR = r"C:\Users\aurabook\OneDrive\Desktop\EASY WIn\blender"
ART_DIR = r"C:\Users\aurabook\.gemini\antigravity\brain\4804e49f-2add-4c56-a802-27af42f44660"
MOCAP_JSON = r"C:\Users\aurabook\OneDrive\Desktop\EASY WIn\references\hugo-dance\hugo_mocap.json"


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(o):
    if o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True


def make_honey_wood(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (12.0, 12.0, 1.8)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 3.2; wv.inputs["Distortion"].default_value = 2.8
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.15; rmp.color_ramp.elements[0].color = (0.38, 0.17, 0.055, 1.0)
    rmp.color_ramp.elements[1].position = 0.85; rmp.color_ramp.elements[1].color = (0.76, 0.41, 0.145, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_solid(name, col, rough=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m


def emp(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_mode = "QUATERNION"
    if parent:
        o.parent = parent
    return o


def gauss2(x, v, cx, cv, sx, sv):
    return math.exp(-(((x - cx) / sx) ** 2 + ((v - cv) / sv) ** 2))


def build_torso(mat, parent):
    segU, segV, tH, tRx, tRy = 56, 48, 1.38, 0.32, 0.22
    verts, faces = [], []
    for iv in range(segV + 1):
        v = iv / segV
        z_base = v * tH
        for iu in range(segU):
            ang = (iu / segU) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            sx = math.copysign(abs(ca) ** 0.72, ca)
            sy = math.copysign(abs(sa) ** 0.72, sa)
            cap, zOff = 1.0, 0.0
            if v > 0.90:
                tk = (v - 0.90) / 0.10
                cap = math.sqrt(max(0.015, 1 - tk * tk * 0.96))
                zOff = 0.064 * math.sin(tk * math.pi * 0.5)
            elif v < 0.07:
                bk = (0.07 - v) / 0.07
                cap = math.sqrt(max(0.06, 1 - bk * bk * 0.72))
                zOff = -0.02 * math.sin(bk * math.pi * 0.5)
            sw = math.exp(-((v - 0.68) / 0.19) ** 2) * 0.09
            x = sx * tRx * cap * (1 + sw)
            y = sy * tRy * cap * (1 + sw * 0.65)
            z = z_base + zOff
            if y < -0.03 and 0.44 < v < 0.92:
                fm = max(0.0, (-y / (tRy + 0.03)) ** 1.35)
                disp = 0.0
                disp -= 0.036 * gauss2(x, v, -0.136, 0.84, 0.105, 0.032)
                disp -= 0.036 * gauss2(x, v,  0.136, 0.84, 0.105, 0.032)
                disp += 0.044 * gauss2(x, v, -0.136, 0.75, 0.100, 0.058)
                disp += 0.044 * gauss2(x, v,  0.136, 0.75, 0.100, 0.058)
                disp -= 0.076 * gauss2(x, v, -0.192, 0.63, 0.100, 0.052)
                disp -= 0.076 * gauss2(x, v,  0.192, 0.63, 0.100, 0.052)
                disp -= 0.070 * gauss2(x, v,  0.0,   0.71, 0.058, 0.072)
                disp -= 0.124 * gauss2(x, v,  0.0,   0.655, 0.076, 0.042)
                disp += 0.034 * math.exp(-((x / 0.21) ** 2)) * math.exp(-((v - (0.565 + 0.055 * (x / 0.20) ** 2)) / 0.016) ** 2)
                disp -= 0.038 * math.exp(-((x / 0.12) ** 2)) * math.exp(-((v - (0.525 + 0.025 * (x / 0.13) ** 2)) / 0.028) ** 2)
                y += disp * fm
            verts.append((x, y, z))
    for iv in range(segV):
        for iu in range(segU):
            iun = (iu + 1) % segU
            faces.append((iv * segU + iu, iv * segU + iun, (iv + 1) * segU + iun, (iv + 1) * segU + iu))
    mesh = bpy.data.meshes.new("Torso_SF")
    mesh.from_pydata(verts, [], faces); mesh.update()
    o = bpy.data.objects.new("Torso_SF", mesh)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat); set_smooth(o); o.parent = parent


def build_face(m_lid, m_brow, m_mouth, m_sc, m_ir, m_pu, m_gl, parent):
    for side in (-1, 1):
        ex, ez, ey = side * 0.138, 1.036, -0.206
        bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=16, radius=0.116, location=(ex, ey + 0.010, ez))
        l = bpy.context.active_object; l.scale = (1.02, 0.58, 1.06); l.data.materials.append(m_lid); set_smooth(l); l.parent = parent
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=18, radius=0.106, location=(ex, ey - 0.006, ez))
        s = bpy.context.active_object; s.scale = (0.98, 0.68, 1.04); s.data.materials.append(m_sc); set_smooth(s); s.parent = parent
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.070, location=(ex - side * 0.006, ey - 0.058, ez - 0.004))
        ir = bpy.context.active_object; ir.scale = (0.98, 0.36, 1.04); ir.data.materials.append(m_ir); set_smooth(ir); ir.parent = parent
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.045, location=(ex - side * 0.006, ey - 0.074, ez - 0.004))
        pu = bpy.context.active_object; pu.scale = (0.98, 0.28, 1.04); pu.data.materials.append(m_pu); set_smooth(pu); pu.parent = parent
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.018, location=(ex + 0.020, ey - 0.086, ez + 0.024))
        gl = bpy.context.active_object; gl.data.materials.append(m_gl); set_smooth(gl); gl.parent = parent

        bc = bpy.data.curves.new(f"Br_{side}", "CURVE"); bc.dimensions = "3D"; bc.bevel_depth = 0.020; bc.bevel_resolution = 4
        sp = bc.splines.new("NURBS"); sp.points.add(2)
        for i, p in enumerate([(ex - side * 0.074, ey - 0.028, ez + 0.124), (ex, ey - 0.054, ez + 0.150), (ex + side * 0.080, ey - 0.022, ez + 0.116)]):
            sp.points[i].co = (*p, 1.0)
        sp.use_endpoint_u = True
        bo = bpy.data.objects.new(f"Brow_{side}", bc); bpy.context.collection.objects.link(bo); bo.data.materials.append(m_brow); bo.parent = parent

    mc = bpy.data.curves.new("Smile", "CURVE"); mc.dimensions = "3D"; mc.bevel_depth = 0.012; mc.bevel_resolution = 4
    sp = mc.splines.new("NURBS"); sp.points.add(4)
    for i, p in enumerate([(-0.196, -0.188, 0.842), (-0.100, -0.230, 0.784), (0, -0.240, 0.770), (0.100, -0.230, 0.784), (0.196, -0.188, 0.842)]):
        sp.points[i].co = (*p, 1.0)
    sp.use_endpoint_u = True
    mo = bpy.data.objects.new("Smile_Line", mc); bpy.context.collection.objects.link(mo); mo.data.materials.append(m_mouth); mo.parent = parent


def make_limb(name, rad_top, rad_bot, length, mat, parent):
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=rad_bot, radius2=rad_top, depth=length, location=(0, 0, -length * 0.5))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); set_smooth(o); o.parent = parent
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=rad_top * 1.04, location=(0, 0, 0))
    j = bpy.context.active_object; j.data.materials.append(mat); set_smooth(j); j.parent = parent


def build_rig(mat, parent):
    parts = {}
    for side, lbl in [(-1, "L"), (1, "R")]:
        sh = emp(f"Sh_{lbl}", (side * 0.29, 0, 0.69), parent); make_limb(f"Up_{lbl}", 0.058, 0.044, 0.40, mat, sh)
        el = emp(f"El_{lbl}", (0, 0, -0.40), sh); make_limb(f"Fo_{lbl}", 0.046, 0.032, 0.38, mat, el)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.052, location=(0, 0, -0.42))
        ha = bpy.context.active_object; ha.scale = (0.82, 0.54, 1.38); ha.data.materials.append(mat); set_smooth(ha); ha.parent = el
        parts[f"sh{lbl}"], parts[f"el{lbl}"] = sh, el

        hip = emp(f"Hip_{lbl}", (side * 0.132, 0, 0.03), parent); make_limb(f"Th_{lbl}", 0.054, 0.044, 0.42, mat, hip)
        kn = emp(f"Kn_{lbl}", (0, 0, -0.42), hip); make_limb(f"Sh_{lbl}", 0.044, 0.034, 0.40, mat, kn)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.124, location=(0, -0.09, -0.41))
        ft = bpy.context.active_object; ft.scale = (0.88, 1.65, 0.44); ft.data.materials.append(mat); set_smooth(ft); ft.parent = kn
        for t in range(5):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.024, location=((t - 2) * 0.036 * (-side), -0.26 + t * 0.012, -0.425))
            toe = bpy.context.active_object; toe.scale = (0.86, 1.45 - t * 0.10, 0.78); toe.data.materials.append(mat); set_smooth(toe); toe.parent = kn
        parts[f"hip{lbl}"], parts[f"kn{lbl}"] = hip, kn
    return parts


def three_to_blender_dir(vx, vy, vz):
    # Three.js faces +Z (x right, y up, z toward camera) -> Blender faces -Y (x right, z up, y away -> -y toward camera)
    return Vector((vx, -vz, vy)).normalized()


def aim_bone_world(obj, target_dir, rest_vec):
    if obj.parent:
        bpy.context.view_layer.update()
        pq = obj.parent.matrix_world.to_quaternion().inverted()
        local_d = pq @ target_dir
    else:
        local_d = target_dir
    obj.rotation_quaternion = rest_vec.rotation_difference(local_d)


def main():
    clear_scene()
    m_wood = make_honey_wood("HoneyCedar")
    m_lid = make_solid("Lid", (0.48, 0.23, 0.08), 0.48)
    m_brow = make_solid("Brow", (0.18, 0.08, 0.03), 0.56)
    m_mouth = make_solid("Mouth", (0.15, 0.06, 0.02), 0.60)
    m_sc = make_solid("Sclera", (0.96, 0.94, 0.91), 0.12)
    m_ir = make_solid("Iris", (0.20, 0.10, 0.05), 0.08)
    m_pu = make_solid("Pupil", (0.02, 0.015, 0.025), 0.04)
    m_gl = make_solid("Glint", (1.0, 1.0, 1.0), 0.02)

    root = emp("Sahur_Root", (0, 0, 0))
    body = emp("Body_Pivot", (0, 0, 0.84), root)
    build_torso(m_wood, body)
    build_face(m_lid, m_brow, m_mouth, m_sc, m_ir, m_pu, m_gl, body)
    parts = build_rig(m_wood, body)

    mocap = json.load(open(MOCAP_JSON, "r", encoding="utf-8"))
    scene = bpy.context.scene
    scene.render.fps = 15
    scene.frame_start = 1
    scene.frame_end = len(mocap["frames"])

    V_UP = Vector((0, 0, 1))
    V_DOWN = Vector((0, 0, -1))
    for i, f in enumerate(mocap["frames"], start=1):
        body.location = Vector((f[0] * 0.36, 0, 0.84 + f[1] * 0.52))
        body.keyframe_insert("location", frame=i)
        aim_bone_world(body, three_to_blender_dir(f[2], f[3], f[4]), V_UP)
        body.keyframe_insert("rotation_quaternion", frame=i)
        for key, idx in [("shL", 5), ("elL", 8), ("hipL", 11), ("knL", 14), ("shR", 17), ("elR", 20), ("hipR", 23), ("knR", 26)]:
            aim_bone_world(parts[key], three_to_blender_dir(f[idx], f[idx + 1], f[idx + 2]), V_DOWN)
            parts[key].keyframe_insert("rotation_quaternion", frame=i)

    # Violet-lit stage matching site theme
    w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.015, 0.012, 0.030, 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    bpy.ops.object.light_add(type="AREA", location=(-2.2, -2.8, 2.5))
    k = bpy.context.active_object; k.data.energy = 240; k.data.size = 2.0; k.data.color = (1.0, 0.86, 0.72)
    k.rotation_euler = (math.radians(52), 0, math.radians(-38))
    bpy.ops.object.light_add(type="AREA", location=(2.6, 1.4, 2.2))
    r = bpy.context.active_object; r.data.energy = 320; r.data.size = 2.4; r.data.color = (0.66, 0.44, 1.0)
    r.rotation_euler = (math.radians(60), 0, math.radians(130))
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.02))
    g = bpy.context.active_object; g.data.materials.append(make_solid("Floor", (0.02, 0.017, 0.035), 0.9))
    bpy.ops.object.camera_add(location=(0.05, -4.15, 1.15), rotation=(math.radians(86), 0, 0))
    cam = bpy.context.active_object; cam.data.lens = 45; scene.camera = cam

    scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.samples = 24
    scene.cycles.use_denoising = False; scene.render.resolution_x = 560; scene.render.resolution_y = 560

    blend_p = os.path.join(OUT_DIR, "tung_tung_sahur.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_p)
    glb_p = os.path.join(OUT_DIR, "tung_tung_sahur.glb")
    bpy.ops.export_scene.gltf(filepath=glb_p, export_format="GLB", export_animations=True, export_yup=True)
    print("SAVED_GLB:", glb_p, os.path.getsize(glb_p), flush=True)

    for fname, frm in [("sf_01_frog.png", 1), ("sf_02_shrug.png", 121), ("sf_03_lunge.png", 211)]:
        scene.frame_set(frm)
        op = os.path.join(OUT_DIR, fname)
        scene.render.filepath = op
        bpy.ops.render.render(write_still=True)
        with open(op, "rb") as s, open(os.path.join(ART_DIR, fname), "wb") as d:
            d.write(s.read())
        print("RENDERED:", fname, os.path.getsize(op), flush=True)


if __name__ == "__main__":
    main()
