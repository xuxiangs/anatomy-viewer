"""Schematic structures the dataset lacks: phrenic nerves, recurrent laryngeal nerves and the thoracic duct.
Paths follow textbook courses and are anchored on the specimen's own vessels, muscles, pericardium and viscera."""
import numpy as np
from scipy.spatial import cKDTree
from schematic import tube


def _p(parts, xparts):
    return {p["id"]: p["V"] for p in parts + xparts}


def slab(V, y, h=3.0):
    S = V[np.abs(V[:, 1] - y) < h]
    while len(S) < 4 and h < 30:
        h *= 1.6
        S = V[np.abs(V[:, 1] - y) < h]
    return S


def closest_pair(A, B):
    d, j = cKDTree(B).query(A)
    i = int(np.argmin(d))
    return A[i], B[j[i]], float(d[i])


def phrenic(P, side):
    sx = -1.0 if side == "r" else 1.0
    S = P[f"scala_{side}"]
    y0, y1 = S[:, 1].max(), S[:, 1].min()
    pts = []
    for t in (0.05, 0.4, 0.8):
        q = slab(S, y0 - t * (y0 - y1), 3)
        v = q[np.argmax(q[:, 2] - 0.3 * sx * q[:, 0])]
        pts.append(v + np.array([0, 0, 1.6]))
    # between subclavian artery (behind) and vein (in front)
    art = P["rsa"] if side == "r" else P["lsa"]
    vein = P["rsv"] if side == "r" else P["lsv"]
    a, v, _ = closest_pair(art, vein)
    pts.append(0.5 * (a + v))
    if side == "r":
        # lateral to the right brachiocephalic vein and the superior vena cava
        for V, ts in ((P["rbcv"], (0.5,)), (P["svc"], (0.2, 0.55, 0.9))):
            ya, yb = V[:, 1].max(), V[:, 1].min()
            for t in ts:
                q = slab(V, ya - t * (ya - yb), 3)
                pts.append(q[np.argmin(q[:, 0])] + np.array([-2.2, 0, 0.6]))
        start_peri = P["svc"][:, 1].min()
    else:
        # lateral to the left common carotid artery and the aortic arch, in front of the vagus
        for V, ts in ((P["lcca"], (0.6,)), (P["arch"], (0.35, 0.75))):
            ya, yb = V[:, 1].max(), V[:, 1].min()
            for t in ts:
                q = slab(V, ya - t * (ya - yb), 3)
                pts.append(q[np.argmax(q[:, 0] + 0.35 * q[:, 2])] + np.array([2.4, 0, 1.2]))
        start_peri = P["arch"][:, 1].min() - 4
    # down the side of the fibrous pericardium, in front of the lung root
    pe = P["peri"]
    dia = P["diaph"]
    last = pts[-1]
    near = dia[np.linalg.norm(dia[:, [0, 2]] - last[[0, 2]], axis=1) < 40]
    y_end = near[:, 1].max() if len(near) else pe[:, 1].min()
    for t in np.linspace(0.08, 0.92, 6):
        y = start_peri - t * (start_peri - y_end)
        q = slab(pe, y, 2.5)
        v = q[np.argmax(sx * q[:, 0] + (0.55 if side == "r" else 0.35) * q[:, 2])]
        pts.append(v + np.array([sx * 1.4, 0, 0.8]))
    # onto the diaphragm and through it
    q = dia[np.linalg.norm(dia[:, [0, 2]] - pts[-1][[0, 2]], axis=1) < 14]
    end = q[np.argmax(q[:, 1])] if len(q) else pts[-1] - np.array([0, 6, 0])
    pts += [end + np.array([0, 1.2, 0]), end - np.array([0, 5, 0])]
    pts = np.array(pts)
    keep = [0] + [i for i in range(1, len(pts)) if np.linalg.norm(pts[i] - pts[i - 1]) > 2]
    return pts[keep]


def groove(P, y, side):
    """tracheo-oesophageal groove at height y"""
    sx = -1.0 if side == "r" else 1.0
    tr, es = slab(P["trachea"], y, 3), slab(P["eso"], y, 3)
    tc, ec = tr.mean(0), es.mean(0)
    rad = np.percentile(np.abs(tr[:, 0] - tc[0]), 90)
    g = 0.5 * (tc + ec)
    g[0] = tc[0] + sx * rad * 0.85
    return g


def recurrent(P, side, top):
    if side == "l":
        L, lpa, _ = closest_pair(P["arch"], P["lpa"])
        lig = 0.5 * (L + lpa)                      # ligamentum arteriosum
        B = P["vagus_l"][np.argmin(np.linalg.norm(P["vagus_l"] - (lig + np.array([4, 6, 0])), axis=1))]
        under = lig + np.array([-1, -5, -3])
        behind = 0.5 * (under + groove(P, under[1] + 8, "l")) + np.array([0, -2, -4])
        y0 = under[1] + 10
    else:
        B = P["vagus_r"][np.argmin(np.linalg.norm(P["vagus_r"] - P["rsa"].mean(0), axis=1))]
        q = P["rsa"][np.linalg.norm(P["rsa"] - B, axis=1) < 16]
        low = q[np.argmin(q[:, 1])] if len(q) else B
        under = low + np.array([0, -3.5, 0])
        behind = under + np.array([4, 1, -7])
        y0 = under[1] + 8
    pts = [B, under, behind]
    for y in np.linspace(y0, top - 2, 5):
        pts.append(groove(P, y, side))
    return np.array(pts)


def thoracic_duct(P):
    D, Z, E = P["desc"], P["azygos"], P["eso"]
    y_lo = max(D[:, 1].min(), Z[:, 1].min()) + 3
    y_t5 = P["t5"][:, 1].mean()
    pts = []
    for y in np.linspace(y_lo, y_t5 - 6, 6):
        a, z, e = slab(D, y).mean(0), slab(Z, y).mean(0), slab(E, y, 4)
        p = 0.5 * (a + z)
        p[2] = min(p[2], e[:, 2].min() - 2.5)
        pts.append(p)
    # crosses behind the oesophagus to the left at about T5-T4, then ascends on its left side
    for y, dx in ((P["t4"][:, 1].mean(), 5.0), (P["t3"][:, 1].mean(), 8.5), (P["t2"][:, 1].mean(), 9.5), (P["t1"][:, 1].mean(), 10.0)):
        e = slab(E, y, 4)
        c = e.mean(0)
        pts.append(np.array([e[:, 0].max() + dx * 0.35, y, c[2] - 2.0]))
    # arches over the left subclavian artery into the left venous angle
    va, _, _ = closest_pair(P["ijv_l"], P["lsv"])
    last = pts[-1]
    pts.append(np.array([0.6 * last[0] + 0.4 * va[0], max(last[1], va[1]) + 16, 0.6 * last[2] + 0.4 * va[2] + 6]))
    pts.append(np.array([0.25 * last[0] + 0.75 * va[0], va[1] + 10, va[2] + 4]))
    pts.append(va)
    return np.array(pts)


def build(parts, xparts, info=None):
    P = _p(parts, xparts)
    new = []
    info = {} if info is None else info
    top = max(P["trachea"][:, 1].max(), P["eso"][:, 1].max()) - 3
    for s in ("r", "l"):
        pts = phrenic(P, s)
        info["phren_" + s] = pts
        v, f = tube(pts, 1.2, 1.1, ring=8, step=1.0)
        new.append(dict(id=f"phren_{s}", group="nerve", src=["schematic"], V=v, F=f))
        print(f"  phrenic {s}: {len(pts)} control points, {np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)):.0f} mm")
        pts = recurrent(P, s, top)
        v, f = tube(pts, 0.9, 0.8, ring=8, step=1.0)
        new.append(dict(id=f"rln_{s}", group="nerve", src=["schematic"], V=v, F=f))
        print(f"  recurrent laryngeal {s}: {np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)):.0f} mm")
    pts = thoracic_duct(P)
    v, f = tube(pts, 1.4, 1.6, ring=8, step=1.0)
    new.append(dict(id="tduct", group="lymph", src=["schematic"], V=v, F=f))
    print(f"  thoracic duct: {np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)):.0f} mm")
    return new, []
