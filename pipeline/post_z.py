"""Second stage for specimen 1: valves, schematic structures, calculated pins, output."""
import sys, os, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from common_out import finalize, annotate, lv_axis
import schematic, valves

out = sys.argv[1]
BODY = bool(os.environ.get("BODY"))
C = pickle.load(open(os.path.join(out, "body_cache.pkl" if BODY else "z_cache.pkl"), "rb"))
parts, lms = C["parts"], C["lms"]
bparts = [p for p in parts if p.get("chunk", "z") not in ("z", "zx")]
xparts = [p for p in parts if p.get("chunk") == "zx"]
parts = [p for p in parts if p.get("chunk", "z") == "z"]
annotate(parts)
axis, _, _ = lv_axis(parts)
vparts, vinfo = valves.build(parts, axis)
parts += vparts
extra_parts, calc_pins = schematic.build(parts, axis, vinfo)


def bpy_decimate(V, F, target):
    me = bpy.data.meshes.new("dec"); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    ob = bpy.data.objects.new("dec", me); bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE"); m.ratio = min(1.0, target / len(F))
    bpy.context.view_layer.update()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new(); bm.from_mesh(me2); bmesh.ops.triangulate(bm, faces=bm.faces); bm.verts.ensure_lookup_table(); bm.verts.index_update()
    V2 = np.array([tuple(v.co) for v in bm.verts]); F2 = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int64)
    bm.free(); bpy.data.objects.remove(ob)
    return V2, F2


for p in extra_parts:
    if p["id"] == "peri":
        p["V"], p["F"] = bpy_decimate(p["V"], p["F"], 26000)
        print("  pericardium decimated to", len(p["F"]), "tris")
parts += extra_parts

# thoracic vertebra (T8) and rib calculated pins
P = {p["id"]: p for p in parts}
def cpin(pid, x, n):
    n = np.asarray(n, float); n = n / (np.linalg.norm(n) + 1e-9)
    calc_pins.append(dict(id=pid, p=[round(float(t), 2) for t in x], n=[round(float(t), 3) for t in n], src="calc"))
if "t8" in P:
    T = P["t8"]["V"]
    c = T.mean(0)
    cpin("v_spin", T[np.argmin(T[:, 2] + 0.3 * T[:, 1])], [0, -0.3, -1])
    for sd, sx in (("r", -1), ("l", 1)):
        i = np.argmax(sx * T[:, 0] - 0.2 * np.abs(T[:, 1] - c[1]))
        cpin("v_trans_" + sd, T[i], [sx, 0, -0.3])
    body = T[T[:, 2] > np.percentile(T[:, 2], 80)]
    cpin("v_body", body[np.argmax(body[:, 2])], [0, 0, 1])
for l in lms:
    l.pop("d", None); l.pop("on", None)
Z_PINS = lms + calc_pins
if not BODY:
    finalize(parts, out, "z", extra={"pins": Z_PINS})
import ext_schematic, ext_schematic2
info = {}
xnew, xpins = ext_schematic.build(parts, xparts, info)
xparts += xnew
# reference lines: edges -> tubes
for p in xparts:
    if p.get("lines") is not None:
        p["V"], p["F"] = ext_schematic2.line_tubes(p["lines"])
xparts = [p for p in xparts if len(p["F"])]
mid_x = float(np.median(np.vstack([p["V"] for p in parts if p["id"] in ("sternum", "manub")])[:, 0]))
print("  attachment pieces moved to the side they lie on:", ext_schematic2.fix_attachment_sides(xparts, mid_x))
keep, drop = ext_schematic2.keep_attachments(parts + xparts + bparts)
xparts = [p for p in xparts if p["group"] != "attach" or p["id"] in keep]
nb = len(bparts)
bparts = [p for p in bparts if not p["group"].startswith("att_") or p["id"] in keep]
print(f"  attachments kept {len(keep)}, dropped {len(drop)} (not on a bone in the model); body pieces dropped {nb - len(bparts)}")
xparts += ext_schematic2.build(parts, xparts, info)
for p in xparts:
    p.pop("lines", None)
if BODY:
    # the skeleton of the chest joins the whole-body skeleton chunk (loaded first)
    moved = [p for p in parts + xparts if p["group"] == "chest"]
    print("  chest bones moved to b0:", len(moved))
    for p in moved:
        p["chunk"] = "b0"
    zparts = [p for p in parts if p["group"] != "chest"]
    _zpins = Z_PINS
    finalize(zparts, out, "z", extra={"pins": _zpins})
    bparts += moved
    xparts = [p for p in xparts if p["group"] != "chest"]
finalize(xparts, out, "zx", extra={"pins": xpins})
if BODY:
    keys = sorted({p["chunk"] for p in bparts})
    for k in keys:
        ps = [p for p in bparts if p["chunk"] == k]
        for p in ps:
            p.pop("lines", None)
        finalize(ps, out, k)
