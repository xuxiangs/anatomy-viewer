"""Export one Visible Human specimen (heart + vasculature v1.2, lung v1.4) from the HRA library."""
import sys, os, re, bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common_out import finalize

out, key = sys.argv[1], sys.argv[2]
heart_glbs, lung_glb = sys.argv[3:5], sys.argv[5]
bpy.ops.wm.read_factory_settings(use_empty=True)
for g in heart_glbs:
    bpy.ops.import_scene.gltf(filepath=g)
heart_names = {o.name for o in bpy.data.objects}
bpy.ops.import_scene.gltf(filepath=lung_glb)
lung_objs = [o for o in bpy.data.objects if o.name not in heart_names and o.type == "MESH"]

HEART = [  # regex on name without prefix -> id, group, max tris
 (r"^left_cardiac_atrium$", "la", "wall", 40000), (r"^right_cardiac_atrium$", "ra", "wall", 40000),
 (r"^(heart_)?left_ventricle$", "lv", "wall", 40000), (r"^(heart_)?right_ventricle$", "rv", "wall", 40000),
 (r"^interventricular_septum$", "ivs", "wall", 20000),
 (r"^mitral_valve$", "mv", "valve", 9000), (r"^tricuspid_valve$", "tv", "valve", 12000), (r"^aortic_valve$", "av", "valve", 6000), (r"^pulmonary_valve$", "pv", "valve", 6000),
 (r"^papillary_muscle_of_heart_ant(erior)?$", "pm_rv_ant", "pap", 3000), (r"^papillary_muscle_of_heart_(antlat|anterolateral)$", "pm_lv_al", "pap", 3000),
 (r"^papillary_muscle_of_heart_med(ial)?$", "pm_rv_sep", "pap", 1000), (r"^papillary_muscle_of_heart_pos(terior)?$", "pm_rv_inf", "pap", 1000),
 (r"^papillary_muscle_of_heart_(posmed|posteromedial)$", "pm_lv_pm", "pap", 3000),
 (r"^aortic_arch$", "arch", "aorta", 5000), (r"^ascending_aorta$", "asc", "aorta", 4000), (r"^descending_aorta_[ab]$", "desc", "aorta", 5000),
 (r"^brachiocephalic_artery_[ab]$", "bct", "aorta", 2500), (r"^left_common_carotid_artery_[ab]$", "lcca", "aorta", 2000), (r"^left_subclavian_artery_[ab]$", "lsa", "aorta", 2000),
 (r"^pulmonary_trunk$", "pt", "pa", 4000), (r"^pulmonary_artery_L$", "lpa", "pa", 5000), (r"^pulmonary_artery_R$", "rpa", "pa", 4000),
 (r"^pulmonary_vein_L_sup$", "lspv", "pvein", 2500), (r"^pulmonary_vein_L_inf$", "lipv", "pvein", 2500), (r"^pulmonary_vein_R_sup$", "rspv", "pvein", 2500), (r"^pulmonary_vein_R_inf$", "ripv", "pvein", 3000),
 (r"^superior_vena_cava$", "svc", "cava", 5000), (r"^inferior_vena_cava_[ab]$", "ivc", "cava", 5000),
 (r"^brachiocephalic_vein_L$", "lbcv", "cava", 4000), (r"^brachiocephalic_vein_R$", "rbcv", "cava", 3000),
 (r"^left_coronary_artery$", "lca", "cor", 1500), (r"^left_anterior_descending_artery$", "lad", "cor", 6000), (r"^left_circumflex_artery$", "lcx", "cor", 3000),
 (r"^diagonal_branch_of_left_anterior_descending_artery$", "diag", "cor", 2500), (r"^diagonal_branch_of_anterior_descending_branch_of_left_coronary_artery$", "diag2", "cor", 2000),
 (r"^left_marginal_branch$", "lmb", "cor", 2000), (r"^left_posterior_descending_branch_of_circumflex_branch_of_left_coronary_artery$", "pda", "cor", 3000),
 (r"^right_posterior_descending_artery$", "pda", "cor", 4000), (r"^posterior_left_ventricular_branch$", "plv", "cor", 2500),
 (r"^right_coronary_artery$", "rca", "cor", 7000), (r"^right_marginal_artery$", "rmb", "cor", 2500),
 (r"^coronary_sinus$", "cs", "cvein", 3000), (r"^great_cardiac_vein$", "gcv", "cvein", 4000), (r"^middle_cardiac_vein$", "mcv", "cvein", 3000),
 (r"^oblique_vein_of_left_atrium$", "ovla", "cvein", 900), (r"^left_marginal_vein$", "lmv", "cvein", 2500), (r"^posterior_vein_of_left_ventricle$", "pvlv", "cvein", 3000),
 (r"^anterior_cardiac_vein$", "acv", "cvein", 2500), (r"^small_cardiac_vein$", "scv", "cvein", 3000),
]
SEGN = {"apical": 1, "posterior": 2, "anterior": 3, "lateral": 4, "medial": 5, "superior": 6, "medial_basal": 7,
        "anterior_basal": 8, "lateral_basal": 9, "posterior_basal": 10, "posetrior_basal": 10, "lingula_superior": 4, "lingula_inferior": 5}
LOBAR = {"left_superior_lobar_bronchus": "lulb", "left_inferior_lobar_bronchus": "lllb", "right_superior_lobar_bronchus": "rulb",
         "right_middle_lobar_bronchus": "rmlb", "right_intermediate_bronchus": "bint", "right_lower_lobar_bronchus": "rllb",
         "right_inferior_lobar_bronchus": "rllb", "left_lingular_bronchus": "lling", "bronchus": "bx"}


def strip(n):
    return re.sub(r"^VH_[FM]_", "", re.sub(r"\.\d+$", "", n))


def lung_id(n):
    """returns (id, group, max tris) or None"""
    m = re.match(r"^(left_|right_)?(.*?)_bronchopulmonary_seg", n)
    if m:
        side = "R" if m.group(1) == "right_" else "L"
        return (f"s{side}{SEGN[m.group(2)]}", "lung", None)
    if n in ("hilum_L", "hilum_R"):
        return ("hil_" + n[-1].lower(), "lung", None)
    if n.startswith("hilum_"):
        return None
    m = re.match(r"^cartilage_of_(the_)?(lobar|tertiary)_bronchus_(L|R)$", n)
    if m:
        return (f"cart_{'lob' if m.group(2) == 'lobar' else 'seg'}_{m.group(3).lower()}", "cart", 9000 if m.group(2) == "lobar" else 16000)
    if n in LOBAR:
        return (LOBAR[n], "air", 3000)
    m = re.match(r"^(left|right)_(.+?)(_bronch(us|i))?$", n)
    if m and m.group(2) in SEGN:
        return (f"{m.group(1)[0]}b{SEGN[m.group(2)]}", "air", 4000)
    return None


def obj_bm(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return bm


def decimate_bm(bm, lim):
    bmesh.ops.triangulate(bm, faces=bm.faces)
    n = len(bm.faces)
    if lim and n > lim:
        me = bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        ob = bpy.data.objects.new("tmp", me)
        bpy.context.scene.collection.objects.link(ob)
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = lim / n
        bpy.context.view_layer.update()
        me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        bm.free()
        bm = bmesh.new()
        bm.from_mesh(me2)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    return bm


def bm_arrays(bm):
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    V = np.array([tuple(v.co) for v in bm.verts], dtype=np.float64)
    F = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int64)
    return V, F


acc = {}  # id -> dict(group, src, V list, F list)


def add(sid, grp, src, V, F):
    a = acc.setdefault(sid, dict(group=grp, src=[], V=[], F=[], n=0))
    a["src"].append(src)
    a["V"].append(V)
    a["F"].append(F + a["n"])
    a["n"] += len(V)


# ---- heart and great vessels (cropped above / below the heart)
zs = []
for o in bpy.data.objects:
    if o.name in heart_names and o.type == "MESH" and re.match(r"^(left|right)_cardiac_atrium$|^(heart_)?(left|right)_ventricle$", strip(o.name)):
        zs += [(o.matrix_world @ v.co).z for v in o.data.vertices]
ztop, zbot = max(zs) + 0.075, min(zs) - 0.05
for o in bpy.data.objects:
    if o.name not in heart_names or o.type != "MESH":
        continue
    nm = strip(o.name)
    for rx, sid, grp, lim in HEART:
        if re.match(rx, nm):
            break
    else:
        print("unmatched heart object", o.name)
        continue
    bm = obj_bm(o)
    for co, no in (((0, 0, ztop), (0, 0, 1)), ((0, 0, zbot), (0, 0, -1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    n_obj = sum(1 for x in bpy.data.objects if x.name in heart_names and x.type == "MESH" and re.match(rx, strip(x.name)))
    bm = decimate_bm(bm, lim // max(1, n_obj))
    V, F = bm_arrays(bm)
    bm.free()
    if len(F):
        add(sid, grp, o.name, V, F)

# ---- lungs: join each side's segment patches + hilum, subdivide once, split back by segment
for side in ("L", "R"):
    items = []
    for o in lung_objs:
        r = lung_id(strip(o.name))
        if not r or r[1] != "lung":
            continue
        s_ = r[0][-1].upper() if r[0].startswith("hil") else r[0][1]
        if s_ == side:
            items.append((r[0], o))
    bm = bmesh.new()
    for k, (sid, o) in enumerate(items):
        t = obj_bm(o)
        for f in t.faces:
            f.material_index = k
        me = bpy.data.meshes.new("t")
        t.to_mesh(me)
        t.free()
        bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("lung" + side)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("lung" + side, me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("s", "SUBSURF")
    m.levels = 1
    bpy.context.view_layer.update()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    full = bmesh.new()
    full.from_mesh(me2)
    bmesh.ops.triangulate(full, faces=full.faces)
    # orientation check: signed volume of the joined surface should be positive
    full.verts.ensure_lookup_table()
    from mathutils import Vector
    c = sum((v.co for v in full.verts), Vector((0, 0, 0))) / len(full.verts)
    vol = sum((f.verts[0].co - c).dot((f.verts[1].co - c).cross(f.verts[2].co - c)) for f in full.faces) / 6
    flip = vol < 0
    print(f"lung {side}: {len(items)} patches, {len(full.faces)} tris after subdivision, volume {abs(vol)*1e6:.0f} ml{' (flipped)' if flip else ''}")
    full.verts.ensure_lookup_table()
    full.verts.index_update()
    allV = np.array([tuple(v.co) for v in full.verts])
    for k, (sid, o) in enumerate(items):
        fs = [f for f in full.faces if f.material_index == k]
        idx = sorted({v.index for f in fs for v in f.verts})
        remap = {g: i for i, g in enumerate(idx)}
        F = np.array([[remap[v.index] for v in f.verts] for f in fs], dtype=np.int64)
        if flip:
            F = F[:, ::-1]
        add(sid, "lung", o.name, allV[idx], F)
    full.free()

# ---- bronchi and cartilage
for o in lung_objs:
    r = lung_id(strip(o.name))
    if not r or r[1] == "lung":
        if not r and not strip(o.name).startswith("hilum_"):
            print("unmatched lung object", o.name)
        continue
    sid, grp, lim = r
    bm = obj_bm(o)
    bm = decimate_bm(bm, lim)
    V, F = bm_arrays(bm)
    bm.free()
    add(sid, grp, o.name, V, F)

# ---- centre on the four chambers, convert to three.js mm, order parts
cv = np.concatenate([np.concatenate(acc[s]["V"]) for s in ("la", "ra", "lv", "rv")])
c = (cv.min(0) + cv.max(0)) / 2
ORDER = [x[1] for x in HEART]
parts = []
for sid in list(dict.fromkeys(ORDER)) + sorted(k for k in acc if k not in ORDER):
    if sid not in acc:
        continue
    a = acc[sid]
    V = np.concatenate(a["V"]) - c
    T = np.stack([V[:, 0] * 1000, V[:, 2] * 1000, -V[:, 1] * 1000], 1)
    F = np.concatenate(a["F"])
    parts.append(dict(id=sid, group=a["group"], src=a["src"], V=T, F=F))
    mn, mx = T.min(0), T.max(0)
    print(f"{sid:12s} {a['group']:6s} v={len(T):6d} t={len(F):6d} bbox mm ({mn[0]:.0f},{mn[1]:.0f},{mn[2]:.0f})-({mx[0]:.0f},{mx[1]:.0f},{mx[2]:.0f})")
finalize(parts, out, key)
