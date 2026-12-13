"""Schematic structures derived from the surrounding real geometry (three.js mm coords).

Everything here is an approximation placed relative to data structures; the page marks it as 示意.
"""
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure

from common_out import vnormals


def get(parts, pid):
    for p in parts:
        if p["id"] == pid:
            return p
    return None


def near(A, B, d):
    """vertices of A within d mm of any vertex of B"""
    t = cKDTree(B)
    dist, _ = t.query(A, distance_upper_bound=d)
    return np.isfinite(dist)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


# ---------------------------------------------------------------- meshes
def catmull(points, step=0.8):
    P = np.asarray(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return np.array(out)


def tube(points, r0, r1=None, ring=10, step=0.8, flare=0.0, flare_len=4.0):
    C = catmull(points, step)
    r1 = r0 if r1 is None else r1
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    a = np.array([0.0, 1.0, 0.0]) if abs(T[0][1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    Nn = unit(np.cross(T[0], a))
    V, F = [], []
    m = len(C)
    for i in range(m):
        if i:
            Nn = Nn - T[i] * (Nn @ T[i])
            Nn = unit(Nn)
        B = np.cross(T[i], Nn)
        r = r0 + (r1 - r0) * i / max(1, m - 1)
        if flare: r *= 1 + flare * max(0.0, 1 - arc[i] / flare_len) ** 2     # widen where a branch leaves its parent
        for k in range(ring):
            ang = 2 * np.pi * k / ring
            V.append(C[i] + r * (np.cos(ang) * Nn + np.sin(ang) * B))
    for i in range(m - 1):
        for k in range(ring):
            a0, a1 = i * ring + k, i * ring + (k + 1) % ring
            b0, b1 = a0 + ring, a1 + ring
            F += [[a0, b0, a1], [a1, b0, b1]]
    # caps
    for end, sgn in ((0, -1), (m - 1, 1)):
        ci = len(V)
        V.append(C[end])
        for k in range(ring):
            a0, a1 = end * ring + k, end * ring + (k + 1) % ring
            F.append([ci, a1, a0] if sgn < 0 else [ci, a0, a1])
    return np.array(V), np.array(F, dtype=np.int64)


def blob(center, axes, nu=16, nv=10):
    """ellipsoid; axes = three orthogonal half-axis vectors"""
    c = np.asarray(center, float)
    A = np.asarray(axes, float)
    V = [c - A[2]]
    for j in range(1, nv):
        th = np.pi * j / nv
        for i in range(nu):
            ph = 2 * np.pi * i / nu
            V.append(c + np.sin(th) * np.cos(ph) * A[0] + np.sin(th) * np.sin(ph) * A[1] - np.cos(th) * A[2])
    V.append(c + A[2])
    F = []
    for i in range(nu):
        F.append([0, 1 + (i + 1) % nu, 1 + i])
    for j in range(nv - 2):
        for i in range(nu):
            a, b = 1 + j * nu + i, 1 + j * nu + (i + 1) % nu
            F += [[a, b, a + nu], [b, b + nu, a + nu]]
    top = len(V) - 1
    base = 1 + (nv - 2) * nu
    for i in range(nu):
        F.append([top, base + i, base + (i + 1) % nu])
    return np.array(V), np.array(F, dtype=np.int64)


def ribbon(C, N, W, thick=0.5):
    C = np.asarray(C, float)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    Bn = np.cross(T, N)
    Bn /= np.linalg.norm(Bn, axis=1, keepdims=True) + 1e-9
    V = []
    for i in range(len(C)):
        for sb, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(C[i] + Bn[i] * sb * W[i] / 2 + N[i] * sn * thick / 2)
    F = []
    for i in range(len(C) - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            F += [[a, b + 4, b], [a, a + 4, b + 4]]
    e = (len(C) - 1) * 4
    F += [[0, 2, 1], [0, 3, 2], [e, e + 1, e + 2], [e, e + 2, e + 3]]
    return np.array(V), np.array(F, dtype=np.int64)


def purkinje(S, axis, seeds, rng, n=220, spacing=5.0, lift=0.35):
    """minimum spanning tree over points scattered on the endocardium below the valve region"""
    from scipy.sparse.csgraph import minimum_spanning_tree
    from scipy.sparse import coo_matrix
    t = (S.V - S.V.mean(0)) @ axis
    cand = np.where(t > np.percentile(t, 22))[0]
    rng.shuffle(cand)
    chosen = []
    tree = None
    for i in cand:
        x = S.V[i]
        if chosen and np.min(np.linalg.norm(S.V[chosen] - x, axis=1)) < spacing:
            continue
        chosen.append(i)
        if len(chosen) >= n:
            break
    pts = np.vstack([np.asarray(seeds)] + [S.V[chosen] + S.N[chosen] * lift])
    kd = cKDTree(pts)
    d, j = kd.query(pts, k=7)
    rows = np.repeat(np.arange(len(pts)), 6)
    cols = j[:, 1:].ravel()
    w = d[:, 1:].ravel()
    G = coo_matrix((w, (rows, cols)), shape=(len(pts), len(pts))).tocsr()
    M = minimum_spanning_tree(G).tocoo()
    Vs, Fs = [], []
    for a, b, w in zip(M.row, M.col, M.data):
        if w > 13:
            continue
        mid = S.snap(0.5 * (pts[a] + pts[b]), lift)[0]
        v, f = tube([pts[a], mid, pts[b]], 0.22, ring=4, step=1.6)
        Fs.append(f + sum(len(q) for q in Vs))
        Vs.append(v)
    print(f"  purkinje: {len(pts)} nodes, {len(Vs)} branches")
    return np.vstack(Vs), np.vstack(Fs)


def taubin(V, F, it=12, lam=0.5, mu=-0.53):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    cnt = np.zeros(len(V))
    np.add.at(cnt, e[:, 0], 1)
    np.add.at(cnt, e[:, 1], 1)
    cnt[cnt == 0] = 1
    for _ in range(it):
        for f in (lam, mu):
            s = np.zeros_like(V)
            np.add.at(s, e[:, 0], V[e[:, 1]])
            np.add.at(s, e[:, 1], V[e[:, 0]])
            V = V + f * (s / cnt[:, None] - V)
    return V


# ---------------------------------------------------------------- pericardium
def pericardium(parts, h=1.25, R=13.0, gap=2.5):
    la, ra = get(parts, "la")["V"], get(parts, "ra")["V"]
    pts = [get(parts, i)["V"] for i in ("ra", "rv", "la", "lv")]

    def keep(pid, fn):
        p = get(parts, pid)
        if p is not None:
            m = fn(p["V"])
            if m.any():
                pts.append(p["V"][m])

    asc = get(parts, "asc")["V"]
    keep("asc", lambda V: V[:, 1] < asc[:, 1].max() - 18)
    pt = get(parts, "pt")["V"]
    keep("pt", lambda V: V[:, 1] < pt[:, 1].max() - 4)
    svc = get(parts, "svc")["V"]
    ra_top = ra[:, 1].max()
    keep("svc", lambda V: V[:, 1] < ra_top + 14)
    keep("ivc", lambda V: near(V, ra, 14))
    for pv in ("lspv", "lipv", "rspv", "ripv"):
        keep(pv, lambda V: near(V, la, 10))
    P = np.concatenate(pts)
    lo = P.min(0) - (R + gap + 6)
    hi = P.max(0) + (R + gap + 6)
    shape = np.ceil((hi - lo) / h).astype(int) + 1
    occ = np.zeros(shape, bool)
    idx = np.round((P - lo) / h).astype(int)
    occ[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    occ = ndimage.binary_dilation(occ, iterations=1)
    dil = ndimage.distance_transform_edt(~occ) * h <= R
    closed = ndimage.distance_transform_edt(dil) * h > R
    solid = ndimage.binary_fill_holes(closed | occ)
    sac = ndimage.distance_transform_edt(~solid) * h <= gap
    sac = ndimage.binary_fill_holes(sac)
    lab, n = ndimage.label(sac)
    if n > 1:
        sizes = ndimage.sum(sac, lab, range(1, n + 1))
        sac = lab == (1 + int(np.argmax(sizes)))
    vol = ndimage.gaussian_filter(sac.astype(np.float32), 1.0)
    V, F, _, _ = measure.marching_cubes(vol, 0.5, spacing=(h, h, h))
    V = V + lo
    V = taubin(V, F.astype(np.int64), it=10)
    F = F.astype(np.int64)
    c = V.mean(0)
    sv = np.einsum("ij,ij->i", V[F[:, 0]] - c, np.cross(V[F[:, 1]] - c, V[F[:, 2]] - c)).sum() / 6
    if sv < 0:
        F = F[:, ::-1]
    print(f"  pericardium: {len(V)} verts {len(F)} tris, enclosed volume {abs(sv)/1000:.0f} ml")
    return V, F


# ---------------------------------------------------------------- landmarks inside the heart
class Surf:
    """inner (endocardial) surface of one chamber, for snapping"""

    def __init__(self, p, outer=False):
        V = p["V"]
        N = vnormals(V, p["F"])
        m = (p["outer"] > 0.5) if outer else (p["outer"] < 0.5)
        self.V, self.N = V[m], N[m]
        self.t = cKDTree(self.V)

    def snap(self, x, lift=0.6):
        _, i = self.t.query(x)
        return self.V[i] + self.N[i] * lift, self.N[i]

    def subset(self, mask):
        s = Surf.__new__(Surf)
        s.V, s.N = self.V[mask], self.N[mask]
        s.t = cKDTree(s.V)
        return s


def build(parts, axis, vinfo=None):
    axis = unit(axis)
    new, pins = [], []
    P = {p["id"]: p for p in parts}
    V = {k: p["V"] for k, p in P.items()}

    def ring_center(a, b, d=3.5):
        m = near(V[a], V[b], d)
        return V[a][m].mean(0) if m.any() else None

    def pin(pid, x, n):
        pins.append(dict(id=pid, p=[round(float(t), 2) for t in x], n=[round(float(t), 3) for t in unit(n)], src="calc"))

    RA, RV, LA, LV = (Surf(P[k]) for k in ("ra", "rv", "la", "lv"))
    # ---- orifices and chamber landmarks
    svc_c = ring_center("svc", "ra")
    ivc_c = ring_center("ivc", "ra")
    cs_c = ring_center("cs", "ra", 5.0)
    to_c = ring_center("ra", "rv", 3.0) if not vinfo else vinfo["tv_c"]
    mo_c = ring_center("la", "lv", 3.0) if not vinfo else vinfo["mv_c"]
    po_c = V["pt"][near(V["pt"], V["rv"], 4)].mean(0)
    ao_c = V["asc"][near(V["asc"], V["lv"], 4)].mean(0)
    print("  orifices svc", np.round(svc_c), "ivc", np.round(ivc_c), "cs", None if cs_c is None else np.round(cs_c), "tricuspid", np.round(to_c), "mitral", np.round(mo_c), "pulm", np.round(po_c), "aortic", np.round(ao_c))
    for pid, c, S in (("o_svc", svc_c, RA), ("o_ivc", ivc_c, RA), ("o_cs", cs_c, RA), ("o_tv", to_c, RA), ("o_mv", mo_c, LA), ("o_pv", po_c, RV), ("o_av", ao_c, LV)):
        if c is None:
            continue
        x, n = S.snap(c, 0)
        pin(pid, c, c - x if np.linalg.norm(c - x) > 1 else n)
    for pv, pid in (("lspv", "o_lspv"), ("lipv", "o_lipv"), ("rspv", "o_rspv"), ("ripv", "o_ripv")):
        c = ring_center(pv, "la", 3.5)
        if c is not None:
            pin(pid, c, LA.snap(c)[1])
    for a, pid in (("lca", "o_lca"), ("rca", "o_rca")):
        if a in V:
            c = ring_center(a, "asc", 3.0)
            if c is not None:
                pin(pid, c, c - V["asc"].mean(0))
    # interatrial septum and fossa ovalis
    sept_ra = RA.subset(near(RA.V, V["la"], 7))
    if len(sept_ra.V) > 20:
        tgt = ivc_c + 0.4 * (svc_c - ivc_c)
        x, n = sept_ra.snap(tgt, 0.4)
        pin("fossa", x, n)
    # crista terminalis: right-anterolateral inner wall midway between the caval openings
    mid = 0.5 * (svc_c + ivc_c)
    d = unit(svc_c - ivc_c)
    rel = RA.V - ivc_c
    tpos = rel @ d / np.linalg.norm(svc_c - ivc_c)
    band = (tpos > 0.35) & (tpos < 0.65)
    lat = unit([-1.0, 0.0, 0.55])
    if band.any():
        i = np.argmax(((RA.V - mid) @ lat) * band - 1e6 * (~band))
        crista_pt = RA.V[i] + RA.N[i] * 0.6
        pin("crista", RA.V[i] + RA.N[i] * 0.4, RA.N[i])
        # pectinate muscles: anterior wall in front of the crista, towards the auricle
        ant = RA.V[:, 2] > np.percentile(RA.V[:, 2], 90)
        j = np.argmin(np.where(ant, np.linalg.norm(RA.V - (RA.V[i] + np.array([0, 4, 14])), axis=1), 1e9))
        pin("pectinate", RA.V[j] + RA.N[j] * 0.4, RA.N[j])
        pin("sinus_ven", *RA.snap(mid + unit([0.3, 0, -1]) * 25, 0.4))
    # right ventricle: conus and supraventricular crest
    u_pt = unit(V["pt"].mean(0) - po_c)
    pin("conus", *RV.snap(po_c - 14 * u_pt, 0.4))
    pin("crest", *RV.snap(0.5 * (to_c + po_c), 0.4))
    u_ao = unit(V["asc"].mean(0) - ao_c)
    pin("vestib", *LV.snap(ao_c - 12 * u_ao, 0.4))

    # ---- septal surfaces
    lv_sep = LV.subset(near(LV.V, V["rv"], 14) & (((LV.V - V["lv"].mean(0)) @ unit([-1, 0, 0.3])) > 0))
    rv_sep = RV.subset(near(RV.V, V["lv"], 10))
    print(f"  septal patches: LV {len(lv_sep.V)} RV {len(rv_sep.V)} verts")

    def walk(S, start, end, n=8, lift=0.8):
        pts = []
        for t in np.linspace(0, 1, n):
            x, _ = S.snap(start + t * (end - start), lift)
            pts.append(x)
        return pts

    # ---- conduction system (schematic; sizes follow textbook descriptions)
    def cond(pid, v, f):
        new.append(dict(id=pid, group="cond", src=["schematic"], V=v, F=f))

    # SA node: spindle about 15 x 5 x 1.5 mm, subepicardial at the right-anterior side of the SVC/RA junction
    ring = V["svc"][near(V["svc"], V["ra"], 3.5)]
    dir_sa = unit([-0.6, 0.15, 0.8])
    sa = ring[np.argmax((ring - svc_c) @ dir_sa)] - dir_sa * 0.8
    long = unit(ivc_c - svc_c)
    side = unit(np.cross(long, dir_sa))
    sa_c = sa + long * 5
    cond("san", *blob(sa_c, [side * 2.5, dir_sa * 0.8, long * 7.5]))
    sa_low = sa_c + long * 6.5
    # AV node: about 6 x 3 x 1.2 mm, beneath the endocardium near the apex of the triangle of Koch
    av_ref = V["av_n"].mean(0) if "av_n" in V else ao_c
    msep = sept_ra.snap(av_ref, 0)[0] if len(sept_ra.V) > 20 else RA.snap(av_ref, 0)[0]
    src_cs = cs_c if cs_c is not None else ivc_c
    avn_c, avn_n = RA.snap(src_cs + 0.72 * (msep - src_cs), 0)
    avn_c = avn_c - avn_n * 1.0
    la_dir = unit(msep - src_cs)
    cond("avn", *blob(avn_c, [la_dir * 3.0, unit(np.cross(la_dir, avn_n)) * 1.5, avn_n * 0.6]))
    # His bundle: 15-20 mm long, about 2 mm across, to the crest of the muscular septum
    B0 = lv_sep.snap(ao_c + 11 * axis, 0.6)[0]
    L0 = np.linalg.norm(B0 - (avn_c + la_dir * 3))
    B = B0 if L0 <= 19 else lv_sep.snap(avn_c + la_dir * 3 + unit(B0 - avn_c - la_dir * 3) * 17, 0.6)[0]
    his_a = avn_c + la_dir * 3
    cond("his", *tube([his_a, 0.5 * (his_a + B) + axis * 1.5, B], 1.1, 1.0))
    # left bundle branch: flat fan under the left septal endocardium, then anterior, posterior and septal fascicles
    pmp = LV.snap(get(parts, "pm_lv_inf")["V"].mean(0) if get(parts, "pm_lv_inf") is not None else V["pm_lv_pm"].mean(0), 0.8)[0]
    pma = LV.snap(V["pm_lv_al"].mean(0), 0.8)[0] if "pm_lv_al" in V else None
    C, Ns = [], []
    for t in np.linspace(0, 1, 7):
        x, nn = lv_sep.snap(B + t * 13 * axis, 0.7)
        C.append(x); Ns.append(nn)
    C, Ns = np.array(C), np.array(Ns)
    rv_, rf_ = ribbon(C, Ns, np.linspace(3.0, 11.0, len(C)), 0.6)
    fan_end = C[-1]
    fv, ff = [rv_], [rf_]

    def addf(v, f):
        ff.append(f + sum(len(q) for q in fv))
        fv.append(v)

    targets = [pmp, lv_sep.snap(fan_end + 26 * axis, 0.7)[0]] + ([pma] if pma is not None else [])
    for tg in targets:
        addf(*tube([fan_end] + walk(LV, fan_end, tg, 6)[1:], 0.75, 0.5))
    cond("lbb", np.vstack(fv), np.vstack(ff))
    # right bundle branch: thin round cord down the right septal surface into the septomarginal trabecula
    pmr = V["pm_rv_ant"]
    pmr_base = pmr[np.argmin(np.linalg.norm(pmr - RV.snap(pmr.mean(0), 0)[0], axis=1))]
    rb0 = rv_sep.snap(B, 0.8)[0]
    s_mb = rv_sep.snap(pmr_base + 0.6 * (rv_sep.snap(pmr_base, 0)[0] - pmr_base) - 6 * axis, 0.8)[0]
    if np.linalg.norm(s_mb - pmr_base) < 10:
        s_mb = rv_sep.snap(0.5 * (rb0 + pmr_base), 0.8)[0]
    midb = 0.5 * (s_mb + pmr_base) + 3 * unit(RV.V.mean(0) - 0.5 * (s_mb + pmr_base))
    cond("rbb", *tube([B, rb0] + walk(rv_sep, rb0, s_mb, 6)[1:] + [midb, pmr_base], 0.6, 0.5))
    mv_, mf_ = tube([s_mb, midb, pmr_base], 2.6, 2.0, ring=12)
    new.append(dict(id="smt", group="pap", src=["schematic"], V=mv_, F=mf_))
    # internodal tracts (anterior, middle, posterior) and Bachmann's bundle
    sat = sept_ra.snap(0.5 * (ao_c + svc_c), 0.6)[0]
    roof = RA.snap(0.5 * (sa_c + sat) + np.array([0, 6.0, 0]), 0.6)[0]
    cond("int_a", *tube([sa_c] + [roof, sat] + walk(sept_ra, sat, avn_c, 5)[1:-1] + [avn_c], 0.5))
    post_svc = RA.snap(svc_c + unit([0.2, -0.2, -1.0]) * 14, 0.6)[0]
    sep_p = sept_ra.snap(svc_c + 0.3 * (ivc_c - svc_c), 0.6)[0]
    fos = [q["p"] for q in pins if q["id"] == "fossa"]
    lim = sept_ra.snap(np.array(fos[0]) + unit(svc_c - ivc_c) * 7, 0.6)[0] if fos else sep_p
    cond("int_m", *tube([sa_c, post_svc, sep_p, lim, avn_c], 0.5))
    eus = RA.snap(ivc_c + unit([-0.3, 0.2, 1.0]) * 12, 0.6)[0]
    above_cs = RA.snap(src_cs + np.array([0, 5.0, 0]) + 0.3 * (avn_c - src_cs), 0.6)[0]
    cond("int_p", *tube([sa_low, crista_pt] + walk(RA, crista_pt, eus, 4)[1:] + [above_cs, avn_c], 0.5))
    LAo = Surf(P["la"], outer=True)
    laa = P["la"]["V"][np.argmax(P["la"]["V"] @ unit([0.55, 0.45, 0.7]))]
    ro_out = Surf(P["ra"], outer=True).snap(roof, 0.5)[0]
    bach = [ro_out, LAo.snap(0.65 * ro_out + 0.35 * laa + np.array([0, 4.0, 0]), 0.5)[0], LAo.snap(0.3 * ro_out + 0.7 * laa, 0.5)[0], LAo.snap(laa, 0.5)[0]]
    cond("bach", *tube(bach, 0.75, 0.6))
    # Purkinje network under the endocardium of both ventricles
    rng = np.random.default_rng(11)
    pv1, pf1 = purkinje(LV, axis, [pmp, targets[1]] + ([pma] if pma is not None else []), rng, 230)
    cond("purk_l", pv1, pf1)
    pv2, pf2 = purkinje(RV, axis, [pmr_base, s_mb], rng, 170)
    cond("purk_r", pv2, pf2)
    print(f"  His {np.linalg.norm(B - his_a):.1f} mm, LBB fan to {len(targets)} fascicles, moderator band {np.linalg.norm(s_mb - pmr_base):.1f} mm")

    # ---- pericardium and its sinuses
    pv_, pf_ = pericardium(parts)
    new.append(dict(id="peri", group="peri", src=["schematic"], V=pv_, F=pf_))
    A = np.concatenate([V["asc"][V["asc"][:, 1] < V["asc"][:, 1].max() - 18], V["pt"][V["pt"][:, 1] < V["pt"][:, 1].max() - 4]])
    Bset = np.concatenate([V["la"], V["svc"][V["svc"][:, 1] < V["ra"][:, 1].max() + 14]])
    tA = cKDTree(Bset)
    d, j = tA.query(A)
    k = np.argmin(d + 0.0)
    # transverse sinus: the gap behind the arterial roots, in front of the atria; pick the narrowest crossing near the middle
    cand = np.argsort(d)[:200]
    mids = 0.5 * (A[cand] + Bset[j[cand]])
    tsx = mids[np.argmin(np.abs(mids[:, 0] - np.median(mids[:, 0])))]
    pin("sinus_t", tsx, [0.0, 0.3, 1.0])
    pvc = np.mean([p["p"] for p in pins if p["id"] in ("o_lspv", "o_lipv", "o_rspv", "o_ripv")], axis=0)
    LAo = P["la"]["V"][P["la"]["outer"] > 0.5]
    tl = cKDTree(LAo)
    _, i = tl.query(pvc + np.array([0, -6, -25.0]))
    pin("sinus_o", LAo[i] + np.array([0, 0, -3.0]), [0.0, -0.2, -1.0])
    return new, pins
