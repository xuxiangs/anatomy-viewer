import sys, os, bpy, bmesh, json, struct, base64, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common_out import finalize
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
 ("cc_r", ["Costal cartilage of first rib.r", "Costal cartilage of second rib.r", "Costal cartilage of third rib.r", "Costal cartilage of fourth rib.r", "Costal cartilage of fifth rib.r", "Costal cartilage of sixth rib.r", "Costal cartilage of seventh rib.r"], "chest", {"dec":0.15}),
 ("cc_l", ["Costal cartilage of first rib.l", "Costal cartilage of second rib.l", "Costal cartilage of third rib.l", "Costal cartilage of fourth rib.l", "Costal cartilage of fifth rib.l", "Costal cartilage of sixth rib.l", "Costal cartilage of seventh rib.l"], "chest", {"dec":0.15}),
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
 ("eso", ["Oesophagus"], "medi", {"ztop":1.45, "zbot":1.19, "dec":0.3}),
 ("azygos", ["Azygos vein"], "medi", {"res":(4,6), "zbot":1.2}),
 ("vagus_r", ["Vagus nerve (X).r"], "medi", {"res":(2,6), "ztop":1.45, "zbot":1.19}),
 ("vagus_l", ["Vagus nerve (X).l"], "medi", {"res":(2,6), "ztop":1.45, "zbot":1.19}),
 ("diaph", ["Diaphragm"], "medi", {"dec":0.3, "zbot":1.15}),
]
S = [(a,[n for n in b if n in objs],c,d) for a,b,c,d in S]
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
for sid, names, grp, opt in S:
    if not names: continue
    V = []; F = []
    closed = True
    for n in names:
        o = objs[n]; e = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e)
        bm = bmesh.new(); bm.from_mesh(me)
        bm.transform(o.matrix_world)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        if "ztop" in opt:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0,0,opt["ztop"]), plane_no=(0,0,1), clear_outer=True)
        if "zbot" in opt:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0,0,opt["zbot"]), plane_no=(0,0,-1), clear_outer=True)
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.ensure_lookup_table(); bm.verts.index_update()
        if any(len(ed.link_faces) != 2 for ed in bm.edges): closed = False
        base = len(V)
        V += [tuple(v.co) for v in bm.verts]
        F += [tuple(base + v.index for v in f.verts) for f in bm.faces]
        bm.free()
    cc = Vector([sum(v[i] for v in V)/len(V) for i in range(3)])
    vol = sum((Vector(V[a])-cc).dot((Vector(V[b])-cc).cross(Vector(V[c])-cc)) / 6 for a,b,c in F)
    if grp in ("chest","lung") and vol < 0:
        F = [(a,c,b) for a,b,c in F]; vol = -vol
    res.append(dict(id=sid, src=names, group=grp, V=V, F=F, closed=closed, vol=vol))
    mn=[min(v[i] for v in V) for i in range(3)]; mx=[max(v[i] for v in V) for i in range(3)]
    if grp in ("wall","lung","air"): print(f"{sid:10s} v={len(V):6d} t={len(F):6d} closed={closed} vol_ml={vol*1e6:8.2f} bbox=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f})-({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f})")
# centre on the four chambers
cv = [v for r in res if r["group"]=="wall" for v in r["V"]]
c = np.array([ (min(v[i] for v in cv)+max(v[i] for v in cv))/2 for i in range(3)])
parts = []
for r in res:
    V = np.array(r["V"]) - c
    T = np.stack([V[:,0]*1000, V[:,2]*1000, -V[:,1]*1000], 1)
    parts.append(dict(id=r["id"], group=r["group"], src=r["src"], V=T, F=np.array(r["F"], dtype=np.int64)))
finalize(parts, out, "z")
