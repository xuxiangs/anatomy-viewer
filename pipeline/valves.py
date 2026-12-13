"""Atrioventricular valves for specimen 1: split chordae out of the data leaflets, and generate the
missing anterior leaflets (mitral, tricuspid), their chordae and the LV anterolateral papillary muscle.
Units: three.js mm coordinates."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components

from schematic import tube, unit, Surf, get


def _graph(V, F):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.unique(np.sort(E, axis=1), axis=0)
    L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    n = len(V)
    return coo_matrix((np.r_[L, L], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()


def split_chordae(p, atrium_V, width_max=9.0, d_min=6.0):
    """returns (leaflet part, chordae part) split by the width of geodesic bands from the annulus"""
    V, F = p["V"], p["F"]
    G = _graph(V, F)
    dA, _ = cKDTree(atrium_V).query(V)
    seeds = np.where(dA < 3.5)[0]
    if len(seeds) == 0:
        seeds = [int(np.argmin(dA))]
    d = dijkstra(G, indices=seeds, min_only=True)
    d[~np.isfinite(d)] = 0
    width = np.full(len(V), 1e9)
    for b in np.arange(0, d.max() + 2, 1.0):
        idx = np.where((d >= b) & (d < b + 2.5))[0]
        if len(idx) < 2:
            continue
        nc, lab = connected_components(G[idx][:, idx], directed=False)
        for c in range(nc):
            ii = idx[lab == c]
            width[ii] = np.minimum(width[ii], np.linalg.norm(V[ii].max(0) - V[ii].min(0)))
    cord = (width < width_max) & (d > d_min)
    # majority smoothing over the mesh
    for _ in range(3):
        nb = G.copy()
        nb.data[:] = 1
        frac = (nb @ cord.astype(float)) / np.maximum(1, nb.sum(1).A1)
        cord = frac > 0.5
    fc = cord[F].sum(1) >= 2

    def sub(mask):
        FF = F[mask]
        used = np.unique(FF)
        remap = -np.ones(len(V), int)
        remap[used] = np.arange(len(used))
        return V[used], remap[FF]

    lv, lf = sub(~fc)
    cv, cf = sub(fc)
    print(f"  {p['id']}: leaflet {len(lf)} tris, chordae {len(cf)} tris")
    return lv, lf, cv, cf


def attach_points(leaflets, atr, d=3.0):
    kd = cKDTree(atr)
    return np.concatenate([e[kd.query(e)[0] < d] for e in leaflets])


def annulus(att, toward, r_lim=(12.0, 19.0)):
    """plane and circle fitted to the hinge points of the existing leaflets"""
    c0 = att.mean(0)
    w, vec = np.linalg.eigh(np.cov((att - c0).T))
    n = vec[:, 0]
    u = vec[:, 2]
    v = np.cross(n, u)
    x, y = (att - c0) @ u, (att - c0) @ v
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    (cx, cy, k), *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    r = float(np.clip(np.sqrt(k + cx * cx + cy * cy), *r_lim))
    # keep the circle on the concave side of the hinge arc
    mid = np.array([np.median(x), np.median(y)])
    cc = np.array([cx, cy])
    dcm = np.linalg.norm(cc - mid)
    if dcm > 1e-6 and abs(dcm - r) > 3:
        cc = mid + (cc - mid) / dcm * r * 0.92
    c = c0 + u * cc[0] + v * cc[1]
    if n @ (toward - c) < 0:
        n = -n
        v = -v
    th = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    ring = c + (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v) * r
    return ring, c, n, u, v, r


def ang(P, c, u, v):
    q = P - c
    return np.arctan2(q @ v, q @ u)


def free_arc(att, c, u, v, toward=None, max_half=np.radians(78), gap=np.radians(9)):
    """largest angular gap not covered by the hinge points, trimmed by commissural gaps and capped"""
    a = np.sort(ang(att, c, u, v))
    gaps = np.diff(np.r_[a, a[0] + 2 * np.pi])
    i = int(np.argmax(gaps))
    a0, a1 = a[i] + gap, a[i] + gaps[i] - gap
    m = 0.5 * (a0 + a1)
    if toward is not None:
        q = toward - c
        t = np.arctan2(q @ v, q @ u)
        d = (t - m + np.pi) % (2 * np.pi) - np.pi
        lim = 0.5 * (a1 - a0) - max_half
        if lim > 0:
            m += np.clip(d, -lim, lim)
    h = min(0.5 * (a1 - a0), max_half)
    return m - h, m + h


def radius_at(ring, c, u, v, theta):
    a = ang(ring, c, u, v)
    r = np.linalg.norm((ring - c) - np.outer((ring - c) @ np.cross(u, v), np.cross(u, v)), axis=1)
    out = []
    for t in np.atleast_1d(theta):
        dd = np.abs((a - t + np.pi) % (2 * np.pi) - np.pi)
        m = dd < 0.25
        out.append(np.median(r[m]) if m.any() else np.median(r))
    return np.array(out)


def leaflet(ring, c, n, u, v, a0, a1, H, k_in=0.5, nt=34, ns=14, thick=0.9, overlap=0.08):
    a0, a1 = a0 - overlap, a1 + overlap
    T = np.linspace(0, 1, nt)
    th = a0 + T * (a1 - a0)
    r = radius_at(ring, c, u, v, th)
    A = c + (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v) * r[:, None]
    D = (c - A) * k_in / np.maximum(1, r[:, None]) * 20 + n * 1.0
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    Ht = H * (0.3 + 0.7 * np.sin(np.pi * T) ** 0.8)
    S = np.linspace(0, 1, ns)
    P = A[:, None, :] + (S[None, :, None] * Ht[:, None, None]) * D[:, None, :]
    P = P + (np.sin(np.pi * S)[None, :, None] * 1.4) * (-n)[None, None, :]
    # surface normals for thickness
    dT = np.gradient(P, axis=0)
    dS = np.gradient(P, axis=1)
    N = np.cross(dT, dS)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    top = P + N * thick / 2
    bot = P - N * thick / 2
    V = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)])
    off = nt * ns
    F = []
    for i in range(nt - 1):
        for j in range(ns - 1):
            a, b, cc, d = i * ns + j, (i + 1) * ns + j, (i + 1) * ns + j + 1, i * ns + j + 1
            F += [[a, b, cc], [a, cc, d], [a + off, cc + off, b + off], [a + off, d + off, cc + off]]
    ring_idx = [i * ns for i in range(nt)] + [(nt - 1) * ns + j for j in range(ns)] + [i * ns + ns - 1 for i in range(nt - 1, -1, -1)] + [j for j in range(ns - 1, -1, -1)]
    for k in range(len(ring_idx) - 1):
        a, b = ring_idx[k], ring_idx[k + 1]
        if a == b:
            continue
        F += [[a, a + off, b], [b, a + off, b + off]]
    F = np.array(F, dtype=np.int64)
    # orient outward: positive signed volume
    cen = V.mean(0)
    sv = np.einsum("ij,ij->i", V[F[:, 0]] - cen, np.cross(V[F[:, 1]] - cen, V[F[:, 2]] - cen)).sum()
    if sv < 0:
        F = F[:, ::-1]
    edge = P[:, -1, :]
    belly = P[:, int(ns * 0.65), :]
    return V, F, edge, belly, A


def pap_tip(pV, wallS):
    base = pV[np.argmin(np.linalg.norm(pV - wallS.snap(pV.mean(0), 0)[0], axis=1))]
    tip = pV[np.argmax(np.linalg.norm(pV - base, axis=1))]
    return base, tip


def chordae(edge, belly, tips, rng, n_edge=9, n_belly=4):
    """first-order chords fork to the free edge, second-order chords go to the belly (rough zone).
    Each half of the leaflet is tethered to the papillary muscle nearest to that half's commissure."""
    Vs, Fs = [], []

    def add(v, f):
        Fs.append(f + sum(len(q) for q in Vs))
        Vs.append(v)

    m = len(edge)
    t0 = min(tips, key=lambda t: np.linalg.norm(t - edge[0]))
    t1 = min(tips, key=lambda t: np.linalg.norm(t - edge[-1]))
    if len(tips) > 1 and np.allclose(t0, t1):
        t1 = [t for t in tips if not np.allclose(t, t0)][0]
    tgt = [(True, i) for i in np.linspace(2, m - 3, n_edge).astype(int)] + [(False, i) for i in np.linspace(5, m - 6, n_belly).astype(int)]
    for is_edge, i in tgt:
        x = edge[i] if is_edge else belly[i]
        tip = t0 if i < m / 2 else t1
        start = tip + rng.normal(0, 0.9, 3)
        fork = start + 0.72 * (x - start)
        r = 0.45 if is_edge else 0.55
        add(*tube([start, 0.5 * (start + fork), fork], r, r * 0.85, ring=6, step=1.2))
        ends = (edge[max(0, i - 1)], edge[min(m - 1, i + 1)]) if is_edge else (x,)
        for end in ends:
            add(*tube([fork, end], r * 0.8, r * 0.6, ring=6, step=1.0))
    return np.vstack(Vs), np.vstack(Fs)


def build(parts, axis):
    axis = unit(axis)
    rng = np.random.default_rng(7)
    P = {p["id"]: p for p in parts}
    out = []
    LV, RV = Surf(P["lv"]), Surf(P["rv"])
    # ---- split chordae from the data leaflets
    for lid, atr, cid in (("mv_post", "la", "ct_mv_post"), ("tv_inf", "ra", "ct_tv_inf"), ("tv_sep", "ra", "ct_tv_sep")):
        p = P[lid]
        lv_, lf_, cv_, cf_ = split_chordae(p, P[atr]["V"])
        p["V"], p["F"] = lv_, lf_
        out.append(dict(id=cid, group="chord", src=p["src"], V=cv_, F=cf_))
    # ---- mitral anterior leaflet: hinge on the free arc of the annulus, facing the aortic root
    ao = P["asc"]["V"][cKDTree(P["lv"]["V"]).query(P["asc"]["V"])[0] < 4].mean(0)
    att = attach_points([P["mv_post"]["V"]], P["la"]["V"])
    ring, c, n, u, v, r = annulus(att, P["lv"]["V"].mean(0) + axis * 30)
    a0, a1 = free_arc(att, c, u, v, toward=ao)
    mv_c, mv_n = c, n
    mid_pt = c + (np.cos(0.5 * (a0 + a1)) * u + np.sin(0.5 * (a0 + a1)) * v) * r
    print(f"  mitral annulus r {r:.1f} mm, centre {np.round(c, 1)}, normal.axis {n @ axis:.2f}, anterior arc {np.degrees(a1 - a0):.0f} deg, hinge-to-aortic-root {np.linalg.norm(mid_pt - ao):.1f} mm")
    # ---- LV anterolateral papillary muscle (missing in this dataset): a copy of the posteromedial muscle,
    #      moved so its tip sits beneath the other commissure at the same depth and its base on the LV wall
    pmi = P["pm_lv_inf"]["V"]
    b_inf, t_inf = pap_tip(pmi, LV)
    pc = [c + (np.cos(t) * u + np.sin(t) * v) * r for t in (a0, a1)]
    far = max(pc, key=lambda q: np.linalg.norm(q - t_inf))
    depth = (t_inf - c) @ n
    radial = far - c
    tip_new = c + radial * 0.8 + n * depth
    L = np.linalg.norm(b_inf - t_inf)
    out_dir = unit(radial - n * (radial @ n))
    d0 = unit(b_inf - t_inf)
    d_new = unit(out_dir * (d0 @ unit((b_inf - c) - n * ((b_inf - c) @ n)) if np.linalg.norm((b_inf - c) - n * ((b_inf - c) @ n)) > 1 else 0.5) + n * (d0 @ n))
    base_new, wn = LV.snap(tip_new + d_new * L, 0)
    d_new = unit(base_new - tip_new)
    k = np.cross(d0, d_new); sn = np.linalg.norm(k); cs = d0 @ d_new
    if sn < 1e-6:
        Rm = np.eye(3)
    else:
        k = k / sn
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Rm = np.eye(3) + sn * K + (1 - cs) * K @ K
    scale = np.linalg.norm(base_new - tip_new) / L
    pv = (pmi - t_inf) @ Rm.T * scale + tip_new
    pv = pv + (base_new - wn * 1.5) - ((b_inf - t_inf) @ Rm.T * scale + tip_new)
    out.append(dict(id="pm_lv_al", group="pap", src=["schematic"], V=pv, F=P["pm_lv_inf"]["F"].copy()))
    t_al = pv[np.argmax(np.linalg.norm(pv - (base_new - wn * 1.5), axis=1))]
    base = base_new
    print(f"  anterolateral papillary muscle: length scale {scale:.2f}, tips {np.linalg.norm(t_al - t_inf):.1f} mm apart, tip to its commissure {np.linalg.norm(t_al - far):.1f} mm")
    V, F, edge, belly, A = leaflet(ring, c, n, u, v, a0, a1, H=23.0, k_in=0.55)
    out.append(dict(id="mv_ant", group="valve", src=["schematic"], V=V, F=F))
    cv, cf = chordae(edge, belly, [t_al, t_inf], rng)
    out.append(dict(id="ct_mv_ant", group="chord", src=["schematic"], V=cv, F=cf))
    # ---- tricuspid anterior leaflet: the anterosuperior free arc between septal and inferior leaflets
    att = attach_points([P["tv_inf"]["V"], P["tv_sep"]["V"]], P["ra"]["V"])
    ring, c, n, u, v, r = annulus(att, P["rv"]["V"].mean(0), r_lim=(13.0, 21.0))
    po = P["pt"]["V"][cKDTree(P["rv"]["V"]).query(P["pt"]["V"])[0] < 4].mean(0)
    a0, a1 = free_arc(att, c, u, v, toward=po, max_half=np.radians(72))
    mdir = np.cos(0.5 * (a0 + a1)) * u + np.sin(0.5 * (a0 + a1)) * v
    print(f"  tricuspid annulus r {r:.1f} mm, centre {np.round(c, 1)}, anterior arc {np.degrees(a1 - a0):.0f} deg, mid direction {np.round(mdir, 2)}")
    V, F, edge, belly, A = leaflet(ring, c, n, u, v, a0, a1, H=19.0, k_in=0.45)
    out.append(dict(id="tv_ant", group="valve", src=["schematic"], V=V, F=F))
    tips = [pap_tip(P["pm_rv_ant"]["V"], RV)[1], pap_tip(P["pm_rv_sep"]["V"], RV)[1]]
    cv, cf = chordae(edge, belly, tips, rng, n_edge=8, n_belly=3)
    out.append(dict(id="ct_tv_ant", group="chord", src=["schematic"], V=cv, F=cf))
    return out, dict(t_al=t_al, base_al=base, mv_c=mv_c, mv_n=mv_n, tv_c=c, tv_n=n)
