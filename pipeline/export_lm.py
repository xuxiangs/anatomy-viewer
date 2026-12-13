"""All Z-Anatomy label anchors (.j objects hooked to a structure) -> landmark pins in three.js mm coordinates."""
import sys, os, json, pickle
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
src, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
c = np.load(os.path.join(out, "centre.npy"))
C = pickle.load(open(os.path.join(out, "body_cache.pkl"), "rb"))
host = {}
for p in C["parts"]:
    for n in p["src"]:
        host.setdefault(n, p["id"])
dg = bpy.context.evaluated_depsgraph_get()
bvh = {}
res = []
for o in bpy.data.objects:
    if o.type != "MESH" or not o.name.endswith(".j"):
        continue
    tg = [m.object for m in o.modifiers if m.type == "HOOK" and m.object]
    if not tg or tg[0].name not in host:
        continue
    t = tg[0]
    if t.name not in bvh:
        te = t.evaluated_get(dg); tm = te.to_mesh()
        bvh[t.name] = BVHTree.FromPolygons([tuple(t.matrix_world @ v.co) for v in tm.vertices], [tuple(pp.vertices) for pp in tm.polygons])
        te.to_mesh_clear()
    e = o.evaluated_get(dg); me = e.to_mesh()
    best = None
    for v in me.vertices:
        w = o.matrix_world @ v.co
        loc, nrm, _, dist = bvh[t.name].find_nearest(w)
        if loc is not None and (best is None or dist < best[2]):
            best = (loc, nrm, dist)
    e.to_mesh_clear()
    if best is None:
        continue
    loc, nrm, dist = best
    q = np.array(loc) - c; n = np.array(nrm)
    res.append(dict(id="lm:" + o.name[:-2], p=[round(float(x), 2) for x in (q[0] * 1000, q[2] * 1000, -q[1] * 1000)],
                    n=[round(float(x), 3) for x in (n[0], n[2], -n[1])], src="data", host=host[t.name], on=t.name, d=round(dist * 1000, 1)))
json.dump(res, open(os.path.join(out, "lm_body.json"), "w"), ensure_ascii=False)
print("landmarks", len(res))
