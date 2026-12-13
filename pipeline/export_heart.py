import sys, bpy, bmesh, json, struct, base64, math
from mathutils import Vector
src, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
objs = bpy.data.objects
unnamed = [o.name for o in objs if o.parent and o.parent.name == "Coronary sinus" and set(o.name) == {"?"}]
U = unnamed[0] if unnamed else None
# id, [source objects], group, opts
S = [
 ("ra", ["Right atrium"], "wall", {}),
 ("rv", ["Right ventricle"], "wall", {}),
 ("la", ["Left atrium"], "wall", {}),
 ("lv", ["Left ventricle"], "wall", {}),
 ("pm_rv_ant", ["Anterior papillary muscle of right ventricle"], "pap", {}),
 ("pm_rv_inf", ["Inferior papillary muscle of right ventricle"], "pap", {}),
 ("pm_rv_sep", ["Septal papillary muscle of right ventricle"], "pap", {}),
 ("pm_lv_inf", ["Inferior papillary muscle of left ventricle"], "pap", {}),
 ("tv_inf", ["Inferior leaflet of right atrioventricular valve"], "valve", {"dec":0.45}),
 ("tv_sep", ["Septal leaflet of right atrioventricular valve"], "valve", {"dec":0.45}),
 ("mv_post", ["Posterior leaflet of left atrioventricular valve"], "valve", {"dec":0.45}),
 ("av_l", ["Left coronary leaflet"], "valve", {}),
 ("av_r", ["Right coronary leaflet"], "valve", {}),
 ("av_n", ["Non-coronary leaflet"], "valve", {}),
 ("pv_ant", ["Anterior semilunar leaflet of pulmonary valve"], "valve", {"dec":0.6}),
 ("pv_l", ["Left semilunar leaflet of pulmonary valve"], "valve", {"dec":0.6}),
 ("pv_r", ["Right semilunar leaflet of pulmonary valve"], "valve", {"dec":0.6}),
 ("lca", ["Left coronary artery"], "cor", {"res":(2,8)}),
 ("lad", ["Anterior interventricular artery"], "cor", {"res":(2,6)}),
 ("septal", ["Septal branches of anterior interventricular artery"], "cor", {"res":(1,6)}),
 ("lcx", ["Circumflex artery of heart"], "cor", {"res":(2,6)}),
 ("rca", ["Right coronary artery"], "cor", {"res":(2,6)}),
 ("rpl", ["Right inferolateral branch of right coronary artery"], "cor", {"res":(2,6)}),
 ("cs", ["Coronary sinus"], "cvein", {"res":(3,8)}),
 ("gcv", ["Great cardiac vein"], "cvein", {"res":(2,6)}),
 ("mcv", ["Middle cardiac vein"], "cvein", {"res":(2,6)}),
 ("pvlv", ["Inferior vein of left ventricle", "Inferior vein of left ventricle (//Posterior '')"], "cvein", {"res":(2,6)}),
 ("scv", [U] if U else [], "cvein", {"res":(2,6)}),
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
 ("lung_rs", ["Superior lobe of right lung"], "lung", {}),
 ("lung_rm", ["Middle lobe of right lung"], "lung", {}),
 ("lung_ri", ["Inferior lobe of right lung"], "lung", {}),
 ("lung_ls", ["Superior lobe of left lung"], "lung", {}),
 ("lung_li", ["Inferior lobe of left lung"], "lung", {}),
 ("thymus", ["Right lobe of thymus", "Left lobe of thymus"], "medi", {"dec":0.3}),
 ("trachea", ["Trachea"], "medi", {"ztop":1.45}),
 ("bron_r", ["Right main bronchus", "Right superior lobar bronchus", "Intermediate bronchus.r", "Middle lobar bronchus.r", "Right inferior lobar bronchus"], "medi", {"res":(4,8)}),
 ("bron_l", ["Left main bronchus", "Left superior lobar bronchus", "Left inferior lobar bronchus"], "medi", {"res":(4,8)}),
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
                if m.type == "SUBSURF": m.show_viewport = True; m.levels = 1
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
    if grp in ("chest","lung","medi") or sid in ("rbcv","lbcv"): print(f"{sid:10s} v={len(V):6d} t={len(F):6d} closed={closed} vol_ml={vol*1e6:8.2f} bbox=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f})-({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f})")
# centre on the four chambers
cv = [v for r in res if r["group"]=="wall" for v in r["V"]]
c = [ (min(v[i] for v in cv)+max(v[i] for v in cv))/2 for i in range(3)]
def tf(v):  # blender (x left, -y anterior, z up) metres -> three (x left, y up, z anterior) mm
    return ((v[0]-c[0])*1000, (v[2]-c[2])*1000, -(v[1]-c[1])*1000)
allv = [tf(v) for r in res for v in r["V"]]
mn = [min(v[i] for v in allv) for i in range(3)]; mx = [max(v[i] for v in allv) for i in range(3)]
ext = max(mx[i]-mn[i] for i in range(3))
blob = bytearray(); man = []
for r in res:
    tv = [tf(v) for v in r["V"]]
    q = []
    for v in tv:
        for i in range(3): q.append(round((v[i]-mn[i])/ext*65535))
    while len(blob) % 4: blob.append(0)
    vo = len(blob); blob += struct.pack(f"<{len(q)}H", *q)
    while len(blob) % 4: blob.append(0)
    io = len(blob)
    idx = [i for f in r["F"] for i in f]
    big = len(tv) > 65535
    blob += struct.pack(f"<{len(idx)}{'I' if big else 'H'}", *idx)
    man.append(dict(id=r["id"], group=r["group"], src=r["src"], nv=len(tv), ni=len(idx), vo=vo, io=io, big=big, closed=r["closed"]))
json.dump(dict(min=mn, ext=ext, parts=man), open(out+"/z.manifest.json","w"), ensure_ascii=False)
open(out+"/z.bin","wb").write(blob)
print("total verts", sum(m["nv"] for m in man), "tris", sum(m["ni"] for m in man)//3, "bytes", len(blob), "extent mm", ext, "min", mn, "max", mx)
print("unnamed vein object:", repr(U))
