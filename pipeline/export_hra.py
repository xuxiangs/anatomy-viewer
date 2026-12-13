import sys, bpy, bmesh, json, struct, re
from mathutils import Vector
out, key = sys.argv[1], sys.argv[2]
glbs = sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
for g in glbs:
    bpy.ops.import_scene.gltf(filepath=g)
MAP = [  # regex on node name (prefix stripped) -> id, group, max tris
 (r"^left_cardiac_atrium$", "la", "wall", 26000), (r"^right_cardiac_atrium$", "ra", "wall", 26000),
 (r"^(heart_)?left_ventricle$", "lv", "wall", 22000), (r"^(heart_)?right_ventricle$", "rv", "wall", 24000),
 (r"^interventricular_septum$", "ivs", "wall", 14000),
 (r"^mitral_valve$", "mv", "valve", 6500), (r"^tricuspid_valve$", "tv", "valve", 9000), (r"^aortic_valve$", "av", "valve", 4200), (r"^pulmonary_valve$", "pv", "valve", 5000),
 (r"^papillary_muscle_of_heart_ant(erior)?$", "pm_rv_ant", "pap", 1500), (r"^papillary_muscle_of_heart_(antlat|anterolateral)$", "pm_lv_al", "pap", 2000),
 (r"^papillary_muscle_of_heart_med(ial)?$", "pm_rv_sep", "pap", 800), (r"^papillary_muscle_of_heart_pos(terior)?$", "pm_rv_inf", "pap", 800),
 (r"^papillary_muscle_of_heart_(posmed|posteromedial)$", "pm_lv_pm", "pap", 2000),
 (r"^aortic_arch$", "arch", "aorta", 3500), (r"^ascending_aorta$", "asc", "aorta", 3000), (r"^descending_aorta_[ab]$", "desc", "aorta", 3500),
 (r"^brachiocephalic_artery_[ab]$", "bct", "aorta", 1500), (r"^left_common_carotid_artery_[ab]$", "lcca", "aorta", 1200), (r"^left_subclavian_artery_[ab]$", "lsa", "aorta", 1200),
 (r"^pulmonary_trunk$", "pt", "pa", 3000), (r"^pulmonary_artery_L$", "lpa", "pa", 3000), (r"^pulmonary_artery_R$", "rpa", "pa", 3000),
 (r"^pulmonary_vein_L_sup$", "lspv", "pvein", 1800), (r"^pulmonary_vein_L_inf$", "lipv", "pvein", 1800), (r"^pulmonary_vein_R_sup$", "rspv", "pvein", 1800), (r"^pulmonary_vein_R_inf$", "ripv", "pvein", 1800),
 (r"^superior_vena_cava$", "svc", "cava", 3000), (r"^inferior_vena_cava_[ab]$", "ivc", "cava", 3000),
 (r"^brachiocephalic_vein_L$", "lbcv", "cava", 2500), (r"^brachiocephalic_vein_R$", "rbcv", "cava", 2000),
 (r"^left_coronary_artery$", "lca", "cor", 700), (r"^left_anterior_descending_artery$", "lad", "cor", 4000), (r"^left_circumflex_artery$", "lcx", "cor", 2500),
 (r"^diagonal_branch_of_left_anterior_descending_artery$", "diag", "cor", 1800), (r"^diagonal_branch_of_anterior_descending_branch_of_left_coronary_artery$", "diag2", "cor", 1500),
 (r"^left_marginal_branch$", "lmb", "cor", 1500), (r"^left_posterior_descending_branch_of_circumflex_branch_of_left_coronary_artery$", "pda", "cor", 2500),
 (r"^right_posterior_descending_artery$", "pda", "cor", 3000), (r"^posterior_left_ventricular_branch$", "plv", "cor", 1800),
 (r"^right_coronary_artery$", "rca", "cor", 5000), (r"^right_marginal_artery$", "rmb", "cor", 1800),
 (r"^coronary_sinus$", "cs", "cvein", 3000), (r"^great_cardiac_vein$", "gcv", "cvein", 4000), (r"^middle_cardiac_vein$", "mcv", "cvein", 3000),
 (r"^oblique_vein_of_left_atrium$", "ovla", "cvein", 900), (r"^left_marginal_vein$", "lmv", "cvein", 2500), (r"^posterior_vein_of_left_ventricle$", "pvlv", "cvein", 3000),
 (r"^anterior_cardiac_vein$", "acv", "cvein", 2500), (r"^small_cardiac_vein$", "scv", "cvein", 3000),
]
ORDER = [m[1] for m in MAP]
found = {}
unmatched = []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    nm = re.sub(r"^VH_[FM]_", "", o.name)
    for rx, sid, grp, lim in MAP:
        if re.match(rx, nm):
            found.setdefault(sid, dict(id=sid, group=grp, lim=lim, objs=[]))["objs"].append(o); break
    else: unmatched.append(o.name)
print("unmatched:", unmatched)
dg = bpy.context.evaluated_depsgraph_get()
# heart z-range (blender z = up)
zs = [ (o.matrix_world @ v.co).z for sid in ("la","ra","lv","rv") for o in found[sid]["objs"] for v in o.data.vertices]
ztop, zbot = max(zs) + 0.075, min(zs) - 0.05
res = []
for sid in dict.fromkeys(ORDER):
    if sid not in found: continue
    f = found[sid]; V=[]; F=[]
    for o in f["objs"]:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        g = bm.verts[:]+bm.edges[:]+bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0,0,ztop), plane_no=(0,0,1), clear_outer=True)
        g = bm.verts[:]+bm.edges[:]+bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0,0,zbot), plane_no=(0,0,-1), clear_outer=True)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        n = len(bm.faces)
        if n > f["lim"] / len(f["objs"]):
            me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); ob = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(ob)
            m = ob.modifiers.new("d","DECIMATE"); m.ratio = (f["lim"]/len(f["objs"])) / n
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bm.free(); bm = bmesh.new(); bm.from_mesh(me2)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bpy.data.objects.remove(ob)
        loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.verts.ensure_lookup_table(); bm.verts.index_update()
        base = len(V); V += [tuple(v.co) for v in bm.verts]; F += [tuple(base+v.index for v in fc.verts) for fc in bm.faces]
        bm.free()
    if not F: continue
    c = [sum(v[i] for v in V)/len(V) for i in range(3)]
    vol = sum((Vector(V[a])-Vector(c)).dot((Vector(V[b])-Vector(c)).cross(Vector(V[d])-Vector(c)))/6 for a,b,d in F)
    res.append(dict(id=sid, group=f["group"], src=[o.name for o in f["objs"]], V=V, F=F))
    mn=[min(v[i] for v in V) for i in range(3)]; mx=[max(v[i] for v in V) for i in range(3)]
    print(f"{sid:10s} v={len(V):6d} t={len(F):6d} vol_ml={vol*1e6:8.2f} bbox=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f})-({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f}) {[o.name for o in f['objs']]}")
cv = [v for r in res if r["id"] in ("la","ra","lv","rv") for v in r["V"]]
c = [(min(v[i] for v in cv)+max(v[i] for v in cv))/2 for i in range(3)]
def tf(v): return ((v[0]-c[0])*1000, (v[2]-c[2])*1000, -(v[1]-c[1])*1000)
allv = [tf(v) for r in res for v in r["V"]]
mn = [min(v[i] for v in allv) for i in range(3)]; mx = [max(v[i] for v in allv) for i in range(3)]
ext = max(mx[i]-mn[i] for i in range(3))
blob = bytearray(); man = []
for r in res:
    q = []
    for v in r["V"]:
        t = tf(v)
        for i in range(3): q.append(round((t[i]-mn[i])/ext*65535))
    while len(blob) % 4: blob.append(0)
    vo = len(blob); blob += struct.pack(f"<{len(q)}H", *q)
    while len(blob) % 4: blob.append(0)
    io = len(blob); idx = [i for f in r["F"] for i in f]; big = len(r["V"]) > 65535
    blob += struct.pack(f"<{len(idx)}{'I' if big else 'H'}", *idx)
    man.append(dict(id=r["id"], group=r["group"], src=r["src"], nv=len(r["V"]), ni=len(idx), vo=vo, io=io, big=big))
json.dump(dict(min=mn, ext=ext, parts=man), open(f"{out}/{key}.manifest.json","w"), ensure_ascii=False)
open(f"{out}/{key}.bin","wb").write(blob)
print("total verts", sum(m["nv"] for m in man), "tris", sum(m["ni"] for m in man)//3, "bytes", len(blob), "min", [round(x) for x in mn], "max", [round(x) for x in mx])
