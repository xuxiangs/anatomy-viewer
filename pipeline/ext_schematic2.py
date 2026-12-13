"""Round 3 for specimen 1: reference lines as tubes, attachment filtering, and schematic structures the dataset lacks:
posterior intercostal veins, bronchial arteries, pericardiacophrenic vessels, cardiac / pulmonary / oesophageal plexuses,
vagal trunks and the axillary and scapular lines."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree, connected_components
from schematic import tube


def _merge(meshes):
    Vs, Fs, n = [], [], 0
    for v, f in meshes:
        Vs.append(v); Fs.append(f + n); n += len(v)
    return np.vstack(Vs), np.vstack(Fs)


def polylines(E, tol=0.05):
    """chain an edge soup (N,2,3) into ordered polylines"""
    P = E.reshape(-1, 3)
    key = np.round(P / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    pts = np.zeros((inv.max() + 1, 3)); pts[inv] = P
    ed = inv.reshape(-1, 2)
    ed = ed[ed[:, 0] != ed[:, 1]]
    adj = {}
    for a, b in ed:
        adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    used, lines = set(), []
    starts = [v for v in adj if len(adj[v]) != 2] + list(adj)
    for s in starts:
        for nb in list(adj[s]):
            if (min(s, nb), max(s, nb)) in used:
                continue
            line = [s]; prev, cur = s, nb
            used.add((min(s, nb), max(s, nb)))
            while True:
                line.append(cur)
                if len(adj[cur]) != 2:
                    break
                nxt = [x for x in adj[cur] if x != prev][0]
                e = (min(cur, nxt), max(cur, nxt))
                if e in used:
                    break
                used.add(e); prev, cur = cur, nxt
            lines.append(pts[line])
    return lines


def line_tubes(E, r=0.7):
    meshes = []
    for L in polylines(E):
        if len(L) < 2 or np.sum(np.linalg.norm(np.diff(L, axis=0), axis=1)) < 3:
            continue
        step = max(1, len(L) // 120)
        L = L[::step] if len(L) > 240 else L
        meshes.append(tube(L, r, ring=6, step=2.0))
    return _merge(meshes) if meshes else (np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64))


def keep_attachments(parts):
    bones = np.vstack([p["V"] for p in parts if p["group"] == "chest" or p["group"].startswith("bone_") or p["group"] == "teeth"])
    kd = cKDTree(bones)
    keep, drop = [], []
    for p in parts:
        if p["group"] != "attach" and not p["group"].startswith("att_"):
            continue
        d = kd.query(p["V"][:: max(1, len(p["V"]) // 200)])[0]
        (keep if np.median(d) < 4.0 else drop).append(p["id"])
    return set(keep), drop


def net(points, seeds, kmax=13.0, r=0.32, ring=5):
    """minimum spanning tree over scattered points plus a few extra short links: a plexus-like network"""
    pts = np.vstack([np.asarray(seeds), points]) if len(seeds) else points
    kd = cKDTree(pts)
    d, j = kd.query(pts, k=min(6, len(pts)))
    rows = np.repeat(np.arange(len(pts)), d.shape[1] - 1)
    G = coo_matrix((d[:, 1:].ravel(), (rows, j[:, 1:].ravel())), shape=(len(pts), len(pts))).tocsr()
    M = minimum_spanning_tree(G).tocoo()
    edges = [(a, b) for a, b, w in zip(M.row, M.col, M.data) if w < kmax]
    # a few cross-links make it look like a plexus rather than a tree
    rng = np.random.default_rng(5)
    for i in rng.choice(len(pts), size=len(pts) // 4, replace=False):
        cand = [x for x, dd in zip(j[i, 2:], d[i, 2:]) if dd < kmax * 0.8]
        if cand:
            edges.append((i, cand[0]))
    meshes = [tube([pts[a], 0.5 * (pts[a] + pts[b]) + rng.normal(0, 0.4, 3), pts[b]], r, ring=ring, step=1.4) for a, b in edges]
    return _merge(meshes)


def ray_hits(origins, dirs, V, F):
    """first hit distance of each ray against a triangle soup (Moller-Trumbore, vectorised over triangles)"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e1, e2 = B - A, C - A
    out = np.full(len(origins), np.inf)
    for i, (o, d) in enumerate(zip(origins, dirs)):
        p = np.cross(d, e2); det = np.einsum("ij,ij->i", e1, p)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        t0 = o - A
        u = np.einsum("ij,ij->i", t0, p) * inv
        q = np.cross(t0, e1)
        v = np.einsum("j,ij->i", d, q) * inv
        t = np.einsum("ij,ij->i", e2, q) * inv
        m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        if m.any():
            out[i] = t[m].min()
    return out


def build(parts, xparts, info):
    P = {p["id"]: p for p in parts + xparts}
    V = {k: p["V"] for k, p in P.items() if len(p["V"])}
    new = []

    def add(pid, grp, v, f):
        new.append(dict(id=pid, group=grp, src=["schematic"], V=v, F=f))

    # ---- posterior intercostal veins: above each posterior intercostal artery (vein-artery-nerve from above down),
    #      draining medially into the azygos (right) or the hemi-azygos / accessory hemi-azygos (left)
    mid_x = np.median(V["desc"][:, 0]) - 10
    for s, sx, sinks in (("r", -1, ["azygos"]), ("l", 1, ["hazy", "ahazy"])):
        A = P[f"pia_{s}"]
        keep = (sx * (A["V"][:, 0] - mid_x)) > 30
        idx = -np.ones(len(A["V"]), dtype=np.int64); idx[keep] = np.arange(keep.sum())
        F = A["F"][keep[A["F"]].all(1)]
        Vv = A["V"][keep] + np.array([0, 2.4, 0])
        Fv = idx[F]
        ncomp, lab = connected_components(coo_matrix((np.ones(len(Fv) * 3), (np.repeat(Fv[:, 0], 3), Fv.ravel())), shape=(len(Vv), len(Vv))), directed=False)
        sink = np.vstack([V[k] for k in sinks if k in V])
        kd = cKDTree(sink)
        meshes = [(Vv, Fv)]
        for cidx in range(ncomp):
            Q = Vv[lab == cidx]
            if len(Q) < 40:
                continue
            m = Q[np.argmin(sx * (Q[:, 0] - mid_x))]
            d, j = kd.query(m)
            if d < 70:
                tgt = sink[j]
                meshes.append(tube([m, 0.5 * (m + tgt) + np.array([0, 1.5, 2]), tgt], 0.9, 1.1, ring=8, step=1.2))
        v, f = _merge(meshes)
        add(f"piv_{s}", "vein2", v, f)
    # ---- bronchial arteries: two left from the descending aorta, one right from the right 3rd posterior intercostal artery
    for s in ("l", "r"):
        B = V["lmb" if s == "l" else "rmb"]
        c = B.mean(0); w, vec = np.linalg.eigh(np.cov((B - c).T)); ax = vec[:, 2]
        hil = V["lpa" if s == "l" else "rpa"].mean(0)
        if ax @ (hil - c) < 0:
            ax = -ax
        t = (B - c) @ ax
        surf = []
        for tt in np.linspace(t.min() + 4, t.max() - 2, 7):
            q = B[np.abs(t - tt) < 2.5]
            if len(q):
                surf.append(q[np.argmin(q[:, 2])] + np.array([0, 0, -1.4]))
        surf = np.array(surf)
        meshes = []
        if s == "l":
            D = np.vstack([V["desc"], V["arch"]])
            for dy in (+4, -5):
                y = surf[0][1] + dy
                q = D[np.abs(D[:, 1] - y) < 3]
                if len(q) < 3:
                    q = D[np.argsort(np.linalg.norm(D - (surf[0] + np.array([0, dy, 0])), axis=1))[:30]]
                o = q[np.argmax(q[:, 2] - 0.3 * q[:, 0])]
                meshes.append(tube([o, 0.5 * (o + surf[1]) + np.array([0, dy * 0.5, 0]), surf[1] + np.array([0, dy * 0.3, 0])] + list(surf[2:] + np.array([0, dy * 0.25, 0])), 0.65, 0.5, ring=6, step=1.0))
        else:
            q = V["pia_r"][np.linalg.norm(V["pia_r"] - surf[0], axis=1) < 60]
            o = q[np.argmin(np.linalg.norm(q - surf[0], axis=1))] if len(q) else V["desc"][np.argmin(np.linalg.norm(V["desc"] - surf[0], axis=1))]
            meshes.append(tube([o, 0.5 * (o + surf[1]) + np.array([0, 3, 0])] + list(surf[1:]), 0.65, 0.5, ring=6, step=1.0))
        v, f = _merge(meshes)
        add(f"bra_{s}", "art2", v, f)
    # ---- pericardiacophrenic vessels along each phrenic nerve, from the internal thoracic artery / to the brachiocephalic vein
    for s, sx in (("r", -1), ("l", 1)):
        ph = info["phren_" + s]
        it = V[f"itha_{s}"]
        top = it[it[:, 1] > it[:, 1].max() - 30]
        o = top[np.argmin(np.linalg.norm(top - ph[3], axis=1))]
        k0 = 4 if len(ph) > 8 else 2
        art = [o, 0.5 * (o + ph[k0]) + np.array([sx * 2, 0, 3])] + [p + np.array([sx * 1.2, 0.5, 2.4]) for p in ph[k0:-1]]
        add(f"pcpa_{s}", "art2", *tube(art, 0.55, 0.45, ring=6, step=1.0))
        bcv = V["rbcv" if s == "r" else "lbcv"]
        ov = bcv[np.argmin(np.linalg.norm(bcv - ph[2], axis=1))]
        vein = [ov, 0.5 * (ov + ph[k0]) + np.array([sx * 3, 0, 1])] + [p + np.array([sx * 2.2, -0.5, 0.6]) for p in ph[k0:-1]]
        add(f"pcpv_{s}", "vein2", *tube(vein, 0.7, 0.6, ring=6, step=1.0))
    # ---- plexuses (vagus and sympathetic): cardiac, pulmonary and oesophageal, plus the vagal trunks
    rng = np.random.default_rng(23)
    arch, tr, pt = V["arch"], V["trachea"], V["pt"]
    carina = tr[np.argmin(tr[:, 1])]
    arch_low = arch[np.argmin(arch[:, 1] + 0.3 * np.abs(arch[:, 0] - carina[0]))]
    ctr = (carina + arch_low + pt[np.argmax(pt[:, 1])]) / 3
    pts = ctr + rng.normal(0, 1, (70, 3)) * np.array([13, 7, 8])
    seeds = [V["vagus_l"][np.argmin(np.linalg.norm(V["vagus_l"] - ctr, axis=1))], V["vagus_r"][np.argmin(np.linalg.norm(V["vagus_r"] - ctr, axis=1))]]
    add("cplex", "nerve", *net(pts, seeds, kmax=12))
    for s in ("l", "r"):
        B = V["lmb" if s == "l" else "rmb"]
        c = B.mean(0) + np.array([0, 0, -7])
        pts = c + rng.normal(0, 1, (40, 3)) * np.array([9, 7, 4])
        vg = V["vagus_" + s]
        seeds = [vg[np.argmin(np.linalg.norm(vg - c, axis=1))]]
        add(f"pplex_{s}", "nerve", *net(pts, seeds, kmax=11))
    E = V["eso"]
    y0 = min(V["lmb"][:, 1].min(), V["rmb"][:, 1].min()) - 6
    yd = V["diaph"][np.linalg.norm(V["diaph"][:, [0, 2]] - E[np.argmin(E[:, 1])][[0, 2]], axis=1) < 25][:, 1].max() if True else E[:, 1].min()
    y1 = max(yd - 2, E[:, 1].min() + 2)
    strands = []
    for k in range(6):
        ph = 2 * np.pi * k / 6
        pp = []
        for y in np.linspace(y0, y1, 22):
            q = E[np.abs(E[:, 1] - y) < 3]
            if len(q) < 6:
                continue
            c = q.mean(0)
            rad = np.percentile(np.linalg.norm((q - c)[:, [0, 2]], axis=1), 85) + 1.6
            a = ph + 0.55 * np.sin((y - y0) / 14 + k)
            pp.append(c + np.array([np.cos(a) * rad, 0, np.sin(a) * rad]))
        strands.append(np.array(pp))
    meshes = [tube(sv, 0.42, ring=5, step=1.4) for sv in strands if len(sv) > 3]
    for i in range(0, len(strands[0]) - 2, 3):
        for k in range(6):
            a, b = strands[k], strands[(k + 1) % 6]
            if i + 1 < len(a) and i + 1 < len(b):
                meshes.append(tube([a[i], 0.5 * (a[i] + b[i + 1]), b[i + 1]], 0.32, ring=5, step=1.4))
    add("eplex", "nerve", *_merge(meshes))
    # anterior (mainly left vagus) and posterior (mainly right vagus) trunks through the oesophageal hiatus
    for pid, front in (("vtr_a", True), ("vtr_p", False)):
        pp = []
        for y in np.linspace(y1 + 14, y1 - 22, 8):
            q = E[np.abs(E[:, 1] - y) < 3] if (E[:, 1] < y + 3).any() else E[E[:, 1] < E[:, 1].min() + 4]
            if not len(q):
                q = E[E[:, 1] < E[:, 1].min() + 4]
            c = q.mean(0)
            rad = np.percentile(np.linalg.norm((q - c)[:, [0, 2]], axis=1), 85) + 1.8
            pp.append(c + np.array([0, 0, rad if front else -rad]) + np.array([0, min(0, y - c[1]), 0]))
        add(pid, "nerve", *tube(pp, 0.9, 0.8, ring=7, step=1.2))
    # ---- axillary and scapular lines on the body surface (skin regions)
    skin = [P[k] for k in P if k.startswith("reg_") and len(P[k]["F"])]
    SV = np.vstack([p["V"] for p in skin]); off = np.cumsum([0] + [len(p["V"]) for p in skin])[:-1]
    SF = np.vstack([p["F"] + o for p, o in zip(skin, off)])
    ribs = np.vstack([V[k] for k in V if k.startswith("rib")])
    cx, cz = np.median(V["sternum"][:, 0]), 0.5 * (ribs[:, 2].min() + ribs[:, 2].max())
    for s, sx in (("r", -1), ("l", 1)):
        pm = np.vstack([V[k] for k in (f"pmajs_{s}", f"pmaja_{s}") if k in V])
        ant = pm[np.argmax(sx * (pm[:, 0] - cx) - 0.25 * pm[:, 1])]
        lt = np.vstack([V[k] for k in (f"lat_{s}", f"tmaj_{s}") if k in V])
        lt = lt[lt[:, 2] < cz]
        post = lt[np.argmax(sx * (lt[:, 0] - cx) - 0.25 * lt[:, 1])]
        sc = V[f"scap_{s}"]
        ang_pt = sc[np.argmin(sc[:, 1])]
        az = lambda p: np.arctan2(p[2] - cz, sx * (p[0] - cx))

        def fold(M, y0, y1, zsel):
            out = []
            for y in np.arange(y0, y1, 5.0):
                q = M[np.abs(M[:, 1] - y) < 3]
                if zsel is not None:
                    q = q[(q[:, 2] - cz) * zsel > -10]
                if len(q):
                    out.append(az(q[np.argmax(sx * (q[:, 0] - cx))]))
            return float(np.median(out)) if out else None
        # the folds are the free borders of pectoralis major (front) and latissimus dorsi / teres major (back) just below the axilla
        a_ant = fold(pm, ant[1] - 60, ant[1] - 35, 1) or az(ant)
        a_post = fold(lt, ant[1] - 60, ant[1] - 35, -1) or az(post)
        a_sc = az(ang_pt)
        print(f"  axillary lines {s}: anterior {np.degrees(a_ant):.0f} deg, posterior {np.degrees(a_post):.0f} deg")
        y_top = min(ant[1], post[1]) - 4
        y_bot = ribs[:, 1].min() + 10
        for pid, a, ytop in ((f"line_aa_{s}", a_ant, ant[1] - 6), (f"line_ma_{s}", 0.5 * (a_ant + a_post), y_top), (f"line_pa_{s}", a_post, post[1] - 6), (f"line_sc_{s}", a_sc, ang_pt[1] + 50)):
            ys = np.linspace(ytop, y_bot, 46)
            d = np.array([sx * np.cos(a), 0, np.sin(a)])
            org = np.stack([np.full_like(ys, cx), ys, np.full_like(ys, cz)], 1) + d * 400
            t = ray_hits(org, np.repeat(-d[None], len(ys), 0), SV, SF)
            ok = np.isfinite(t) & (t < 385)      # only the near side of the body
            if ok.sum() < 6:
                print("  line", pid, "few hits", ok.sum()); continue
            pts = org[ok] - d * (t[ok][:, None] - 0.8)
            add(pid, "surface", *tube(pts, 0.8, ring=6, step=2.0))
    print("  round-3 schematic:", ", ".join(p["id"] for p in new))
    return new


def fix_attachment_sides(xparts, mid_x):
    """a few attachment pieces carry the wrong side suffix in the source; move each connected piece to the side it lies on"""
    P = {p["id"]: p for p in xparts if p["group"] == "attach"}
    moved = 0
    pieces = {k: [] for k in P}
    for k, p in P.items():
        V, F = p["V"], p["F"]
        n, lab = connected_components(coo_matrix((np.ones(len(F) * 3), (np.repeat(F[:, 0], 3), F.ravel())), shape=(len(V), len(V))), directed=False)
        for c in range(n):
            vi = np.where(lab == c)[0]
            if not len(vi):
                continue
            side = "r" if V[vi, 0].mean() < mid_x else "l"
            tgt = k[:-1] + side
            if tgt not in P:
                tgt = k
            if tgt != k:
                moved += 1
            m = -np.ones(len(V), dtype=np.int64); m[vi] = np.arange(len(vi))
            fm = (lab[F] == c).all(1)
            pieces[tgt].append((V[vi], m[F[fm]]))
    for k, lst in pieces.items():
        if lst:
            P[k]["V"], P[k]["F"] = _merge(lst)
    return moved
