"""Shared output stage for the heart exporters (runs inside Blender's Python).

Input: list of parts dict(id, group, src, V (N,3) in three.js mm coords, F (M,3) int).
Adds per-vertex attributes for heart walls (outer surface flag, epicardial fat weight),
the left-ventricular long axis, then quantises everything into one binary + manifest.
"""
import json, struct
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

WALLS = ("ra", "rv", "la", "lv", "ivs")


def vnormals(V, F):
    n = np.zeros_like(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, F[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True)
    l[l == 0] = 1
    return n / l


def smooth(x, F, it):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    cnt = np.zeros(len(x))
    np.add.at(cnt, e[:, 0], 1)
    np.add.at(cnt, e[:, 1], 1)
    cnt[cnt == 0] = 1
    for _ in range(it):
        s = np.zeros(len(x))
        np.add.at(s, e[:, 0], x[e[:, 1]])
        np.add.at(s, e[:, 1], x[e[:, 0]])
        x = 0.5 * x + 0.5 * s / cnt
    return x


def outer_flags(V, F, name):
    """1 = epicardial (outside) surface, 0 = endocardial (cavity) surface."""
    N = vnormals(V, F)
    bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
    out = np.ones(len(V))
    for i in range(len(V)):
        o = V[i] + N[i] * 0.25
        if bvh.ray_cast(o.tolist(), N[i].tolist(), 250.0)[0] is not None:
            out[i] = 0.0
    c = V.mean(0)
    r = np.linalg.norm(V - c, axis=1)
    ro, ri = r[out > 0.5].mean(), r[out < 0.5].mean()
    flipped = ro < ri
    if flipped:
        out = 1 - out
    print(f"  {name}: outer fraction {out.mean():.2f}  mean radius outer {max(ro, ri):.1f} inner {min(ro, ri):.1f}{'  (flipped)' if flipped else ''}")
    return smooth(out, F, 4)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def annotate(parts, fat_r=(1.5, 8.5)):
    vessel = [p["V"] for p in parts if p["group"] in ("cor", "cvein")]
    kd = None
    if vessel:
        vv = np.concatenate(vessel)
        kd = KDTree(len(vv))
        for i, v in enumerate(vv):
            kd.insert(v.tolist(), i)
        kd.balance()
    for p in parts:
        if p["id"] not in WALLS or "outer" in p:
            continue
        V, F = p["V"], p["F"]
        if p["id"] == "ivs":
            p["outer"] = np.zeros(len(V))
        else:
            p["outer"] = outer_flags(V, F, p["id"])
        if kd is not None and p["id"] != "ivs":
            d = np.array([kd.find(v.tolist())[2] for v in V])
            p["fat"] = (1 - smoothstep(fat_r[0], fat_r[1], d)) * np.clip(p["outer"] * 1.5 - 0.25, 0, 1)
        else:
            p["fat"] = np.zeros(len(V))


def lv_axis(parts):
    lv = next(p["V"] for p in parts if p["id"] == "lv")
    c = lv.mean(0)
    w, vec = np.linalg.eigh(np.cov((lv - c).T))
    e = vec[:, np.argmax(w)]
    if e @ np.array([1.0, -1.0, 1.0]) < 0:
        e = -e
    return e, c, float(np.abs((lv - c) @ e).max())


DIRS = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)


def anchors(V, F):
    N = vnormals(V, F)
    c = V.mean(0)
    out = []
    for d in DIRS:
        i = int(np.argmax((V - c) @ d + 4.0 * (N @ d)))
        out.append([round(float(x), 1) for x in V[i]] + [round(float(x), 2) for x in N[i]])
    return out


def finalize(parts, out_dir, key, extra=None):
    if any(p["id"] == "lv" for p in parts):
        annotate(parts)
        # left-ventricular long axis (towards the apex: left, down, anterior)
        e, c, half = lv_axis(parts)
    else:
        e, c, half = np.zeros(3), np.zeros(3), 0.0
    allv = np.concatenate([p["V"] for p in parts])
    mn = allv.min(0)
    ext = float((allv.max(0) - mn).max())
    blob = bytearray()
    man = []

    def pad():
        while len(blob) % 4:
            blob.append(0)

    for p in parts:
        V, F = p["V"], p["F"]
        q = np.round((V - mn) / ext * 65535).astype("<u2")
        pad()
        vo = len(blob)
        blob += q.tobytes()
        pad()
        io = len(blob)
        big = len(V) > 65535
        blob += F.astype("<u4" if big else "<u2").tobytes()
        m = dict(id=p["id"], group=p["group"], src=p["src"], nv=int(len(V)), ni=int(F.size), vo=vo, io=io, big=big, la=anchors(V, F))
        if list(p["src"]) == ["schematic"]:
            m["sch"] = 1
        if "outer" in p:
            pad()
            m["ao"] = len(blob)
            blob += np.round(np.clip(p["outer"], 0, 1) * 255).astype("u1").tobytes()
            pad()
            m["af"] = len(blob)
            blob += np.round(np.clip(p["fat"], 0, 1) * 255).astype("u1").tobytes()
        man.append(m)
    manifest = dict(min=[float(x) for x in mn], ext=ext, axis=[round(float(x), 4) for x in e],
                    lvc=[round(float(x), 2) for x in c], lvr=round(half, 1), parts=man)
    if extra:
        manifest.update(extra)
    json.dump(manifest, open(f"{out_dir}/{key}.manifest.json", "w"), ensure_ascii=False)
    open(f"{out_dir}/{key}.bin", "wb").write(blob)
    print(f"{key}: parts {len(man)} verts {sum(m['nv'] for m in man)} tris {sum(m['ni'] for m in man)//3} bytes {len(blob)} axis {manifest['axis']} lvr {half:.1f}")
