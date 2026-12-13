import sys, os, bpy, bmesh, json, struct, base64, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common_out import finalize, annotate, lv_axis
import schematic
from mathutils.bvhtree import BVHTree
from mathutils import Vector
src, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
objs = bpy.data.objects
unnamed = [o.name for o in objs if o.parent and o.parent.name == "Coronary sinus" and set(o.name) == {"?"}]
U = unnamed[0] if unnamed else None
# id, [source objects], group, opts
S = [
 ("ra", ["Right atrium"], "wall", {"sub":2, "dec":0.55}),
 ("rv", ["Right ventricle"], "wall", {"sub":2, "dec":0.55}),
 ("la", ["Left atrium"], "wall", {"sub":2, "dec":0.55}),
 ("lv", ["Left ventricle"], "wall", {"sub":2, "dec":0.55}),
 ("pm_rv_ant", ["Anterior papillary muscle of right ventricle"], "pap", {}),
 ("pm_rv_inf", ["Inferior papillary muscle of right ventricle"], "pap", {}),
 ("pm_rv_sep", ["Septal papillary muscle of right ventricle"], "pap", {}),
 ("pm_lv_inf", ["Inferior papillary muscle of left ventricle"], "pap", {}),
 ("tv_inf", ["Inferior leaflet of right atrioventricular valve"], "valve", {"dec":0.75}),
 ("tv_sep", ["Septal leaflet of right atrioventricular valve"], "valve", {"dec":0.75}),
 ("mv_post", ["Posterior leaflet of left atrioventricular valve"], "valve", {"dec":0.75}),
 ("av_l", ["Left coronary leaflet"], "valve", {}),
 ("av_r", ["Right coronary leaflet"], "valve", {}),
 ("av_n", ["Non-coronary leaflet"], "valve", {}),
 ("pv_ant", ["Anterior semilunar leaflet of pulmonary valve"], "valve", {"dec":0.85}),
 ("pv_l", ["Left semilunar leaflet of pulmonary valve"], "valve", {"dec":0.85}),
 ("pv_r", ["Right semilunar leaflet of pulmonary valve"], "valve", {"dec":0.85}),
 ("lca", ["Left coronary artery"], "cor", {"res":(3,10)}),
 ("lad", ["Anterior interventricular artery"], "cor", {"res":(3,8)}),
 ("septal", ["Septal branches of anterior interventricular artery"], "cor", {"res":(1,6)}),
 ("lcx", ["Circumflex artery of heart"], "cor", {"res":(3,8)}),
 ("rca", ["Right coronary artery"], "cor", {"res":(3,8)}),
 ("rpl", ["Right inferolateral branch of right coronary artery"], "cor", {"res":(3,8)}),
 ("cs", ["Coronary sinus"], "cvein", {"res":(3,8)}),
 ("gcv", ["Great cardiac vein"], "cvein", {"res":(3,8)}),
 ("mcv", ["Middle cardiac vein"], "cvein", {"res":(3,8)}),
 ("pvlv", ["Inferior vein of left ventricle", "Inferior vein of left ventricle (//Posterior '')"], "cvein", {"res":(3,8)}),
 ("scv", [U] if U else [], "cvein", {"res":(3,8)}),
 ("asc", ["Ascending aorta"], "aorta", {"res":(6,12)}),
 ("arch", ["Aortic arch"], "aorta", {"res":(6,12)}),
 ("desc", ["Thoracic aorta"], "aorta", {"res":(6,12)}),
 ("bct", ["Brachiocephalic trunk"], "aorta", {"res":(5,10)}),
 ("lcca", ["Left common carotid artery"], "aorta", {"res":(5,10), "ztop":1.43}),
 ("lsa", ["Left subclavian artery"], "aorta", {"res":(5,10), "ztop":1.43}),
 ("pt", ["Pulmonary trunk", "Bifurcation of pulmonary trunk"], "pa", {"res":(6,12)}),
 ("lpa", ["Left pulmonary artery"], "pa", {"res":(5,10)}),
 ("rpa", ["Right pulmonary artery"], "pa", {"res":(5,10)}),
 ("lspv", ["Left superior pulmonary vein"], "pvein", {"res":(5,10)}),
 ("lipv", ["Left inferior pulmonary vein"], "pvein", {"res":(5,10)}),
 ("rspv", ["Right superior pulmonary vein"], "pvein", {"res":(5,10)}),
 ("ripv", ["Right inferior pulmonary vein"], "pvein", {"res":(5,10)}),
 ("svc", ["Superior vena cava"], "cava", {"res":(6,12)}),
 ("ivc", ["Inferior vena cava (thoracic part)"], "cava", {"res":(6,12), "zbot":1.19}),
 ("rbcv", ["Right brachiocephalic vein"], "cava", {"res":(5,10), "ztop":1.43}),
 ("lbcv", ["Left brachiocephalic vein"], "cava", {"res":(5,10), "ztop":1.43}),
 ("manub", ["Manubrium of sternum"], "chest", {}),
 ("sternum", ["Body of sternum"], "chest", {}),
 ("xiph", ["Xiphoid process"], "chest", {}),
 ("lung_rs", ["Superior lobe of right lung"], "lung", {"sub":2, "dec":0.5}),
 ("lung_rm", ["Middle lobe of right lung"], "lung", {"sub":2, "dec":0.5}),
 ("lung_ri", ["Inferior lobe of right lung"], "lung", {"sub":2, "dec":0.5}),
 ("lung_ls", ["Superior lobe of left lung"], "lung", {"sub":2, "dec":0.5}),
 ("lung_li", ["Inferior lobe of left lung"], "lung", {"sub":2, "dec":0.5}),
 ("thymus", ["Right lobe of thymus", "Left lobe of thymus"], "medi", {"dec":0.3}),
 ('trachea', ['Trachea'], 'air', {'ztop': 1.45}),
 ('rmb', ['Right main bronchus'], 'air', {'res': (4, 10)}),
 ('lmb', ['Left main bronchus'], 'air', {'res': (4, 10)}),
 ('rulb', ['Right superior lobar bronchus'], 'air', {'res': (4, 10)}),
 ('bint', ['Intermediate bronchus.r'], 'air', {'res': (4, 10)}),
 ('rmlb', ['Middle lobar bronchus.r'], 'air', {'res': (4, 10)}),
 ('rllb', ['Right inferior lobar bronchus'], 'air', {'res': (4, 10)}),
 ('lulb', ['Left superior lobar bronchus'], 'air', {'res': (4, 10)}),
 ('lllb', ['Left inferior lobar bronchus'], 'air', {'res': (4, 10)}),
 ('rb1', ['Apical segmental bronchus of right lung (BI)'], 'air', {'res': (3, 8)}),
 ('rb2', ['Posterior segmental bronchus of right lung (BII)'], 'air', {'res': (3, 8)}),
 ('rb3', ['Anterior segmental bronchus of right lung (BIII)'], 'air', {'res': (3, 8)}),
 ('rb4', ['Lateral segmental bronchus of right lung (BIV)'], 'air', {'res': (3, 8)}),
 ('rb5', ['Medial segmental bronchus of right lung (BV)'], 'air', {'res': (3, 8)}),
 ('rb6', ['Superior segmental bronchus of right lung (BVI)'], 'air', {'res': (3, 8)}),
 ('rb7', ['Medial basal segmental bronchus of right lung (BVII)'], 'air', {'res': (3, 8)}),
 ('rb8', ['Anterior basal segmental bronchus of right lung (BVIII)'], 'air', {'res': (3, 8)}),
 ('rb9', ['Lateral basal segmental bronchus of right lung (BIX)'], 'air', {'res': (3, 8)}),
 ('rb10', ['Posterior basal segmental bronchus of right lung (BX)'], 'air', {'res': (3, 8)}),
 ('lb12', ['Apicoposterior segmental bronchus of left lung (BI+BII)'], 'air', {'res': (3, 8)}),
 ('lb3', ['Anterior segmental bronchus of left lung (BIII)'], 'air', {'res': (3, 8)}),
 ('lb4', ['Superior lingular segmental bronchus of left lung (BIV)'], 'air', {'res': (3, 8)}),
 ('lb5', ['Inferior lingular segmental bronchus of left lung (BV)'], 'air', {'res': (3, 8)}),
 ('lb6', ['Superior segmental bronchus of left lung (BVI)'], 'air', {'res': (3, 8)}),
 ('lb7', ['Medial basal segmental bronchus of left lung (BVII)'], 'air', {'res': (3, 8)}),
 ('lb8', ['Anterior basal segmental bronchus of left lung (BVIII)'], 'air', {'res': (3, 8)}),
 ('lb9', ['Lateral basal segmental bronchus of left lung (BIX)'], 'air', {'res': (3, 8)}),
 ('lb10', ['Posterior basal segmental bronchus of left lung (BX)'], 'air', {'res': (3, 8)}),
 ('pra_up', ['Superior lobar artery of right lung'], 'pa2', {'res':(3,8)}),
 ('pra_mid', ['Middle lobar artery of right lung'], 'pa2', {'res':(3,8)}),
 ('pra_low', ['Inferior lobar artery of right lung'], 'pa2', {'res':(3,8)}),
 ('pra1', ['Apical segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra2', ['Posterior segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra3', ['Anterior segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra4', ['Lateral segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra5', ['Medial segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra6', ['Superior segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra7', ['Medial basal segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra8', ['Anterior basal segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra9', ['Lateral basal segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pra10', ['Posterior basal segmental artery of right lung'], 'pa2', {'res':(2,8)}),
 ('pla1', ['Apical segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla2', ['Posterior segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla3', ['Anterior segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla4', ['Superior lingular artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla5', ['Inferior lingular artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla6', ['Superior segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla7', ['Medial basal segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla8', ['Anterior basal segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla9', ['Lateral basal segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('pla10', ['Posterior basal segmental artery of left lung'], 'pa2', {'res':(2,8)}),
 ('prv1', ['Apical vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv2', ['Posterior vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv3', ['Anterior vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv4', ['Lateral vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv5', ['Medial vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv6', ['Superior vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv_sb', ['Superior basal vein of right lung'], 'pv2', {'res':(2,8)}),
 ('prv_ib', ['Inferior basal vein of right lung'], 'pv2', {'res':(2,8)}),
 ('plv12', ['Apicoposterior vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv3', ['Anterior vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv_ling', ['Lingular vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv4', ['Superior lingular vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv5', ['Inferior lingular vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv6', ['Superior vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv_sb', ['Superior basal vein of left lung'], 'pv2', {'res':(2,8)}),
 ('plv_ib', ['Inferior basal vein of left lung'], 'pv2', {'res':(2,8)}),
 ("pleura", ["Pleura"], "peri", {"dec":0.3}),
 ("eso", ["Oesophagus"], "medi", {"ztop":1.45, "zbot":1.19, "dec":0.3}),
 ("azygos", ["Azygos vein"], "medi", {"res":(4,6), "zbot":1.2}),
 ("vagus_r", ["Vagus nerve (X).r"], "medi", {"res":(2,6), "ztop":1.45, "zbot":1.19}),
 ("vagus_l", ["Vagus nerve (X).l"], "medi", {"res":(2,6), "ztop":1.45, "zbot":1.19}),
 ("diaph", ["Diaphragm"], "medi", {"dec":0.3, "zbot":1.15}),
]
ORD = ["first","second","third","fourth","fifth","sixth","seventh","eighth","ninth","tenth","eleventh","twelfth"]
for i, w in enumerate(ORD, 1):
    for sd in ("r", "l"):
        S.append((f"rib{i}_{sd}", [f"{w.capitalize()} rib.{sd}"], "chest", {"sub": 0, "dec": 0.6}))
        if i <= 10:
            S.append((f"cc{i}_{sd}", [f"Costal cartilage of {w} rib.{sd}"], "chest", {"sub": 1, "dec": 0.5}))
for i in range(1, 13):
    S.append((f"t{i}", [f"Vertebra T{i}"], "chest", {"sub": 1, "dec": 0.55}))
import ext_parts
_xs, _ = ext_parts.expand()
_att, ATT_NAMES = ext_parts.attachments([o.name for o in bpy.data.objects])
_xs += _att
EXT_IDS = {a for a, b, c, d in _xs}
S += _xs
BODY = bool(os.environ.get("BODY"))
CHUNK_OF = {}
if BODY:
    # whole body: no crop planes on the chest parts, plus every other structure in the model
    S = [(a, b, c, {k: v for k, v in d.items() if k not in ("ztop", "zbot")}) for a, b, c, d in S]
    import json as _json, body_parts
    _inv = _json.load(open(os.path.join(out, "body_inv.json")))
    _used = {n for a, b, c, d in S for n in b}
    _bp = body_parts.classify(_inv, _used)
    _bp += body_parts.attachments(_inv, _used | {n for p in _bp for n in p["names"]})
    _ids = {a for a, b, c, d in S}
    for p in _bp:
        assert p["id"] not in _ids, p["id"]
        S.append((p["id"], p["names"], p["group"], p["opts"]))
        CHUNK_OF[p["id"]] = p["chunk"]
    EXT_IDS |= set(CHUNK_OF)
    import pickle as _pk
    _pk.dump(_bp, open(os.path.join(out, "body_parts.pkl"), "wb"))
    print("body parts", len(_bp))
S = [(a,[n for n in b if n in objs],c,d) for a,b,c,d in S]
HI = bool(os.environ.get("HI"))
HI_GROUPS = {"chest", "lig", "mus_sup", "mus_wall", "mus_back", "wall", "pap", "lung", "air", "medi", "abd"}
if HI:
    # finer variant of the mesh parts for close-up viewing: less decimation, and smoothing where the low version had none
    hs = []
    for a, b, grp, d in S:
        body_hi = a in CHUNK_OF and grp.startswith(("bone_", "teeth", "joint_", "mus_", "visc_", "cns_", "sense_")) and "dec" in d
        if (grp not in HI_GROUPS and not body_hi) or "res" in d or "lines" in d or a.startswith(("np_", "att_")):
            continue
        h = dict(d)
        if body_hi:
            dd = min(1.0, d["dec"] * 2.5)
            if dd > 0.8: h.pop("dec", None)
            else: h["dec"] = dd
            hs.append((a, b, grp, h)); continue
        if grp in ("chest", "lig"):
            h["sub"] = max(1, h.get("sub", 1)); h.pop("dec", None)
        else:
            dd = min(1.0, h.get("dec", 1.0) * 2.6)
            if dd > 0.85: h.pop("dec", None)
            else: h["dec"] = dd
        hs.append((a, b, grp, h))
    S = hs
    print("HI mode:", len(S), "parts")
print("missing objects:", [a for a,b,c,d in S if not b])
for sid, names, grp, opt in S:
    for n in names:
        o = objs[n]
        if o.type == "CURVE" and "res" in opt:
            o.data.bevel_resolution, o.data.resolution_u = opt["res"]
        if o.type == "MESH":
            for m in o.modifiers:
                if m.type == "SUBSURF": m.show_viewport = True; m.levels = opt.get("sub", 1)
        if "dec" in opt:
            m = o.modifiers.new("dec", "DECIMATE"); m.ratio = opt["dec"]
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
res = []
LINES = {}
for sid, names, grp, opt in S:
    if not names: continue
    if os.environ.get("ZDEBUG"): print("  >", sid, flush=True)
    V = []; F = []
    closed = True
    for n in names:
        o = objs[n]; e = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e)
        bm = bmesh.new(); bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bm.transform(o.matrix_world)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        if "ztop" in opt:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0,0,opt["ztop"]), plane_no=(0,0,1), clear_outer=True)
        if "zbot" in opt:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0,0,opt["zbot"]), plane_no=(0,0,-1), clear_outer=True)
        if opt.get("lines"):
            LINES.setdefault(sid, []).extend([(tuple(ed.verts[0].co), tuple(ed.verts[1].co)) for ed in bm.edges])
            bm.free(); continue
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.ensure_lookup_table(); bm.verts.index_update()
        if any(len(ed.link_faces) != 2 for ed in bm.edges): closed = False
        base = len(V)
        V += [tuple(v.co) for v in bm.verts]
        F += [tuple(base + v.index for v in f.verts) for f in bm.faces]
        bm.free()
    if not V:
        if sid in LINES:
            res.append(dict(id=sid, src=names, group=grp, V=[], F=[], closed=True, vol=0.0, lines=LINES[sid]))
        continue
    V = np.array(V, dtype=np.float64); F = np.array(F, dtype=np.int64).reshape(-1, 3)
    cc = V.mean(0)
    A, B, Cc = V[F[:, 0]] - cc, V[F[:, 1]] - cc, V[F[:, 2]] - cc
    vol = float(np.einsum("ij,ij->i", A, np.cross(B, Cc)).sum() / 6)
    if (grp in ("chest","lung") or sid in EXT_IDS) and vol < 0 and (closed or sid not in CHUNK_OF):
        F = F[:, [0, 2, 1]]; vol = -vol
    res.append(dict(id=sid, src=names, group=grp, V=V, F=F, closed=closed, vol=vol))
    mn = V.min(0); mx = V.max(0)
    if sid in EXT_IDS and len(V) > 6000: print(f"  ext {sid:10s} v={len(V):6d} t={len(F):6d}")
    if grp in ("wall","lung","air"): print(f"{sid:10s} v={len(V):6d} t={len(F):6d} closed={closed} vol_ml={vol*1e6:8.2f} bbox=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f})-({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f})")
# centre on the four chambers
if HI:
    c = np.load(os.path.join(out, "centre.npy"))        # same frame as the low-resolution export
else:
    cv = np.vstack([r["V"] for r in res if r["group"]=="wall"])
    c = (cv.min(0) + cv.max(0)) / 2
    np.save(os.path.join(out, "centre.npy"), c)
parts = []
def _t(V):
    V = np.asarray(V, float).reshape(-1, 3) - c
    return np.stack([V[:,0]*1000, V[:,2]*1000, -V[:,1]*1000], 1)
for r in res:
    if r.get("lines"):
        E = np.array(r["lines"], float)
        parts.append(dict(id=r["id"], group=r["group"], src=r["src"], V=np.zeros((0, 3)), F=np.zeros((0, 3), dtype=np.int64), chunk="zx",
                          lines=np.stack([_t(E[:, 0]), _t(E[:, 1])], 1), closed=True))
        continue
    parts.append(dict(id=r["id"], group=r["group"], src=r["src"], V=_t(r["V"]), F=np.array(r["F"], dtype=np.int64), chunk=CHUNK_OF.get(r["id"], "zx" if r["id"] in EXT_IDS else "z"), closed=r["closed"]))
# ---- data landmarks (Z-Anatomy label anchors)
LM_TARGETS = {"Right atrium","Right ventricle","Left atrium","Left ventricle","Superior lobe of right lung","Middle lobe of right lung","Inferior lobe of right lung",
  "Superior lobe of left lung","Inferior lobe of left lung","Manubrium of sternum","Body of sternum","Sixth rib.r","Vertebra T8"}
SKIP = {"Manubrium of sternum.j","Thymus.j","Xiphoid process.j","Lobe of lung.j","Right surface of heart.j","Left surface of heart.j","Inferior border of heart.j","Rib.j","Thoracic vertebra.j"}
lms = []
bvh_cache = {}
dg = bpy.context.evaluated_depsgraph_get()
for o in objs:
    if o.type != "MESH" or not o.name.endswith(".j") or o.name in SKIP:
        continue
    tg = [m.object for m in o.modifiers if m.type == "HOOK" and m.object]
    if not tg or tg[0].name not in LM_TARGETS:
        continue
    t = tg[0]
    if t.name not in bvh_cache:
        te = t.evaluated_get(dg); tm = te.to_mesh()
        bvh_cache[t.name] = BVHTree.FromPolygons([tuple(t.matrix_world @ v.co) for v in tm.vertices], [tuple(pp.vertices) for pp in tm.polygons])
        te.to_mesh_clear()
    e = o.evaluated_get(dg); me = e.to_mesh()
    best = None
    for v in me.vertices:
        w = o.matrix_world @ v.co
        loc, nrm, _, dist = bvh_cache[t.name].find_nearest(w)
        if loc is not None and (best is None or dist < best[2]):
            best = (loc, nrm, dist)
    e.to_mesh_clear()
    if best is None:
        continue
    loc, nrm, dist = best
    q = np.array(loc) - c
    n = np.array(nrm)
    lms.append(dict(id="lm:" + o.name[:-2], p=[round(float(x), 2) for x in (q[0]*1000, q[2]*1000, -q[1]*1000)], n=[round(float(x), 3) for x in (n[0], n[2], -n[1])], src="data", d=round(dist*1000, 1), on=t.name))
print("landmarks", len(lms))
for l in sorted(lms, key=lambda l: l["id"]):
    print(f"  {l['id']:58s} on {l['on']:28s} gap {l['d']:5.1f} mm  p={l['p']}")
import pickle
if HI:
    pickle.dump(dict(parts=parts), open(os.path.join(out, "body_cache_hi.pkl" if BODY else "z_cache_hi.pkl"), "wb"))
    print("cached hi", len(parts), "parts", sum(len(p["V"]) for p in parts), "verts"); sys.exit(0)
pickle.dump(dict(parts=parts, lms=lms, att_names=ATT_NAMES), open(os.path.join(out, "body_cache.pkl" if BODY else "z_cache.pkl"), "wb"))
print("cached", len(parts), "parts")
