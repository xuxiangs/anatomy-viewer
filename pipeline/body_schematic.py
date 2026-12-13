"""Schematic vessels and nerves that the source model lacks, built from the surrounding real geometry.

Run after post_z (BODY) and split_viscera.  Writes chunk b_sch.  Coordinates: three.js mm, x to the body's left,
y up, z forward.  Every path is anchored on structures that exist in the model (bones, muscles, glands, vessels,
landmark points) and follows the textbook course; the page marks these as 示意.
"""
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:   # Windows: run in UTF-8 mode so files and console use UTF-8
    import subprocess as _sp; _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _sys.argv))
import sys, os, json
_HERE = os.path.dirname(os.path.abspath(__file__)); _BUILD = os.path.normpath(os.path.join(_HERE, "..", "src", "content"))   # shared content modules
sys.path.insert(0, _BUILD); sys.path.insert(0, _HERE)
import numpy as np
try:
    import bpy  # noqa: F401  (Blender's Python module; only mathutils is really needed)
except ImportError:
    pass
from scipy.cluster.vq import kmeans2
from schematic import tube, blob
from common_out import finalize
import body_meta

D = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else os.path.join(_HERE, "..", "data", "meshes")).replace("\\", "/").rstrip("/") + "/"
KEYS = ["b0", "z", "zx", "b_head", "b_cns", "b_abd", "b_pel", "b_back", "b_ul", "b_ll"]
P = body_meta.load_vertices(D, KEYS, lambda p: True)
LM = {}
for l in json.load(open(D + "lm_body.json")):
    LM.setdefault(l["id"][3:], np.array(l["p"], float))
for k in ("z", "zx"):
    for q in json.load(open(D + k + ".manifest.json")).get("pins", []):
        LM.setdefault(q["id"][3:], np.array(q["p"], float))
MID = float(np.median(P["b_sacrum"][:, 0]))
_FI = {}
for _k in KEYS:
    _m = json.load(open(D + _k + ".manifest.json"))
    for _p in _m["parts"]:
        _FI[_p["id"]] = (_k, _p)
_SURF = {}


def _mesh(i):
    k, p = _FI[i]; buf = open(D + k + ".bin", "rb").read()
    F = np.frombuffer(buf, dtype="<u4" if p.get("big") else "<u2", count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(int)
    return P[i], F


def _bone_field():
    """dense samples on every bone surface with outward normals (winding checked per mesh by signed volume)"""
    from scipy.spatial import cKDTree
    S_, N_, O_ = [], [], []
    for i, (k, p) in _FI.items():
        if not (p["group"].startswith("bone_") or p["group"] in ("chest", "teeth")) or "sinus_of" in i:
            continue
        V, F = _mesh(i); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2
        if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: n = -n
        nn = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9)
        cnt = int(min(40000, max(400, ar.sum() * 0.7))); rng = np.random.default_rng(1)
        t = rng.choice(len(F), cnt, p=ar / ar.sum()); u, v = rng.random(cnt), rng.random(cnt); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
        S_.append(a[t] + (b[t] - a[t]) * u[:, None] + (c[t] - a[t]) * v[:, None]); N_.append(nn[t]); O_ += [i] * cnt
    S_, N_ = np.vstack(S_), np.vstack(N_)
    return cKDTree(S_), S_, N_, np.array(O_)


BKD, BS, BN, BO = _bone_field()


def on_bone(i, g, facing, off=2.0, cos=0.45):
    """point off mm out from the surface of bone i nearest to g, among surface facing the given direction"""
    m = (BO == i) & (BN @ unit(facing) > cos)
    S_, N_ = BS[m], BN[m]; j = np.argmin(((S_ - g) ** 2).sum(1))
    return S_[j] + N_[j] * off


def bone_depth(q):
    """signed distance to the nearest bone surface (negative = inside bone), only meaningful within ~10 mm"""
    q = np.atleast_2d(q); d, j = BKD.query(q)
    sd = ((q - BS[j]) * BN[j]).sum(1)
    sd[d > 14] = 99
    return sd, BN[j]


def free_spot(g, rad=7.0, step=1.0):
    """point near g with the largest clearance from bone (centre of a fossa)"""
    g = np.asarray(g, float); ax = np.arange(-rad, rad + 0.01, step)
    G = np.array(np.meshgrid(ax, ax, ax)).reshape(3, -1).T + g
    sd, _ = bone_depth(G); sd = np.where(sd > 90, -1, sd) - np.linalg.norm(G - g, axis=1) * 0.08
    return G[np.argmax(sd)]


def deflesh(pts, clear=0.8, keep_ends=True, it=10):
    """push a path out of bone so that it keeps at least `clear` mm from the bone surface"""
    q = dens(pts, 1.0)
    for _ in range(it):
        sd, n = bone_depth(q)
        want = np.full(len(q), clear)
        if keep_ends: want[0] = want[-1] = 0.3          # ends stay where they are unless they sit inside bone
        bad = sd < want
        if not bad.any(): break
        q[bad] += n[bad] * (want[bad] - sd[bad])[:, None]
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4 if len(q) > 2 else q[1:-1]
    keep = list(range(0, len(q) - 1, 2)) + [len(q) - 1]
    return q[keep]


def surf(i, per_mm2=1.5, seed=3):
    """dense, area-weighted points on the surface of part i (the meshes are often too coarse for slicing)"""
    if i in _SURF: return _SURF[i]
    k, p = _FI[i]; buf = open(D + k + ".bin", "rb").read()
    dt = "<u4" if p.get("big") else "<u2"
    F = np.frombuffer(buf, dtype=dt, count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(int)
    V = P[i]; a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    n = int(min(60000, max(2000, ar.sum() * per_mm2)))
    rng = np.random.default_rng(seed); t = rng.choice(len(F), n, p=ar / ar.sum())
    u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    S = a[t] + (b[t] - a[t]) * u[:, None] + (c[t] - a[t]) * v[:, None]
    _SURF[i] = np.vstack([V, S]); return _SURF[i]
OUT, META, AUD = [], {}, []


def sg(s): return -1.0 if s == "r" else 1.0
def med(s): return np.array([-sg(s), 0.0, 0.0])          # toward the midline
def lat(s): return np.array([sg(s), 0.0, 0.0])           # away from the midline
def A(*v): return np.array(v, float)


def mir(p, s):
    p = np.array(p, float)
    if (p[0] - MID) * sg(s) < 0:
        p = p.copy(); p[0] = 2 * MID - p[0]
    return p


def lm(n, s): return mir(LM[n], s)
def cen(i): return P[i].mean(0)
def lo(i): return P[i].min(0)
def hi(i): return P[i].max(0)


def fr(i, s, fx, fy, fz):
    """point in the bounding box of part i: fx 0 = medial side, 1 = lateral side"""
    a, b = lo(i), hi(i)
    x = a[0] + fx * (b[0] - a[0]) if sg(s) > 0 else b[0] - fx * (b[0] - a[0])
    return A(x, a[1] + fy * (b[1] - a[1]), a[2] + fz * (b[2] - a[2]))


def near(i, g):
    v = P[i]; return v[np.argmin(((v - g) ** 2).sum(1))]


def snap(i, g, off=1.0, ref=None):
    """nearest surface point of part i to g, pushed off the surface by off (away from ref, default the part's centre)"""
    p = near(i, g); c = cen(i) if ref is None else np.asarray(ref, float)
    d = p - c; d /= np.linalg.norm(d) + 1e-9
    return p + d * off


def side_pts(i, s, minlat=4.0):
    v = P[i]; return v[(v[:, 0] - MID) * sg(s) > minlat]


def ends(i):
    v = P[i]; c = v.mean(0); _, _, vt = np.linalg.svd(v - c, full_matrices=False); t = (v - c) @ vt[0]
    return v[t < np.percentile(t, 3)].mean(0), v[t > np.percentile(t, 97)].mean(0)


def centerline(i, n=14, start=None):
    v = P[i]
    np.random.seed(1)
    C, _ = kmeans2(v, min(n, max(2, len(v) // 8)), minit="++", seed=1)
    C = C[np.isfinite(C).all(1)]
    st = C[np.argmin(((C - start) ** 2).sum(1))] if start is not None else C[0]
    order, left = [st], [c for c in C if not np.allclose(c, st)]
    while left:
        j = int(np.argmin([np.linalg.norm(c - order[-1]) for c in left]))
        order.append(left.pop(j))
    return np.array(order)


def at_y(i, y):
    v = P[i]; m = np.abs(v[:, 1] - y) < 2.5
    return v[m].mean(0) if m.any() else near(i, A(v[:, 0].mean(), y, v[:, 2].mean()))


def add(pid, grp, zh, en, d, paths, r=1.0, r_end=None, s=None, blobs=(), meshes=(), tail="原始数据里没有这一结构，这里按周围结构推算出示意走行。", clear=None):
    """paths: list of point lists (each becomes a tube); blobs: (centre, axes) ellipsoids (ganglia); one part per call"""
    Vs, Fs, n = [], [], 0
    cl = CLEAR.get(pid, 1.0) if clear is None else clear
    paths = [deflesh(np.array(p_, float), cl + r) if (len(p_) >= 2 and cl is not False) else p_ for p_ in paths]
    blobs = [(c_ + (lambda sd_n: sd_n[1][0] * max(0.0, max(np.linalg.norm(a_) for a_ in ax_) + 1.0 - sd_n[0][0]))(bone_depth(c_)), ax_) for c_, ax_ in blobs]
    for pts in paths:
        pts = np.array(pts, float)
        if len(pts) < 2:
            continue
        V, F = tube(pts, r, r_end if r_end is not None else r * 0.75, ring=8, step=1.2, flare=0.0 if grp.startswith(("cond", "lymph")) else 0.55, flare_len=max(3.0, 3.5 * r))
        Vs.append(V); Fs.append(F + n); n += len(V)
    for c_, ax_ in blobs:
        V, F = blob(c_, ax_, 12, 8)
        Vs.append(np.asarray(V, float)); Fs.append(np.asarray(F) + n); n += len(V)
    for V, F in meshes:
        Vs.append(np.asarray(V, float)); Fs.append(np.asarray(F) + n); n += len(V)
    full = pid + ("_" + s if s else "")
    AUD.append((full, grp, [np.array(p_, float) for p_ in paths if len(p_) >= 2]))
    OUT.append(dict(id=full, group=grp, src=["schematic"], V=np.vstack(Vs), F=np.vstack(Fs)))
    side = {"r": "（右）", "l": "（左）"}.get(s, "")
    META[full] = dict(zh=zh + side, en=en + ({"r": ", right", "l": ", left"}.get(s, "")), d=d + tail)


def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)


# minimum clearance from bone for nerves and vessels that run in the scalp or on bone (mm, added to the tube radius)
CLEAR = {"s_supraorbital_n": 2.5, "s_supratrochlear_n": 2.5, "s_greater_occipital_n": 4.0, "s_lesser_occipital_n": 3.5, "s_post_auric_a": 3.0,
         "s_auriculotemporal_n": 2.5, "s_fn_temp": 2.5, "s_fn_zyg": 2.0, "s_fn_mand": 2.0, "s_supraclavicular_n": 2.0, "s_lateral_sacral_a": 0.6,
         "s_cervical_symp_trunk": 0.6, "s_lumbar_symp_trunk": 0.8, "s_deep_circumflex_iliac_a": 1.2}


def slab(outer, inner):
    """closed thin sheet from two (n_along x n_across x 3) grids: outer surface, inner surface and the four edges"""
    outer = np.asarray(outer, float); inner = np.asarray(inner, float)
    na, nc = outer.shape[:2]
    V = np.vstack([outer.reshape(-1, 3), inner.reshape(-1, 3)]); off = na * nc
    idx = lambda i, j: i * nc + j
    F = []
    for i in range(na - 1):
        for j in range(nc - 1):
            a, b, c, d_ = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [[a, b, c], [a, c, d_], [a + off, c + off, b + off], [a + off, d_ + off, c + off]]
    def edge(seq):
        for (p, q) in zip(seq[:-1], seq[1:]):
            F.extend([[p, q, q + off], [p, q + off, p + off]])
    edge([idx(i, 0) for i in range(na)][::-1]); edge([idx(i, nc - 1) for i in range(na)])
    edge([idx(0, j) for j in range(nc)]); edge([idx(na - 1, j) for j in range(nc)][::-1])
    return V, np.array(F, int)


def wrap(i, axis, ang_ok, n_ang=14, off_in=0.6, off_out=2.6, sel=None, band=2.5):
    """muscle sheet laid over part i: stations along the polyline axis, angles accepted by ang_ok(dir, station)"""
    v = surf(i); v = v if sel is None else v[sel(v)]
    axis = np.asarray(axis, float); G_out, G_in = [], []
    for k, c in enumerate(axis):
        t = unit(axis[min(k + 1, len(axis) - 1)] - axis[max(k - 1, 0)])
        u = unit(np.cross(t, A(0, 1, 0)) if abs(t[1]) < 0.9 else np.cross(t, A(1, 0, 0))); w = np.cross(t, u)
        sl = v[np.abs((v - c) @ t) < band]
        if len(sl) < 8: sl = v[np.argsort(np.abs((v - c) @ t))[:40]]
        cc = sl.mean(0); d2 = sl - cc; d2 -= np.outer(d2 @ t, t)
        th = np.arctan2(d2 @ w, d2 @ u); rr = np.linalg.norm(d2, axis=1)
        dirs = [(a, np.cos(a) * u + np.sin(a) * w) for a in np.linspace(-np.pi, np.pi, 72, endpoint=False)]
        good = [a for a, dv in dirs if ang_ok(dv, cc)]
        if not good: continue
        # take the widest contiguous run of accepted angles
        gs = sorted(good); runs = [[gs[0]]]
        for a in gs[1:]:
            (runs[-1].append(a) if a - runs[-1][-1] < 0.1 else runs.append([a]))
        if len(runs) > 1 and runs[0][0] < -np.pi + 0.1 and runs[-1][-1] > np.pi - 0.1:
            runs[0] = [a - 2 * np.pi for a in runs[-1]] + runs[0]; runs.pop()
        run = max(runs, key=len); angs = np.linspace(run[0], run[-1], n_ang)
        ro, ri = [], []
        for a in angs:
            m = np.abs(np.angle(np.exp(1j * (th - a)))) < 0.35
            r_ = np.percentile(rr[m], 90) if m.sum() >= 3 else rr.max()
            dv = np.cos(a) * u + np.sin(a) * w
            ro.append(cc + dv * (r_ + off_out)); ri.append(cc + dv * (r_ + off_in))
        G_out.append(ro); G_in.append(ri)
    G_out, G_in = np.array(G_out), np.array(G_in)
    for G in (G_out, G_in):                     # light smoothing along both directions
        G[1:-1] = (G[:-2] + 2 * G[1:-1] + G[2:]) / 4
        G[:, 1:-1] = (G[:, :-2] + 2 * G[:, 1:-1] + G[:, 2:]) / 4
    return slab(G_out, G_in)


def band_mesh(p0, p1, wdir, width, thick, n=12, sag=None):
    """flat muscle band from p0 to p1, width along wdir, thickness across"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); t = unit(p1 - p0)
    wv = unit(np.asarray(wdir, float) - t * (np.asarray(wdir, float) @ t)); nv = np.cross(t, wv)
    out, inn = [], []
    for k in range(n):
        f = k / (n - 1); c = lerp(p0, p1, f) + (sag * np.sin(np.pi * f) if sag is not None else 0)
        wd = width * (0.75 + 0.25 * np.sin(np.pi * f))
        row_o, row_i = [], []
        for j in range(5):
            g = (j / 4 - 0.5) * wd
            row_o.append(c + wv * g + nv * thick / 2); row_i.append(c + wv * g - nv * thick / 2)
        out.append(row_o); inn.append(row_i)
    return slab(np.array(out), np.array(inn))
def push(p, ref, dd): p = np.asarray(p, float); return p + unit(p - np.asarray(ref, float)) * dd
def lerp(a, b, t): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t


def dens(pts, step=6.0):
    """resample a polyline at roughly even spacing"""
    pts = np.asarray(pts, float); out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(1, int(np.linalg.norm(b - a) // step))
        out += [lerp(a, b, j / k) for j in range(1, k + 1)]
    return np.array(out)


def on_surf(i, pts, off=2.0, ref=None, step=6.0, keep_ends=False):
    """densify a guide line and lay it on the surface of part i, off mm outside (away from ref or the part's centre)"""
    q = dens(pts, step); r = [snap(i, p, off, ref) for p in q]
    if keep_ends:
        r[0], r[-1] = q[0], q[-1]
    return r


def smooth(pts, k=1):
    pts = np.asarray(pts, float); out = pts.copy()
    for _ in range(k):
        out[1:-1] = (out[:-2] + out[1:-1] * 2 + out[2:]) / 4
    return out


def body_pt(i, y, s, frac_lat=0.7, band=3.0):
    """antero-lateral point on a vertebral body at height y (s side)"""
    v = P[i]; m = np.abs(v[:, 1] - y) < band
    sl = v[m]; zf = sl[:, 2].max(); body = sl[sl[:, 2] > zf - 34]
    sc = (body[:, 0] - MID) * sg(s) * frac_lat + (body[:, 2] - zf) * (1 - frac_lat)
    return body[np.argmax(sc)]


# ====================================================================== head and neck
def head(s):
    e = s and "_" + s
    eca, ica = "b_external_carotid_artery" + e, "b_internal_carotid_artery" + e
    ev = P[eca]; ylo = ev[:, 1].min()
    e0 = ev[ev[:, 1] < ylo + 4].mean(0)
    # superior thyroid artery
    tv = side_pts("thyroid", s, 8); top = tv[np.argmax(tv[:, 1])]
    add("s_sup_thyroid_a", "art_head", "甲状腺上动脉", "Superior thyroid artery",
        "颈外动脉起始处发出的第一个分支，弯向前下方到甲状腺侧叶上极，分布于甲状腺上部和喉（发出喉上动脉）。甲状腺切除结扎此动脉时要紧贴腺上极，以免损伤伴行的喉上神经外支。",
        [[e0, e0 + med(s) * 3 + A(0, -2, 6), (e0 + top) / 2 + med(s) * 2 + A(0, 0, 10), top + A(0, 6, 6), top + A(0, 1, 3)]], r=1.3, s=s)
    # lingual artery
    hv = side_pts("b_hyoid_bone", s, 10); tip = hv[np.argmax((hv[:, 0] - MID) * sg(s) - hv[:, 2] * 0.6)]
    l0 = at_y(eca, ylo + 10)
    base = A(MID + sg(s) * 12, 215, 14); tipT = A(MID + sg(s) * 7, 217, 42)
    add("s_lingual_a", "art_head", "舌动脉", "Lingual artery",
        "约平舌骨大角处起自颈外动脉，先向上内弯曲，再经舌骨舌肌深面进入舌，终支为舌深动脉，走向舌尖。分布于舌、舌下腺和口底。",
        [[l0, l0 + med(s) * 3 + A(0, 5, 4), tip + A(0, 6, 3), (tip + base) / 2 + A(0, 3, 0), base, tipT]], r=1.2, s=s)
    # posterior auricular artery
    ms = lm("Mastoid process", s)
    p0 = at_y(eca, ylo + 50)
    add("s_post_auric_a", "art_head", "耳后动脉", "Posterior auricular artery",
        "在二腹肌后腹上缘附近起自颈外动脉后壁，沿二腹肌后腹上缘向后上，经乳突与耳廓之间上行，分布于耳廓后面、腮腺和枕部头皮。",
        [[p0, p0 + lat(s) * 2 + A(0, 5, -10), ms + lat(s) * 5 + A(0, 6, 6), ms + lat(s) * 6 + A(0, 22, 8), ms + lat(s) * 6 + A(0, 40, 10)]], r=1.0, s=s)
    # facial nerve, extracranial part and its five groups of branches
    HC = A(MID, 265, -5)
    smf = lm("Styloid process of temporal bone", s) * 0.6 + ms * 0.4 + A(0, -2, 0)
    pes = snap("b_parotid_gland" + e, fr("b_parotid_gland" + e, s, 0.55, 0.45, 0.55), -3, HC)
    trunk = [smf, (smf + pes) / 2 + lat(s) * 2, pes]
    add("s_fn_trunk", "nerve_head", "面神经颅外段", "Facial nerve, extracranial part",
        "面神经出茎乳孔后，向前进入腮腺，在腺内分为上、下两干，再分成颞支、颧支、颊支、下颌缘支和颈支，呈扇形分布于面肌（腮腺丛，鹅足）。腮腺手术时要保护这些分支。",
        [trunk], r=1.4, s=s)
    msf = "b_masseteric_fascia" + e
    tf = "b_superficial_layer_of_temporal_fascia" + e
    oo = "b_orbital_part_of_orbicularis_oculi" + e
    br = {
        "temp": ("颞支", "Temporal branch of facial nerve", "越过颧弓后部向上，分布于额肌、眼轮匝肌上部和耳周肌。损伤后同侧额纹消失、不能皱额。",
                 [pes, snap(msf, pes + A(0, 22, 4), 2, HC), snap(tf, fr(tf, s, 0.8, 0.25, 0.8), 1.5, HC), snap(oo, fr(oo, s, 0.9, 0.95, 0.5), 1.2, HC),
                  snap("b_frontalis_muscle" + e, fr("b_frontalis_muscle" + e, s, 0.85, 0.35, 0.6), 1.2, HC)]),
        "zyg": ("颧支", "Zygomatic branches of facial nerve", "经颧骨表面向前上，分布于眼轮匝肌和颧肌。损伤后不能闭眼。",
                [pes, snap(msf, pes + A(0, 14, 14), 2, HC), snap("b_zygomatic_bone" + e, fr("b_zygomatic_bone" + e, s, 0.9, 0.35, 0.55), 2, HC), snap(oo, fr(oo, s, 0.85, 0.15, 0.6), 1.2, HC)]),
        "bucc": ("颊支", "Buccal branches of facial nerve", "沿腮腺管上下方向前，分布于颊肌、口轮匝肌和口周其他面肌。损伤后鼓腮漏气、食物积存于颊龈之间。",
                 [pes] + [snap(msf, q + A(0, -6, 0), 1.5, HC) for q in centerline("b_parotid_duct" + e, 6, pes)[:4]] +
                 [snap("b_bucinator" + e, fr("b_bucinator" + e, s, 0.9, 0.55, 0.75), 1.5, HC), snap("b_orbicularis_oris_muscle" + e, fr("b_orbicularis_oris_muscle" + e, s, 0.9, 0.4, 0.4), 1.2, HC)]),
        "mand": ("下颌缘支", "Marginal mandibular branch of facial nerve", "沿下颌骨下缘前行，分布于下唇诸肌和颏肌。下颌下区手术切口应在下颌骨下缘下方 1.5–2 cm 处，以免损伤此支导致口角歪斜。",
                 None),
        "cerv": ("颈支", "Cervical branch of facial nerve", "从腮腺下端穿出，在下颌角附近下行到颈部，支配颈阔肌。", None),
    }
    mv = side_pts("b_mandible", s, 30)
    ang = mv[np.argmin(mv[:, 1] * 1.0 + mv[:, 2] * 0.35)]
    low = [mv[(np.abs(mv[:, 2] - z) < 4)] for z in (ang[2] + 12, ang[2] + 28, ang[2] + 42)]
    lowpts = [q[np.argmin(q[:, 1])] + lat(s) * 3 + A(0, 3, 0) for q in low if len(q)]
    br["mand"] = br["mand"][:3] + ([pes, snap(msf, pes + A(0, -16, 6), 1.5, HC), ang + lat(s) * 4 + A(0, 6, 2)] + lowpts +
                                    [snap("b_depressor_anguli_oris" + e, fr("b_depressor_anguli_oris" + e, s, 0.8, 0.3, 0.5), 1.2, HC)],)
    pl = "platy" + e
    br["cerv"] = br["cerv"][:3] + ([pes, snap(msf, pes + A(0, -24, -2), 1.5, HC), ang + lat(s) * 3 + A(0, -10, -4), snap(pl, ang + A(sg(s) * -4, -40, 14), 1.0, A(MID, 180, -20))],)
    for k, (zh, en, d, pts) in br.items():
        add("s_fn_" + k, "nerve_head", "面神经" + zh, en, d, [pts], r=0.8, s=s)
    # auriculotemporal nerve: behind the mandibular condyle, then up with the superficial temporal artery
    pd = ends("b_posterior_division_of_mandibular_nerve" + e)
    pd_top = pd[0] if pd[0][1] > pd[1][1] else pd[1]
    sta = centerline("b_superficial_temporal_artery" + e, 16, A(MID + sg(s) * 50, 270, -22))
    sta = [q for q in sta if q[1] < 330][:6]
    add("s_auriculotemporal_n", "nerve_head", "耳颞神经", "Auriculotemporal nerve",
        "下颌神经后干的分支，以两根夹持脑膜中动脉，向后绕下颌颈内侧，穿腮腺上部，在外耳门前方伴颞浅血管上行，分布于颞区皮肤，并把来自耳神经节的副交感纤维带到腮腺。",
        [[pd_top, pd_top + A(0, -4, -12), pd_top + lat(s) * 18 + A(0, -6, -18)] + [q + A(0, 0, -3) for q in sta]], r=0.8, s=s)
    # supra-orbital and supratrochlear nerves: under the orbital roof, out through the notch, up the forehead on the periosteum
    so = lm("(Supra-orbital notch)", s)
    fb = "b_frontal_bone"
    fwd, down = A(0, 0, 1), A(0, -1, 0)
    def forehead(p0, heights, drift):
        return [on_bone(fb, p0 + A(0, h, 6) + lat(s) * (drift * h), fwd + A(0, 0.25 * h / 40, 0), 2.2) for h in heights]
    def orbit(p0):
        return [on_bone(fb, p0 + A(0, -4, -dz), down, 2.0) for dz in (26, 17, 9)]
    rim = so + A(0, 0.5, 2.5)
    fh = forehead(so, (8, 20, 34, 50, 66), 0.06)
    add("s_supraorbital_n", "nerve_head", "眶上神经", "Supra-orbital nerve",
        "眼神经的额神经终支，在眶顶下方前行，经眶上切迹（孔）出眶，在额肌深面上行，分支分布于上睑和额顶部皮肤。眶上切迹处有压痛是三叉神经第一支病变的体征。",
        [orbit(so) + [rim] + fh, [fh[1], on_bone(fb, so + A(0, 40, 6) + med(s) * 10, fwd, 2.2), on_bone(fb, so + A(0, 62, 2) + med(s) * 14, fwd + A(0, 0.4, 0), 2.2)]], r=0.9, s=s, clear=0.6)
    st = so + med(s) * 13 + A(0, -2, 0)
    add("s_supratrochlear_n", "nerve_head", "滑车上神经", "Supratrochlear nerve",
        "额神经的分支，在滑车上方出眶，分布于上睑内侧和额部内侧皮肤。",
        [orbit(st) + [st + A(0, 1, 3)] + forehead(st, (8, 20, 34, 46), 0.0)], r=0.7, s=s, clear=0.6)
    # cervical plexus: cutaneous branches emerge at the midpoint of the posterior border of sternocleidomastoid
    sc = "scm" + e
    a0, a1 = ends(sc)
    mast_end, sternal_end = (a0, a1) if a0[1] > a1[1] else (a1, a0)
    ax = sternal_end - mast_end

    def scm_at(t, post=True):
        v = P[sc]; tt = ((v - mast_end) @ ax) / (ax @ ax); sl = v[np.abs(tt - t) < 0.05]
        if post:
            return sl[np.argmax((sl[:, 0] - MID) * sg(s) * 0.6 - sl[:, 2] * 0.8)]
        return sl[np.argmax((sl[:, 0] - MID) * sg(s))]
    erb = scm_at(0.5) + lat(s) * 2
    NC = A(MID, 180, -25)
    add("s_lesser_occipital_n", "nerve_head", "枕小神经", "Lesser occipital nerve",
        "颈丛皮支（C2），自胸锁乳突肌后缘中点浅出后，沿该肌后缘上行，分布于枕部和耳廓背面上部的皮肤。",
        [[erb, scm_at(0.38) + lat(s) * 2, scm_at(0.22) + lat(s) * 2, ms + lat(s) * 6 + A(0, 18, -14), ms + lat(s) * 4 + A(0, 42, -22)]], r=0.7, s=s)
    add("s_great_auricular_n", "nerve_head", "耳大神经", "Great auricular nerve",
        "颈丛最大的皮支（C2、C3），自胸锁乳突肌后缘中点浅出，越过该肌表面向耳垂方向上行，分布于耳廓及腮腺区皮肤。可作神经移植的供体。",
        [[erb, snap(sc, scm_at(0.42, False), 1.5, NC), snap(sc, scm_at(0.3, False), 1.5, NC), snap(sc, scm_at(0.18, False), 1.5, NC),
          snap("b_parotid_gland" + e, fr("b_parotid_gland" + e, s, 0.9, 0.1, 0.4), 1.5, HC)]], r=0.8, s=s)
    tcx = [snap(sc, scm_at(0.52, False) + A(0, 0, 8), 1.5, NC), snap(pl, A(MID + sg(s) * 18, erb[1] - 4, 30), 1.0, NC)]
    add("s_transverse_cervical_n", "nerve_head", "颈横神经", "Transverse cervical nerve",
        "颈丛皮支（C2、C3），自胸锁乳突肌后缘中点浅出，横过该肌表面向前，分布于颈前部皮肤。", [[erb] + tcx], r=0.7, s=s)
    cl = "clav" + e
    c0, c1 = ends(cl)
    med_end, lat_end = (c0, c1) if abs(c0[0] - MID) < abs(c1[0] - MID) else (c1, c0)
    sup = []
    for t in (0.15, 0.5, 0.85):
        q = med_end + (lat_end - med_end) * t
        sup.append([erb, erb + (q - erb) * 0.5 + A(0, 0, 4), q + A(0, 2, 10), q + A(0, -14, 14)])
    add("s_supraclavicular_n", "nerve_head", "锁骨上神经", "Supraclavicular nerves",
        "颈丛皮支（C3、C4），自胸锁乳突肌后缘中点浅出，分内侧、中间、外侧三支，越过锁骨分布于颈侧部、胸壁上部和肩部皮肤。", sup, r=0.7, s=s)
    # ansa cervicalis
    hyp = centerline("b_hypoglossal_nerve_xii" + e, 16, A(MID + sg(s) * 15, 280, -40))
    hx = hyp[np.argmin([np.linalg.norm(q - e0) for q in hyp])]
    ij = "ijv" + e
    ant = lambda y: at_y(ij, y) + A(0, 0, 9) + med(s) * 3
    latv = lambda y: at_y(ij, y) + lat(s) * 8
    add("s_ansa_cervicalis", "nerve_head", "颈袢", "Ansa cervicalis",
        "由第 1 颈神经的纤维随舌下神经走行后分出的上根（舌下神经降支），沿颈动脉鞘表面下降，与第 2、3 颈神经组成的下根在环状软骨平面合成神经袢，发支支配舌骨下肌群。",
        [[hx, ant(hx[1] - 15), ant(190), ant(175), at_y(ij, 168) + A(0, 0, 4) + lat(s) * 5, latv(185), latv(205), A(MID + sg(s) * 22, 232, -36)]], r=0.7, s=s)
    # superior laryngeal nerve
    vg = "vagus" + e
    v0 = at_y(vg, 262)
    tipH = tip + A(0, -2, 2)
    th = lm("Superior horn of thyroid cartilage", s)
    ct = "b_straight_part_of_cricothyroid_muscle" + e
    add("s_sup_laryngeal_n", "nerve_head", "喉上神经", "Superior laryngeal nerve",
        "迷走神经在颈部的分支，沿颈内动脉内侧下行，在舌骨大角处分为内、外两支：内支伴喉上动脉穿甲状舌骨膜，分布于声门裂以上的喉黏膜；外支伴甲状腺上动脉下行，支配环甲肌。",
        [[v0, v0 + med(s) * 6 + A(0, -18, 6), tipH], [tipH, th + med(s) * 6 + A(0, 3, 8), th + med(s) * 12 + A(0, 0, 10)],
         [tipH, th + A(0, -6, 6), cen(ct) + lat(s) * 3]], r=0.7, s=s)
    # greater occipital nerve
    oic = "b_obliquus_inferior_capitis_muscle" + e
    o0 = fr(oic, s, 0.5, 0.0, 0.5) + A(0, -3, 0)
    eop = LM["External occipital protuberance"]
    q1 = eop + lat(s) * 25
    ob = "b_occipital_bone"
    add("s_greater_occipital_n", "nerve_head", "枕大神经", "Greater occipital nerve",
        "第 2 颈神经后支的皮支，在头下斜肌下缘浅出，绕过该肌向上，穿头半棘肌和斜方肌腱，在枕外隆凸外侧约 2.5 cm 处达皮下，伴枕动脉分布于枕部和颅顶皮肤。枕大神经痛的压痛点在此。",
        [[o0, o0 + A(0, 14, -16), q1 + A(0, -10, -14), q1 + A(0, 4, -6), snap(ob, q1 + A(0, 38, 0), 3, A(MID, 300, -40)), snap(ob, q1 + A(sg(s) * 6, 70, 10), 3, A(MID, 300, -40))]], r=0.8, s=s)


def brain_veins():
    ss = P["b_straight_sinus"]; front = ss[np.argmax(ss[:, 2])]
    cc = P["b_corpus_callosum"]; spl = cc[cc[:, 2] < cc[:, 2].min() + 8]; spl_u = spl[np.argmin(spl[:, 1])] + A(0, -3, 0)
    add("s_great_cerebral_v", "vein_head", "大脑大静脉", "Great cerebral vein",
        "由两侧大脑内静脉在胼胝体压部下方汇合而成，短而粗，向后注入直窦，收集大脑深部（基底核、间脑、脉络丛）的静脉血。",
        [[spl_u + A(0, 0, 6), spl_u + A(0, -1, -2), (spl_u + front) / 2 + A(0, 2, 0), front]], r=2.2)
    tv = P["b_third_ventricle"]
    for s in ("r", "l"):
        pts = [spl_u + A(sg(s) * 3, 0, 6)]
        for z in np.linspace(tv[:, 2].min() + 6, tv[:, 2].max() - 6, 5):
            sl = tv[np.abs(tv[:, 2] - z) < 3]
            pts.append(A(MID + sg(s) * 3, sl[:, 1].max() + 2, z))
        add("s_internal_cerebral_v", "vein_head", "大脑内静脉", "Internal cerebral vein",
            "由丘纹静脉和脉络丛静脉在室间孔后方合成，沿第三脑室顶向后走行，两侧在胼胝体压部下方合成大脑大静脉。", [pts], r=1.3, s=s)


# ====================================================================== abdomen
def stomach_curves(nb=72):
    """greater and lesser curvature of the stomach traced by polar sampling in its own plane"""
    st = P["stomach"]; c = st.mean(0)
    _, _, vt = np.linalg.svd(st - c, full_matrices=False)
    U, V = vt[0], vt[1]
    C = (LM["Cardia"] + A(-42, -158, 26)) / 2
    S2 = np.c_[(st - c) @ U, (st - c) @ V]; C2 = np.array([(C - c) @ U, (C - c) @ V])
    d = S2 - C2; th = np.arctan2(d[:, 1], d[:, 0]); r = np.hypot(d[:, 0], d[:, 1])
    G = {}
    for a in np.linspace(-np.pi, np.pi, nb, endpoint=False):
        m = np.abs(np.angle(np.exp(1j * (th - a)))) < np.pi / nb
        if m.sum() >= 5:
            G[int(round(np.degrees(a)))] = st[m][np.argmax(r[m])]
    return G, C


def gc(G, a0, a1, step=5):
    ks = [k for k in sorted(G) if min(a0, a1) <= k <= max(a0, a1)]
    if a0 > a1: ks = ks[::-1]
    return [G[k] for k in ks]


def abdomen():
    G, Cst = stomach_curves()
    sc = cen("stomach")
    out = lambda p, dd=3.5: push(p, Cst, dd)
    # ---- right gastric artery and the lesser-curvature branch of the left gastric artery: lesser curvature arcade
    ph = P["b_proper_hepatic_artery"]; rg0 = ph[np.argmin(((ph - A(-55, -143, 38)) ** 2).sum(1))]
    pyl = A(-41, -148, 24); inc = LM["Angular incisure"]; lcl = LM["Lesser curvature of stomach"]
    lga = P["b_left_gastric_artery"]; lga_end = lga[np.argmax(lga[:, 1] * 0.3 + lga[:, 2])]
    porta = LM["Porta hepatis"]
    meet = snap("stomach", (lcl + inc) / 2, 0.0)
    lc = lambda pts: [push(snap("stomach", p, 0.0), porta, 3.0) for p in dens(pts, 5)]
    add("s_right_gastric_a", "art_abd", "胃右动脉", "Right gastric artery",
        "多起自肝固有动脉（也可起自肝总动脉），在小网膜内下行到幽门上缘，再沿胃小弯向左，与胃左动脉吻合成胃小弯动脉弓，分布于幽门和胃小弯附近的胃壁。",
        [[rg0, rg0 + A(0, -4, -4)] + lc([pyl + A(-2, 4, 0), pyl, inc, meet])], r=1.1, s=None)
    add("s_left_gastric_a_lc", "art_abd", "胃左动脉沿胃小弯的分支", "Left gastric artery, branches along the lesser curvature",
        "胃左动脉到贲门附近发出食管支后折向右下，在小网膜两层之间沿胃小弯走行，沿途向胃前、后壁发支，末端与胃右动脉吻合成胃小弯动脉弓。胃溃疡出血常来自这一动脉弓。",
        [[lga_end] + lc([lga_end + A(0, -4, 6), lcl, meet])], r=1.2)
    # ---- left gastric (coronary) vein
    pv = P["b_hepatic_portal_vein"]; pv0 = pv[np.argmin(pv[:, 1])] + A(0, 6, 2)
    eso = "eso"
    e1 = push(at_y(eso, -86), at_y(eso, -86) + A(0, 0, -20), 4); e2 = push(at_y(eso, -72), at_y(eso, -72) + A(0, 0, -20), 4)
    card = snap("stomach", LM["Cardia"], 3.0)
    lgv = [pv0, pv0 + A(4, 6, 6)] + [q + A(-4, 2, -1) for q in centerline("b_left_gastric_artery", 6, A(-16, -135, 9))[1:]] + [card]
    add("s_left_gastric_v", "vein_abd", "胃左静脉", "Left gastric vein",
        "又称胃冠状静脉。收集胃小弯两侧胃壁和食管下段的静脉血，与胃左动脉伴行至贲门，再转向右下，在小网膜后方注入肝门静脉（也可注入脾静脉）。在贲门处与食管静脉相交通，门静脉高压时血液经此逆流，形成食管胃底静脉曲张，破裂可致大出血。",
        [lgv + [e1, e2], [lgv[-2]] + lc([lga_end + A(-2, -4, 6), lcl + A(-3, -2, 0)])], r=1.6, r_end=1.1)
    # ---- gastro-omental arteries along the greater curvature, with the veins of the model
    gda = P["b_gastroduodenal_artery"]; g1 = gda[np.argmin(gda[:, 1])]
    rgev = [A(-48, -168, 46), A(-34, -173, 53), A(-14, -174, 52), A(5, -174, 44), A(14, -172, 38)]
    away = lambda p, dd=3.0: push(p, near("stomach", p), dd) + A(0, -1.5, 0)
    add("s_right_gastro_omental_a", "art_abd", "胃网膜右动脉", "Right gastro-omental artery",
        "胃十二指肠动脉的终支之一，在幽门下缘进入大网膜前两层之间，沿胃大弯向左走行，与胃网膜左动脉吻合成胃大弯动脉弓，沿途向胃前、后壁和大网膜发支。",
        [[g1, g1 + A(0, -5, -6)] + [away(p) for p in rgev]], r=1.3)
    sa = P["b_splenic_artery"]; h = sa[np.argmin(((sa - A(61, -134, -14)) ** 2).sum(1))]
    lgev = [A(61, -134, -14), A(50, -141, -9), A(39, -150, -5), A(36, -155, 4), A(33, -160, 15), A(28, -164, 23), A(23, -168, 29), A(16, -171, 36)]
    add("s_left_gastro_omental_a", "art_abd", "胃网膜左动脉", "Left gastro-omental artery",
        "在脾门附近起自脾动脉，经胃脾韧带进入大网膜，沿胃大弯向右，与胃网膜右动脉吻合，分布于胃大弯左侧的胃壁和大网膜。",
        [[h, h + A(-3, -3, 3)] + [away(p) for p in lgev[1:]] + [away(A(14, -172, 38))]], r=1.2)
    # short gastric arteries: splenic hilum to the fundus through the gastrosplenic ligament
    hil = LM["Hilum of spleen"]
    sh = [sa[np.argmin(((sa - (hil + A(0, dy, 0))) ** 2).sum(1))] for dy in (6, 2, -2)]
    tg = [snap("stomach", G[k], 2.0, sc) for k in (5, 15, 25)]
    add("s_short_gastric_a", "art_abd", "胃短动脉", "Short gastric arteries",
        "3–5 支，在脾门附近起自脾动脉末端或其分支，经胃脾韧带到胃底，分布于胃底的前、后壁。脾切除时需在胃脾韧带内逐一结扎。",
        [[a, lerp(a, b, 0.4) + A(4, 4, 4), b] for a, b in zip(sh, tg)], r=0.8)
    # ---- cystic artery
    gb = "b_gallbladder"; neck = LM["Neck of gallbladder"]; fund = LM["Fundus of gallbladder"]
    c0 = ph[np.argmin(((ph - (neck + A(-6, 0, 12))) ** 2).sum(1))]
    ax = unit(fund - neck)
    sup = [snap(gb, lerp(neck, fund, t) + A(0, 14, -6), 1.2) for t in (0.1, 0.35, 0.6, 0.8)]
    inf = [snap(gb, lerp(neck, fund, t) + A(0, -14, 6), 1.2) for t in (0.1, 0.35, 0.6, 0.85)]
    nk = snap(gb, neck, 2.0)
    add("s_cystic_a", "art_abd", "胆囊动脉", "Cystic artery",
        "多起自肝右动脉，在胆囊三角（Calot 三角：胆囊管、肝总管和肝下面围成）内走向胆囊颈，分为浅支（走在胆囊游离面）和深支（走在胆囊与肝之间）。胆囊切除时要在胆囊三角内辨认并结扎此动脉，它的起点和走行变异较多。",
        [[c0, lerp(c0, nk, 0.5) + A(0, 2, 0), nk] + inf, [nk] + sup], r=0.9)
    # ---- pancreaticoduodenal arcades (anterior and posterior) on the head of the pancreas
    pa = "b_pancreas"; hc = A(-45, -185, 5)
    ant = lambda p: snap(pa, p, 1.6, hc)
    ipd = P["b_inferior_pancreaticoduodenal_artery"]; i0 = ipd.mean(0)
    jA = ant(A(-54, -207, 22)); gtop = gda[np.argmax(gda[:, 1])]
    add("s_sup_pancreaticoduodenal_a", "art_abd", "胰十二指肠上前、后动脉", "Anterior and posterior superior pancreaticoduodenal arteries",
        "均起自胃十二指肠动脉：前支在胰头前面、后支在胰头后面，沿十二指肠降部与胰头之间的沟下行，分别与胰十二指肠下前、后动脉吻合，形成胰头前、后动脉弓，分布于胰头和十二指肠。胰十二指肠切除术需处理这两个动脉弓。",
        [[g1, g1 + A(-4, -5, -12), A(-62, -172, 32)] + [ant(p) for p in (A(-63, -181, 23), A(-64, -195, 22))] + [jA],
         [gtop, gtop + A(-6, 2, -14), A(-56, -145, 4), A(-58, -148, -12)] + [snap(pa, p, 1.6, hc) for p in (A(-60, -165, -15), A(-65, -182, -13), A(-61, -198, -8))] + [snap(pa, A(-52, -207, -4), 1.6, hc)]],
        r=0.9)
    add("s_inf_pancreaticoduodenal_br", "art_abd", "胰十二指肠下前、后动脉", "Anterior and posterior inferior pancreaticoduodenal arteries",
        "胰十二指肠下动脉在胰头下缘附近起自肠系膜上动脉（或第 1 空肠动脉），随即分为前、后两支，向右沿胰头前、后面走行，与胰十二指肠上前、后动脉吻合成动脉弓。",
        [[i0, i0 + A(-4, -8, 6), ant(A(-38, -205, 22)), jA], [i0, i0 + A(-4, -10, -10), snap(pa, A(-38, -203, -6), 1.6, hc), snap(pa, A(-52, -207, -4), 1.6, hc)]], r=0.8)
    # ---- jejunal and ileal arteries from the left side of the superior mesenteric artery
    sma = P["b_superior_mesenteric_artery"]
    def s_at(y):
        m = (np.abs(sma[:, 1] - y) < 3) & (sma[:, 0] < -10)
        q = sma[m]; return q[np.argmax(q[:, 0] + q[:, 2] * 0.3)]
    def loop(i, p): return snap(i, p, 1.5)
    MS = []
    def fan(y, t1, t2, i):
        s0 = s_at(y); a, b = loop(i, A(*t1)), loop(i, A(*t2)); m = lerp(s0, (a + b) / 2, 0.55) + A(0, 0, 6)
        MS.append(m)
        return [[s0, lerp(s0, m, 0.5) + A(2, 0, 3), m, lerp(m, a, 0.5) + A(0, 0, 3), a], [m, lerp(m, b, 0.5) + A(0, 0, 3), b]]
    def arcades(lo, hi):
        return [[MS[k], lerp(MS[k], MS[k + 1], 0.5) + A(0, -4, 6), MS[k + 1]] for k in range(lo, hi)]
    J = fan(-212, (54, -263, 22), (8, -254, 42), "b_jejunum") + fan(-226, (16, -284, 39), (40, -298, 32), "b_jejunum") + fan(-238, (59, -319, 19), (40, -298, 32), "b_jejunum")
    J += arcades(0, 2)
    I = fan(-250, (-8, -318, 37), (30, -344, 29), "b_ileum") + fan(-262, (-39, -284, 40), (-49, -342, 29), "b_ileum") + \
        fan(-274, (-15, -379, 18), (-49, -342, 29), "b_ileum") + fan(-286, (-72, -371, 11), (-79, -307, 19), "b_ileum")
    I += arcades(3, 6) + [[MS[2], lerp(MS[2], MS[3], 0.5) + A(0, -4, 6), MS[3]]]
    add("s_jejunal_a", "art_abd", "空肠动脉", "Jejunal arteries",
        "起自肠系膜上动脉左侧壁，行于小肠系膜内，分支互相吻合成动脉弓，再由弓发出直动脉进入肠壁。空肠的动脉弓只有 1–2 级，直动脉较长，这是手术中区分空肠与回肠的依据之一。这里只画出代表性的几支。", J, r=1.2, r_end=0.8)
    add("s_ileal_a", "art_abd", "回肠动脉", "Ileal arteries",
        "起自肠系膜上动脉左侧壁（与空肠动脉合计 12–18 支），行于小肠系膜内，动脉弓可达 4–5 级，直动脉较短。回肠末段由回结肠动脉的回肠支供应。这里只画出代表性的几支。", I, r=1.1, r_end=0.7)
    # ---- middle suprarenal and inferior phrenic arteries (with superior suprarenal branches)
    ao = "b_abdominal_aorta"
    diaph = P["diaph"]
    def under(x, z):
        m = (np.abs(diaph[:, 0] - x) < 5) & (np.abs(diaph[:, 2] - z) < 5) & (diaph[:, 1] > -70)
        q = diaph[m]; return q[np.argmin(q[:, 1])] + A(0, -2, 0)
    for s in ("r", "l"):
        gl = "b_suprarenal_gland_" + s
        a0 = at_y(ao, -160) + lat(s) * 8 + A(0, 0, -3)
        hil_s = snap(gl, cen(gl) + med(s) * 30, 1.2)
        behind = A(-33, -158, -22) if s == "r" else a0 + lat(s) * 6 + A(0, 2, -10)
        add("s_mid_suprarenal_a", "art_abd", "肾上腺中动脉", "Middle suprarenal artery",
            "约在肠系膜上动脉起点平面起自腹主动脉侧壁，横行向外到肾上腺。右侧经下腔静脉后方。肾上腺的动脉有上、中、下三支，分别来自膈下动脉、腹主动脉和肾动脉。",
            [[a0, behind, lerp(behind, hil_s, 0.6) + A(0, 2, 0), hil_s]], r=0.8, s=s)
        p0 = at_y(ao, -127) + lat(s) * 7 + A(0, 0, -4)
        x1 = MID + sg(s) * 26; x2 = MID + sg(s) * 50; x3 = MID + sg(s) * 75
        crus = A(x1, -100, -40) if s == "r" else A(x1, -100, -42)
        dome = [under(x2, -30), under(x3, -25)]
        top_gl = P[gl][np.argmax(P[gl][:, 1])]
        if s == "r":       # the model has the right inferior phrenic artery (infpha): only its superior suprarenal branches are added
            ip = P["infpha"]; seg = ip[(ip[:, 1] < -100) & (ip[:, 1] > -128)]
            o_ = seg[np.argmin(((seg - top_gl) ** 2).sum(1))]
            add("s_sup_suprarenal_a", "art_abd", "肾上腺上动脉", "Superior suprarenal arteries",
                "起自膈下动脉，常为数支细小动脉，向下进入肾上腺上部。肾上腺的动脉有上、中、下三组，分别来自膈下动脉、腹主动脉和肾动脉，在腺被膜下吻合。",
                [[o_, lerp(o_, top_gl, 0.5) + lat(s) * 3, snap(gl, top_gl, 1.0)], [o_, lerp(o_, top_gl, 0.55) + med(s) * 4, snap(gl, top_gl + med(s) * 8 + A(0, -4, 0), 1.0)]], r=0.6, s=s)
            continue
        add("s_inf_phrenic_a", "art_abd", "膈下动脉", "Inferior phrenic artery",
            "在膈的主动脉裂孔稍下方起自腹主动脉（或腹腔干），沿膈脚向外上，到膈下面分为前、后支分布于膈；左侧经食管后方，右侧经下腔静脉后方（右侧由原始数据给出）。沿途发出数支肾上腺上动脉到肾上腺。",
            [[p0, p0 + A(sg(s) * 3, 8, -10), crus] + dome + [dome[-1] + A(sg(s) * 12, 0, 14)], [dome[-1], dome[-1] + A(sg(s) * 10, -2, -22)],
             [crus, lerp(crus, top_gl, 0.5) + lat(s) * 4, snap(gl, top_gl, 1.2)]], r=0.9, s=s)
    # ---- coeliac ganglia, lumbar and sacral sympathetic trunk, superior hypogastric plexus
    ct = P["b_coeliac_trunk"]; ct0 = ct[np.argmin(ct[:, 1])]
    sma0 = sma[np.argmax(sma[:, 1])]
    for s in ("r", "l"):
        gc_ = at_y(ao, -150) + lat(s) * 15 + A(0, 0, 4)
        sn = P["symn_" + s] if ("symn_" + s) in P else None
        lowa = sn[sn[:, 1] < -108]; spl0 = lowa[np.argmax(lowa[:, 2])]
        add("s_coeliac_ganglion", "nerve_abd", "腹腔神经节", "Coeliac ganglion",
            "成对，位于腹腔干根部两侧、膈脚前方，形状不规则。接受内脏大神经（节前纤维在此换元），发出的节后纤维与迷走神经的分支共同组成腹腔丛，随腹腔干、肠系膜上动脉和肾动脉的分支分布于腹腔器官。下部常分出主动脉肾节。上腹部癌痛可做腹腔神经丛阻滞。",
            [[spl0, spl0 + A(0, -8, 14), A(gc_[0] + sg(s) * 4, -138, -24), gc_ + A(0, 6, -2)], [gc_, lerp(gc_, ct0, 0.5) + A(0, 0, 4), ct0 + lat(s) * 3],
             [gc_, gc_ + A(0, -14, 0), sma0 + lat(s) * 4 + A(0, -6, 0)]], r=0.8, s=s,
            blobs=[(gc_, [A(5, 0, 0), A(0, 10, 0), A(0, 0, 3.5)])])
    symp = {}
    for s in ("r", "l"):
        st_ = P["symt_" + s]; t0 = st_[np.argmin(st_[:, 1])]
        vs = ["l1", "b_vertebra_l2", "b_vertebra_l3", "b_vertebra_l4", "b_vertebra_l5"]
        pts = [t0]
        for v in vs:
            yb = cen(v)[1]
            pts.append(body_pt(v, yb + 4, s, 0.62) + lat(s) * 2.5 + A(0, 0, 2.5))
        sac = P["b_sacrum"]; ys = np.linspace(-322, -400, 5)
        spts = []
        for y in ys:
            sl = sac[(np.abs(sac[:, 1] - y) < 2.5) & ((sac[:, 0] - MID) * sg(s) > 9) & ((sac[:, 0] - MID) * sg(s) < 16)]
            spts.append(sl[np.argmax(sl[:, 2])] + A(0, 0, 3))
        symp[s] = (pts, spts)
        gang = [(q + A(0, 2, 0), [A(2.5, 0, 0), A(0, 4.5, 0), A(0, 0, 2.5)]) for q in pts[1:]]
        add("s_lumbar_symp_trunk", "nerve_abd", "腰交感干", "Lumbar sympathetic trunk",
            "胸交感干穿膈后的延续，位于腰椎体前外侧、腰大肌内侧缘，右侧被下腔静脉遮盖，左侧与腹主动脉左缘相邻。通常有 4–5 个腰神经节，发出腰内脏神经参加腹主动脉丛和上腹下丛。腰交感神经节切除或阻滞可用于下肢血管痉挛性疾病。",
            [pts + [spts[0]]], r=1.0, s=s, blobs=gang)
        add("s_sacral_symp_trunk", "nerve_pel", "骶交感干", "Sacral sympathetic trunk",
            "位于骶骨前面、骶前孔内侧，一般有 2–3 个骶神经节（数目有变异），向下两侧干逐渐靠拢，在尾骨前方汇合于奇神经节。节后纤维随骶神经分布于下肢和会阴的血管、汗腺和立毛肌。",
            [[spts[0]] + spts[1:]], r=0.8, s=s, blobs=[(q, [A(2, 0, 0), A(0, 3.5, 0), A(0, 0, 2)]) for q in spts[1:4]])
    co = P["b_coccyx"]; imp = co[np.argmax(co[:, 2] + co[:, 1] * 0.3)] + A(0, 0, 3)
    imp[0] = MID
    add("s_ganglion_impar", "nerve_pel", "奇神经节", "Ganglion impar",
        "左右骶交感干在尾骨前方汇合而成的单个神经节，是交感干的最下端。会阴部顽固性疼痛可在此做神经节阻滞。",
        [[symp["r"][1][-1], imp, symp["l"][1][-1]]], r=0.7, blobs=[(imp, [A(3, 0, 0), A(0, 2.5, 0), A(0, 0, 2)])])
    # superior hypogastric plexus and hypogastric nerves
    prom = LM["Promontory"]
    sh0 = at_y(ao, -255) + A(0, 0, 4); sh1 = prom + A(0, 6, 9)
    rc = P["b_rectum"]; rs = rc[np.abs(rc[:, 1] + 418) < 4]
    ihp = {s: A(MID + sg(s) * (abs(rs[:, 0] - MID).max() + 9), -418, rs[:, 2].mean() + 4) for s in ("r", "l")}
    add("s_sup_hypogastric_plexus", "nerve_pel", "上腹下丛和腹下神经", "Superior hypogastric plexus and hypogastric nerves",
        "上腹下丛位于第 5 腰椎体和骶岬前方、两髂总动脉之间，由腹主动脉丛向下延续并接受腰内脏神经。向下分为左、右腹下神经，沿骶骨前外侧下行，加入两侧的下腹下丛。手术损伤此丛可致男性射精障碍。",
        [[sh0, lerp(sh0, sh1, 0.5) + A(0, 0, 3), sh1], [sh1, sh1 + A(-10, -20, -18), A(MID - 22, -385, -66), ihp["r"]],
         [sh1, sh1 + A(10, -20, -18), A(MID + 22, -385, -66), ihp["l"]]], r=1.1, r_end=0.8)
    for s in ("r", "l"):
        ih = ihp[s]
        add("s_inf_hypogastric_plexus", "nerve_pel", "下腹下丛（盆丛）", "Inferior hypogastric plexus (pelvic plexus)",
            "位于直肠两侧、精囊和膀胱底的外侧，由腹下神经（交感）和盆内脏神经（副交感，S2–S4）共同组成，发出直肠丛、膀胱丛、前列腺丛等，分布于盆腔脏器和外生殖器（包括支配勃起的海绵体神经）。直肠癌根治术应注意保护。",
            [[ih + A(0, 10, -4), ih, ih + A(sg(s) * -6, -18, 16), ih + A(sg(s) * -10, -30, 30)], [ih, ih + A(sg(s) * -12, -6, 10)], [ih, ih + A(sg(s) * -4, -24, 4)]],
            r=0.8, s=s, blobs=[(ih + A(0, -6, 4), [A(3, 0, 0), A(0, 9, 0), A(0, 0, 6)])])


# ====================================================================== pelvis and perineum
def pelvis(s):
    e = "_" + s
    R = lambda *p: mir(A(*p), s)              # right-side coordinates mirrored to side s
    ad = P["b_anterior_division_of_internal_iliac_artery" + e]; ad0 = ad[np.argmin(ad[:, 1])]
    pdv = P["b_posterior_division_of_internal_iliac_artery" + e]; pd0 = pdv[np.argmin(pdv[:, 1])]
    bl, sv, pr, rc = "b_urinary_bladder", "b_seminal_gland" + e, "b_prostate", "b_rectum"
    # umbilical artery, patent part, with superior vesical arteries
    u1, u2, u3 = R(-62, -378, -26), R(-62, -395, -8), R(-60, -405, 8)
    sv1, sv2 = snap(bl, R(-50, -418, -15), 1.5), snap(bl, R(-45, -421, 6), 1.5)
    add("s_umbilical_a", "art_pel", "脐动脉和膀胱上动脉", "Umbilical artery (patent part) and superior vesical arteries",
        "脐动脉是胎儿期髂内动脉前干的延续。出生后近段保持开放，沿盆侧壁向前，发出 2–3 支膀胱上动脉分布于膀胱上、中部（常有输精管动脉从这里发出）；远段闭锁成脐内侧韧带。",
        [[ad0, u1, u2, u3], [u2, lerp(u2, sv1, 0.5) + A(0, -2, 0), sv1], [u3, sv2]], r=1.3, r_end=0.9, s=s)
    rx = "recta" + e
    def wall(x, y):
        v = P[rx]; m = (np.abs(v[:, 1] - y) < 3) & (np.abs(v[:, 0] - x) < 5)
        q = v[m]; return q[np.argmin(q[:, 2])] + A(0, 0, -3)
    la = P["b_linea_alba"]; um = la[np.abs(la[:, 1] + 262) < 3]; umb = A(MID, -262, um[:, 2].min() - 3)
    add("s_medial_umbilical_lig", "art_pel", "脐内侧韧带", "Medial umbilical ligament",
        "脐动脉远段在出生后闭锁形成的纤维索，从膀胱外侧沿腹前壁内面向上到脐，表面的腹膜形成脐内侧襞。腹股沟内侧窝和膀胱上窝以它为界，腹腔镜疝修补时是重要标志。",
        [[u3, R(-56, -398, 24), wall(R(-46, 0, 0)[0], -372), wall(R(-38, 0, 0)[0], -332), wall(R(-31, 0, 0)[0], -296), umb + A(sg(s) * 2, 0, 0)]], r=0.9, r_end=0.7, s=s)
    # inferior vesical artery (male)
    iv1 = snap(bl, R(-45, -442, -52), 1.5)
    add("s_inf_vesical_a", "art_pel", "膀胱下动脉", "Inferior vesical artery",
        "男性起自髂内动脉前干，向内下到膀胱底，分布于膀胱底、精囊、前列腺和输尿管下段，常发出输精管动脉。女性常由阴道动脉代替。",
        [[ad0, R(-53, -392, -46), R(-50, -420, -52), iv1], [R(-50, -420, -52), snap(sv, cen(sv), 1.2)], [iv1, snap(pr, R(-38, -468, -42), 1.2)]], r=1.0, s=s)
    # middle rectal artery
    mr = snap(rc, R(-46, -436, -74), 1.5)
    add("s_middle_rectal_a", "art_pel", "直肠下动脉（直肠中动脉）", "Middle rectal artery",
        "国内教材称直肠下动脉，国际解剖学名词称直肠中动脉。起自髂内动脉前干（也可起自阴部内动脉），在盆膈上方向内到直肠下部的侧壁，与直肠上动脉和肛动脉吻合，分布于直肠下部，男性还分支到精囊和前列腺。",
        [[ad0, R(-52, -385, -56), R(-52, -410, -68), mr], [mr, snap(rc, R(-45, -422, -74), 1.5)], [mr, snap(rc, R(-44, -450, -72), 1.5)]], r=1.0, s=s)
    # inferior rectal artery and nerve across the ischio-anal fossa to the anal canal
    ipa = P["b_internal_pudendal_artery" + e]; ia0 = ipa[np.argmin(np.abs(ipa[:, 1] + 452) + 0.0)]
    eas = "b_external_anal_sphincter" + e
    add("s_inf_rectal_a", "art_pel", "肛动脉", "Inferior rectal artery",
        "国际解剖学名词称直肠下动脉（注意与国内教材中起自髂内动脉的“直肠下动脉”区分）。在阴部管内起自阴部内动脉，穿过坐骨肛门窝的脂肪向内到肛管，分布于肛门外括约肌、肛管下部和肛周皮肤。坐骨肛门窝脓肿切开时可能遇到。",
        [[ia0, lerp(ia0, cen(eas), 0.5) + A(0, -4, 0), snap(eas, R(-36, -478, -80), 1.2)], [lerp(ia0, cen(eas), 0.5) + A(0, -4, 0), snap(eas, R(-34, -486, -86), 1.2)]], r=0.8, s=s)
    pn = P["b_pudendal_nerve" + e]; pn0 = pn[np.argmin(np.abs(pn[:, 1] + 442) + np.abs(pn[:, 2] + 92) * 0.3)]
    add("s_inf_rectal_n", "nerve_pel", "肛神经", "Inferior rectal nerve",
        "又称直肠下神经。阴部神经在阴部管内的分支，伴肛动脉穿过坐骨肛门窝，支配肛门外括约肌，并分布于肛管齿状线以下和肛周皮肤，所以齿状线以下的病变（外痔、肛裂）疼痛明显。",
        [[pn0, lerp(pn0, cen(eas), 0.5) + A(0, -3, 2), snap(eas, R(-33, -481, -88), 1.2)]], r=0.7, s=s)
    # dorsal nerve of the penis along the dorsal artery
    da = centerline("b_dorsal_artery_of_penis" + e, 8, R(-56, -478, -54))
    da = [q for q in da if q[2] > -12]
    p_end = pn[np.argmax(pn[:, 2])]
    add("s_dorsal_n_penis", "nerve_pel", "阴茎背神经", "Dorsal nerve of penis",
        "阴部神经的终支，经尿生殖膈到阴茎背面，在阴茎背动脉的外侧前行直到阴茎头，分布于阴茎的皮肤、包皮和阴茎头，是阴茎最主要的感觉神经。包皮环切的阴茎背神经阻滞即在阴茎根部阻滞此神经。",
        [[p_end] + [q + lat(s) * 3 + A(0, 1.5, 0) for q in da]], r=0.7, s=s)
    # lateral sacral arteries
    sac = "b_sacrum"; scn = A(MID, -380, -70)
    ls = [snap(sac, R(-38, y, -80), 2.2, scn + A(0, 0, -60)) for y in (-366, -382, -398, -412)]
    stubs = [[q, q + A(sg(s) * 1.5, 0, -6)] for q in ls[:3]]
    add("s_lateral_sacral_a", "art_pel", "骶外侧动脉", "Lateral sacral arteries",
        "起自髂内动脉后干，分上、下两支，沿骶骨盆面骶前孔内侧下行，发支经骶前孔进入骶管，分布于骶管内结构，再穿骶后孔分布于骶骨背面的肌和皮肤；与骶正中动脉吻合。",
        [[pd0, R(-47, -358, -55)] + ls] + stubs, r=0.8, s=s)
    # circumflex iliac arteries
    ea = "b_external_iliac_artery" + e; fa = "b_femoral_artery" + e
    asis = lm("Anterior superior iliac spine", s); hb = "b_hip_bone" + e; pin = A(MID, -330, -20)
    e0 = at_y(ea, -386)
    crest = [snap(hb, R(-133, -330, 8), -2.5, pin), snap(hb, R(-135, -310, -10), -2.5, pin), snap(hb, R(-128, -292, -32), -2.5, pin), snap(hb, R(-119, -284, -46), -2.5, pin)]
    add("s_deep_circumflex_iliac_a", "art_pel", "旋髂深动脉", "Deep circumflex iliac artery",
        "在腹股沟韧带稍上方起自髂外动脉，沿腹股沟韧带深面向外上到髂前上棘，再沿髂嵴内唇向后，分布于髂肌和腹壁肌；在髂前上棘附近发出升支上行于腹内斜肌和腹横肌之间。髂骨瓣移植以它为蒂。",
        [[e0, e0 + lat(s) * 10 + A(0, 2, 6), lerp(e0, asis, 0.5) + A(0, 0, -10), asis + med(s) * 6 + A(0, 0, -10)] + crest,
         [asis + med(s) * 6 + A(0, 0, -10), asis + med(s) * 10 + A(0, 22, 6), asis + med(s) * 16 + A(0, 50, 12)]], r=1.1, r_end=0.8, s=s)
    f0 = at_y(fa, -412)
    add("s_superficial_circumflex_iliac_a", "art_pel", "旋髂浅动脉", "Superficial circumflex iliac artery",
        "在腹股沟韧带下方 1–2 cm 处起自股动脉，穿阔筋膜后在浅筋膜内沿腹股沟韧带下方向外上走向髂前上棘，分布于该区的皮肤和浅淋巴结。腹股沟皮瓣即以此动脉为蒂。",
        [[f0, f0 + lat(s) * 8 + A(0, 0, 18), R(-112, -394, 34), R(-132, -364, 36), asis + A(sg(s) * -2, -6, 8)]], r=0.8, s=s)
    # inferior gluteal nerve
    gm = "b_gluteus_maximus_muscle" + e
    sc0 = R(-65, -392, -78)
    ig = [sc0, R(-74, -408, -82), R(-82, -424, -90)]
    add("s_inf_gluteal_n", "nerve_ll", "臀下神经", "Inferior gluteal nerve",
        "骶丛分支（L5–S2），伴臀下动脉经梨状肌下孔出盆，进入臀大肌深面并支配臀大肌。损伤后伸髋无力，从坐位站起和上楼困难。",
        [ig + [snap(gm, R(-106, -422, -100), -1.5), snap(gm, R(-126, -408, -106), -1.5)], [ig[-1], snap(gm, R(-108, -455, -102), -1.5), snap(gm, R(-126, -478, -108), -1.5)]], r=0.9, s=s)
    # pelvic splanchnic nerves (S2-S4) to the inferior hypogastric plexus
    rr = P["b_rectum"]; rs = rr[np.abs(rr[:, 1] + 418) < 4]
    ih = A(MID + sg(s) * (abs(rs[:, 0] - MID).max() + 9), -418, rs[:, 2].mean() + 4)
    roots = [snap(sac, R(-41, y, -70), 1.5, scn + A(0, 0, -60)) for y in (-370, -386, -401)]
    add("s_pelvic_splanchnic_n", "nerve_pel", "盆内脏神经", "Pelvic splanchnic nerves",
        "由第 2–4 骶神经前支中的副交感节前纤维组成，离开骶前孔后向前加入下腹下丛，随其分支到盆腔脏器和结肠左曲以下的肠管换元。控制排尿、排便和阴茎勃起（勃起神经）；直肠癌手术损伤可致排尿和性功能障碍。",
        [[q, lerp(q, ih, 0.5) + A(0, 0, 4), ih] for q in roots], r=0.7, s=s)


# ====================================================================== upper limb
def upper_limb(s):
    e = "_" + s
    R = lambda *p: mir(A(*p), s)
    ax = "axa" + e
    av = centerline(ax, 10, R(-108, 119, -29))
    def art(y): return av[np.argmin(np.abs(av[:, 1] - y))]
    n = unit(A(sg(s) * 0.65, 0.75, 0.0))
    d1, d2, d3 = ends("bpdsa" + e), ends("bpdma" + e), ends("bpdia" + e)
    far = lambda pr: pr[0] if abs(pr[0][0] - MID) > abs(pr[1][0] - MID) else pr[1]
    lc0 = (far(d1) + far(d2)) / 2; mc0 = far(d3)
    mn = P["b_median_nerve" + e]; mj = mn[np.argmin(((mn - R(-158, 80, -40)) ** 2).sum(1))]
    mcn = P["b_musculocutaneous_nerve" + e]; mc_top = mcn[np.argmax(mcn[:, 1])]
    lj = art(84) + n * 9 + A(0, 0, 1)
    add("s_bp_lateral_cord", "nerve_ul", "臂丛外侧束", "Lateral cord of brachial plexus",
        "由上干和中干的前股合成（C5–C7），在腋动脉第 2 段（胸小肌后方）的外侧。分出胸外侧神经，终支为肌皮神经和正中神经外侧根。肌皮神经向外下穿喙肱肌，行于肱二头肌和肱肌之间。图中包括肌皮神经穿喙肱肌之前的一段和正中神经外侧根。",
        [[lc0, art(103) + n * 8, art(93) + n * 9, lj], [lj, lj + A(sg(s) * 12, -16, 1), lerp(lj, mc_top, 0.6) + A(sg(s) * 2, 0, 0), mc_top],
         [lj, lerp(lj, mj, 0.5) + A(0, 0, -2), mj]], r=1.6, r_end=1.3, s=s)
    mce = art(91) - n * 8 + A(0, 0, -3)
    mab = P["b_medial_antebrachial_cutaneous_nerve" + e]; mab_top = mab[np.argmax(mab[:, 1])]
    add("s_bp_medial_cord", "nerve_ul", "臂丛内侧束", "Medial cord of brachial plexus",
        "由下干的前股延续而成（C8、T1），在腋动脉第 2 段的内侧。分出胸内侧神经、臂内侧皮神经和前臂内侧皮神经，终支为尺神经和正中神经内侧根。正中神经的内、外侧根夹持腋动脉合成正中神经。图中尺神经和臂内侧皮神经的起始段由原始数据给出。",
        [[mc0, art(100) - n * 7 + A(0, 0, -3), mce], [mce, lerp(mce, mj, 0.5) + A(0, 0, -3), mj], [mce, lerp(mce, mab_top, 0.5), mab_top]], r=1.5, r_end=1.2, s=s)
    # anterior interosseous artery along the anterior interosseous nerve
    ci = cen("b_common_interosseous_artery" + e)
    ain = centerline("b_anterior_interosseous_nerve_of_forearm" + e, 10, R(-241, -206, -39))
    ain = [q for q in ain if q[1] < ci[1] - 15 and q[1] > -385]
    iom = P["b_interosseous_membrane_of_forearm" + e]; ic = iom.mean(0)
    _, _, vt = np.linalg.svd(iom - ic, full_matrices=False); nrm = vt[2]
    if nrm @ (cen("b_posterior_interosseous_artery" + e) - ic) < 0: nrm = -nrm
    last = ain[-1] + A(sg(s) * 2, -4, 0)
    add("s_ant_interosseous_a", "art_ul", "骨间前动脉", "Anterior interosseous artery",
        "骨间总动脉的分支，与骨间前神经伴行，沿前臂骨间膜前面下行到旋前方肌上缘，穿骨间膜到背侧参加腕背网。沿途分布于前臂深层屈肌、桡骨和尺骨，并发出正中动脉伴正中神经下行。",
        [[ci, ci + A(0, -8, 0)] + [q + A(sg(s) * 2.5, 0, 0) for q in ain] + [last, last + nrm * 9 + A(0, -6, 0)]], r=0.9, s=s)
    # radial recurrent artery
    ra = P["b_radial_artery" + e]; r0 = ra[np.argmin(np.abs(ra[:, 1] + 218))]
    rc = P["b_radial_collateral_artery" + e]; r1 = rc[np.argmin(np.abs(rc[:, 1] + 196))]
    add("s_radial_recurrent_a", "art_ul", "桡侧返动脉", "Radial recurrent artery",
        "在桡动脉起始处稍下方发出，在肱桡肌与肱肌之间向外上返行，至肱骨外上髁前方与桡侧副动脉（来自肱深动脉）吻合，参与组成肘关节动脉网。",
        [[r0, r0 + lat(s) * 8 + A(0, 2, 3), lerp(r0, r1, 0.7) + lat(s) * 3 + A(0, 0, 3), r1]], r=0.9, s=s)
    # recurrent (thenar) branch of median nerve
    m0 = mn[np.argmin(np.abs(mn[:, 1] + 448) + np.abs(mn[:, 0] - R(-284, 0, 0)[0]) * 0.2)]
    apb, op = "b_abductor_pollicis_brevis" + e, "b_opponens_pollicis_muscle" + e
    fpb = "b_superficial_head_of_flexor_pollicis_brevis" + e
    t1 = m0 + lat(s) * 7 + A(0, -6, 3)
    add("s_median_recurrent_br", "nerve_ul", "正中神经返支（鱼际支）", "Recurrent (thenar) branch of median nerve",
        "正中神经出腕管后立即从其桡侧发出，绕屈肌支持带远侧缘返向近侧，进入鱼际，支配拇短展肌、拇对掌肌和拇短屈肌浅头。位置表浅，手掌外侧切口易伤及，损伤后拇指不能对掌。",
        [[m0, t1, t1 + lat(s) * 7 + A(0, 3, 2), snap(apb, cen(apb), -1.0)], [t1 + lat(s) * 7 + A(0, 3, 2), snap(op, cen(op), -1.0)], [t1, snap(fpb, cen(fpb), -1.0)]], r=0.7, s=s)


# ====================================================================== lower limb
def lower_limb(s):
    e = "_" + s
    R = lambda *p: mir(A(*p), s)
    fa = P["b_femoral_artery" + e]; f0 = fa[np.argmin(np.abs(fa[:, 1] + 698))]
    sn = centerline("b_saphenous_nerve" + e, 12, R(-79, -476, 19))
    sn = [q for q in sn if -860 < q[1] < -725]
    pa_ = P["b_patellar_anastomosis" + e]; pk = pa_[np.argmin(((pa_ - R(-88, -842, -13)) ** 2).sum(1))]
    k1 = f0 + med(s) * 5 + A(0, -14, 2)
    add("s_descending_genicular_a", "art_ll", "膝降动脉", "Descending genicular artery",
        "在收肌管内、股动脉穿收肌腱裂孔之前发出，分为隐支和关节支：隐支伴隐神经穿出收肌管，分布于小腿上内侧皮肤；关节支沿股内侧肌下行到膝关节内侧，参加髌网。",
        [[f0, k1] + [q + lat(s) * 3 + A(0, 0, 2) for q in sn], [k1, R(-78, -770, -10), R(-80, -810, -10), pk]], r=1.0, s=s)
    pop = P["b_popliteal_artery" + e]; p0 = pop[np.argmin(np.abs(pop[:, 1] + 792))]
    mh, lh = "b_medial_head_of_gastrocnemius" + e, "b_lateral_head_of_gastrocnemius" + e
    def upper(i):
        v = P[i]; u = v[v[:, 1] > v[:, 1].max() - 70]; return u.mean(0)
    add("s_sural_a", "art_ll", "腓肠动脉", "Sural arteries",
        "在膝关节平面起自腘动脉，通常内、外侧各一支，进入腓肠肌内、外侧头，也分布于比目鱼肌和跖肌。是腓肠肌的主要血供，腓肠肌肌（皮）瓣以它为蒂。",
        [[p0, p0 + med(s) * 6 + A(0, -12, -4), snap(mh, upper(mh), -2.0)], [p0, p0 + lat(s) * 8 + A(0, -10, -4), snap(lh, upper(lh), -2.0)]], r=1.2, r_end=0.9, s=s)
    cf = P["b_common_fibular_nerve" + e]; c0 = cf[np.argmin(np.abs(cf[:, 1] + 800))]
    ref = lambda y: R(-100, y, -60)
    lsc = [snap(lh, R(-138, y, -112), 2.0, ref(y)) for y in (-850, -900, -950)]
    add("s_lateral_sural_cutaneous_n", "nerve_ll", "腓肠外侧皮神经", "Lateral sural cutaneous nerve",
        "在腘窝内起自腓总神经，沿腓肠肌外侧头表面下行，分布于小腿外侧面上部的皮肤；常发出腓神经交通支与腓肠内侧皮神经吻合成腓肠神经。",
        [[c0, c0 + lat(s) * 8 + A(0, -12, -10)] + lsc + [lsc[-1] + lat(s) * 6 + A(0, -40, 10)]], r=0.7, s=s)


# ====================================================================== head ganglia, upper cervical sympathetic trunk, cisterna chyli
def head_ganglia(s):
    e = "_" + s
    on = P["b_optic_nerve_ii" + e]; oc = lm("Optic canal", s)
    o1 = on[np.argmin(np.abs(on[:, 2] - (oc[2] + 11)) + np.abs(on[:, 0] - oc[0]) * 0.2)]
    cg = o1 + lat(s) * 4.5 + A(0, -1, 0)
    om = "b_oculomotor_nerve_iii" + e
    om_p = near(om, cg) if om in P else cg + A(0, -6, -6)
    add("s_ciliary_ganglion", "nerve_head", "睫状神经节", "Ciliary ganglion",
        "位于眶后部、视神经与外直肌之间。副交感根来自动眼神经（节前纤维起自动眼神经副核），在节内换元后，节后纤维经睫状短神经进入眼球，支配瞳孔括约肌和睫状肌，参与瞳孔对光反射和调节反射；交感根和感觉根只穿过此节。",
        [[om_p, lerp(om_p, cg, 0.5), cg], [cg, cg + A(0, 1, 9) + lat(s) * 1, cg + A(0, 2, 16)], [cg, cg + A(0, -1, 9) + med(s) * 1.5, cg + A(0, -1.5, 16) + med(s) * 2]],
        r=0.45, s=s, blobs=[(cg, [A(1.6, 0, 0), A(0, 1.4, 0), A(0, 0, 1.8)])])
    fr_ = lm("Foramen rotundum", s); pg = free_spot(fr_ + A(0, -7, 8), 6.0)
    mx = "b_maxillary_nerve" + e; mx_p = near(mx, fr_ + A(0, -1, 8))
    add("s_pterygopalatine_ganglion", "nerve_head", "翼腭神经节", "Pterygopalatine ganglion",
        "位于翼腭窝上部、上颌神经下方，借两条短的翼腭神经连于上颌神经。副交感节前纤维来自面神经（起自上泌涎核，经岩大神经和翼管神经），节后纤维分布于泪腺以及鼻腔、腭和咽的腺体。",
        [[mx_p, pg + lat(s) * 1.5], [mx_p + A(0, 0, 3), pg + med(s) * 1 + A(0, 0, 2)], [pg, pg + A(0, -9, 4)], [pg, pg + A(0, -3, -9)]],
        r=0.45, s=s, blobs=[(pg, [A(2, 0, 0), A(0, 2.2, 0), A(0, 0, 1.8)])])
    fo = lm("Foramen ovale", s); og = free_spot(fo + med(s) * 3 + A(0, -7, 1), 4.0)
    ad_ = "b_anterior_division_of_mandibular_nerve" + e; md_p = near(ad_, og)
    add("s_otic_ganglion", "nerve_head", "耳神经节", "Otic ganglion",
        "位于卵圆孔下方、下颌神经的内侧。副交感节前纤维来自舌咽神经（起自下泌涎核，经鼓室神经和岩小神经），节后纤维随耳颞神经到腮腺，控制腮腺分泌。",
        [[og, md_p], [og, og + A(0, 6, -1)], [og, og + lat(s) * 6 + A(0, -4, -6)]], r=0.45, s=s, blobs=[(og, [A(1.5, 0, 0), A(0, 2, 0), A(0, 0, 1.8)])])
    ln = P["b_lingual_nerve" + e]; sm = "b_submandibular_gland" + e
    smt = P[sm][np.argmax(P[sm][:, 1])]
    l_p = ln[np.argmin(((ln - (smt + A(0, 8, 4))) ** 2).sum(1))]
    sg_ = l_p + A(0, -5, 0)
    add("s_submandibular_ganglion", "nerve_head", "下颌下神经节", "Submandibular ganglion",
        "悬于舌神经下方、下颌下腺深部的上方。副交感节前纤维来自面神经（起自上泌涎核，经鼓索并入舌神经），节后纤维分布于下颌下腺和舌下腺，控制其分泌。",
        [[l_p + A(0, 0, -3), sg_], [l_p + A(0, 0, 3), sg_], [sg_, snap(sm, sg_ + A(0, -5, 0), 0.5)], [sg_, sg_ + med(s) * 4 + A(0, 0, 8)]],
        r=0.45, s=s, blobs=[(sg_, [A(1.4, 0, 0), A(0, 1.4, 0), A(0, 0, 1.4)])])


def cervical_symp(s):
    e = "_" + s
    st_ = P["symt" + e]; t0 = st_[np.argmax(st_[:, 1])]
    ica = "b_internal_carotid_artery" + e
    def behind(y, back=9.0, inward=0.45):
        q = at_y(ica, y); x = q[0] * (1 - inward) + (MID + sg(s) * 14) * inward
        return A(x, y, q[2] - back)
    c1, c2, c3 = behind(230), behind(245), behind(260)
    icn = [behind(272, 4, 0.1), behind(284, 2.5, 0.0)]
    add("s_cervical_symp_trunk", "nerve_head", "颈交感干上段和颈上神经节", "Cervical sympathetic trunk (upper part) and superior cervical ganglion",
        "颈交感干位于颈椎横突前方、颈动脉鞘后方，一般有颈上、中、下三个神经节。颈上神经节最大，呈梭形，位于第 2–3 颈椎横突前方；节后纤维向上组成颈内动脉神经及其神经丛，随动脉分布于瞳孔开大肌、头面部的汗腺和血管，另发出心支和咽支。颈交感干损伤可出现 Horner 综合征：瞳孔缩小、上睑轻度下垂、同侧面部无汗。原始数据只有颈交感干下段，这里补出上段、颈上神经节和颈内动脉神经。",
        [[t0, lerp(t0, c1, 0.5) + A(0, 0, -1), c1, c2, c3] + icn], r=1.0, s=s, blobs=[(c2, [A(3.2, 0, 0), A(0, 13, 0), A(0, 0, 2.6)])])


def lymph_trunks():
    ao = "b_abdominal_aorta"
    a = at_y(ao, -195); cc = A(a[0] - 13, -195, a[2] - 9)
    td = P["tduct"]; t_low = td[np.argmin(td[:, 1])]
    top = cc + A(0, 16, -2)
    add("s_cisterna_chyli", "lymph_abd", "乳糜池", "Cisterna chyli",
        "胸导管起始处的梭形膨大，位于第 1 腰椎体前方、腹主动脉的右后方，由左、右腰干和肠干汇合而成；向上经膈的主动脉裂孔进入胸腔，续为胸导管。原始数据的胸导管只到胸腔，这里补出乳糜池和穿主动脉裂孔的一段。",
        [[top, lerp(top, t_low, 0.35) + A(1, 0, -10), lerp(top, t_low, 0.7) + A(0, 0, -6), t_low]], r=1.6, r_end=1.6,
        blobs=[(cc, [A(4.5, 0, 0), A(0, 16, 0), A(0, 0, 3.5)])])
    sma = P["b_superior_mesenteric_artery"]; sm0 = sma[np.argmax(sma[:, 1])]
    paths = [[sm0 + A(-6, -8, 4), sm0 + A(-10, -14, -4), cc + A(-2, -6, 4)]]
    for s in ("r", "l"):
        b0 = A(MID + sg(s) * 26, -268, at_y(ao, -250)[2] - 6)
        paths.append([b0, A(MID + sg(s) * 18, -240, b0[2] - 1), cc + A(sg(s) * 3, -15, -1)])
    add("s_lymph_trunks", "lymph_abd", "肠干和左、右腰干", "Intestinal trunk and lumbar lymphatic trunks",
        "肠干由腹腔淋巴结和肠系膜上、下淋巴结的输出管汇成，收集腹腔不成对器官的淋巴，进食后含乳糜；左、右腰干由腰淋巴结的输出管汇成，收集下肢、盆部、腹后壁和腹腔成对器官的淋巴。三者汇合成乳糜池。",
        paths, r=0.9)


# ====================================================================== perineum (superficial perineal pouch)
def perineal_body_pt():
    eas = np.vstack([P["b_external_anal_sphincter_r"], P["b_external_anal_sphincter_l"]])
    cs = P["b_corpus_spongiosum_of_penis"]
    front = eas[eas[:, 2] > eas[:, 2].max() - 4].mean(0); back = cs[cs[:, 2] < cs[:, 2].min() + 4].mean(0)
    c = lerp(front, back, 0.45); c[0] = MID
    return c


def perineum(s):
    e = "_" + s
    R = lambda *p: mir(A(*p), s)
    cc, cs, hb = "b_corpus_cavernosum_of_penis", "b_corpus_spongiosum_of_penis", "b_hip_bone" + e
    side = lambda v: (v[:, 0] - MID) * sg(s)
    pb = perineal_body_pt()
    # ---- crus axis and bulb axis
    cv = surf(cc); crus = cv[side(cv) > 3]
    caxis = []
    for z in np.arange(crus[:, 2].min() + 3, -9, 4.0):
        sl = crus[np.abs(crus[:, 2] - z) < 2.0]
        if len(sl) > 20: caxis.append(sl.mean(0))
    caxis = smooth(np.array(caxis), 2)
    sv = surf(cs); bulb = sv[sv[:, 2] < -12]
    baxis = []
    for z in np.arange(bulb[:, 2].min() + 2, -12, 3.5):
        sl = bulb[np.abs(bulb[:, 2] - z) < 1.8]
        if len(sl) > 20: baxis.append(sl.mean(0))
    baxis = smooth(np.array(baxis), 2)
    hbv = surf(hb, 0.4)
    def away_from_bone(dv, c):
        b = hbv[np.argmin(((hbv - c) ** 2).sum(1))]
        return dv @ unit(b - c) < 0.3
    ic = wrap(cc, caxis, away_from_bone, n_ang=13, sel=lambda v: side(v) > 3)
    add("s_ischiocavernosus", "mus_pl_floor", "坐骨海绵体肌", "Ischiocavernosus",
        "覆盖在阴茎脚的表面。起自坐骨结节和坐骨支，止于阴茎脚下面和侧面。收缩时压迫阴茎脚、阻止静脉回流，协助维持阴茎勃起。由阴部神经的会阴神经支配。", [], s=s, meshes=[ic],
        tail="原始数据里没有这块肌，这里按阴茎脚的形状推算出示意形态。")
    bs = wrap(cs, baxis, lambda dv, c: dv[0] * sg(s) > -0.08 and dv[1] < 0.45, n_ang=11, sel=lambda v: (v[:, 2] < -10) & (side(v) > -2))
    add("s_bulbospongiosus", "mus_pl_floor", "球海绵体肌", "Bulbospongiosus",
        "左右两半在中线借正中缝相连，包绕尿道球的下面和两侧。起自会阴中心腱和正中缝，后部纤维止于会阴膜，前部纤维绕到阴茎背面。收缩时压迫尿道球，帮助排空尿道内的尿液和精液，并协助勃起。由阴部神经的会阴神经支配。", [], s=s, meshes=[bs],
        tail="原始数据里没有这块肌，这里按尿道球的形状推算出示意形态。")
    o = hbv[np.argmin(((hbv - R(-66, -493, -60)) ** 2).sum(1))] + med(s) * 1.5
    tp = band_mesh(o, pb + lat(s) * 4, A(0, 0, 1), 9.0, 1.8, n=12)
    add("s_superficial_transverse_perineal", "mus_pl_floor", "会阴浅横肌", "Superficial transverse perineal muscle",
        "细小的横行肌束，起自坐骨结节前部的内侧面，止于会阴中心腱，两侧共同固定会阴中心腱。由阴部神经的会阴神经支配。", [], s=s, meshes=[tp],
        tail="原始数据里没有这块肌，这里按骨的位置推算出示意形态。")
    # ---- arteries
    ipa = P["b_internal_pudendal_artery" + e]; ip0 = ipa[np.argmin(np.abs(ipa[:, 1] + 466) + np.abs(ipa[:, 2] + 72) * 0.2)]
    def groove(z):
        c_ = crus[np.abs(crus[:, 2] - z) < 2.5]; b_ = bulb[(np.abs(bulb[:, 2] - z) < 2.5) & (side(bulb) > -2)]
        pc = c_[np.argmin(side(c_) + c_[:, 1] * 0.4)]; pbp = b_[np.argmax(side(b_))]
        return (pc + pbp) / 2 + A(0, -3.5, 0)
    gz = [groove(z) for z in (-44, -34, -24, -16)]
    tst = "b_testis" + e; tc = cen(tst); ug = "b_urogenital_region" + e
    sc_m = snap(ug, tc + A(-sg(s) * 6, 2, -16), -2.5, tc); sc_l = snap(ug, tc + A(sg(s) * 6, 4, -16), -2.5, tc)
    p1 = R(-58, -485, -66); p2 = R(-52, -494, -58)
    fwd = gz[-1] + A(0, -6, 10)
    add("s_perineal_a", "art_pel", "会阴动脉", "Perineal artery",
        "阴部内动脉在阴部管前端发出，向前内进入会阴浅隙，在球海绵体肌与坐骨海绵体肌之间前行，发出会阴横动脉（沿会阴浅横肌到会阴中心腱），终支为阴囊后动脉，分布于会阴肌和阴囊后部皮肤。",
        [[ip0, p1, p2] + gz + [fwd, lerp(fwd, sc_m, 0.5) + A(0, 0, -2), sc_m], [fwd, lerp(fwd, sc_l, 0.5) + lat(s) * 2, sc_l],
         [p2, lerp(p2, pb, 0.5) + A(0, -1.5, 3), pb + lat(s) * 5 + A(0, -1, 3)]], r=0.75, r_end=0.55, s=s)
    da = P["b_dorsal_artery_of_penis" + e]; d0 = da[np.argmin(da[:, 2])]
    bulb_in = snap(cs, R(-31, -490, -40), -1.2)
    add("s_bulb_a", "art_pel", "尿道球动脉", "Artery of bulb of penis",
        "阴部内动脉在会阴深隙内发出的短支，向内穿会阴膜进入尿道球，分布于尿道球和尿道海绵体后部，也发支到尿道球腺。尿道球部手术时要注意此动脉。",
        [[d0 + A(0, 0, 3), R(-50, -484, -50), lerp(R(-50, -484, -50), bulb_in, 0.6) + A(0, 2, 0), bulb_in]], r=0.7, s=s)
    dp = P["b_deep_artery_of_penis" + e]; dp0 = dp[np.argmin(dp[:, 2])]
    da1 = da[np.argmin(np.abs(da[:, 2] + 36))]
    inside = [q for q in caxis if q[2] > da1[2] + 6]
    add("s_deep_a_penis_root", "art_pel", "阴茎深动脉（近段）", "Deep artery of penis, proximal part",
        "阴茎深动脉在阴茎脚附近起自阴部内动脉的终段，穿入阴茎脚，在阴茎海绵体中央向前走行（模型中阴茎体内的一段由原始数据给出），发出螺旋动脉，是勃起时充血的主要血管。",
        [[da1, lerp(da1, inside[0], 0.5) + A(0, -1, 0)] + inside + [dp0]], r=0.6, s=s)
    # ---- perineal nerve
    pn = P["b_pudendal_nerve" + e]; n0 = pn[np.argmin(((pn - R(-47, -462, -76)) ** 2).sum(1))]
    n1 = R(-50, -484, -66)
    ure = P["b_urethra"]; um_ = ure[np.abs(ure[:, 1] + 486) < 3]; ume = um_.mean(0) if len(um_) else R(-23, -486, -40)
    gzn = [q + med(s) * 2.5 + A(0, -1.5, 0) for q in gz]
    fwn = gzn[-1] + A(0, -6, 10)
    stp_c = lerp(o, pb + lat(s) * 4, 0.45)
    ic_c = snap(cc, caxis[len(caxis) // 3] + A(0, -6, 0), 2.0, caxis[len(caxis) // 3])
    bs_c = snap(cs, baxis[len(baxis) // 3] + lat(s) * 8 + A(0, -3, 0), 2.6, baxis[len(baxis) // 3])
    add("s_perineal_n", "nerve_pel", "会阴神经", "Perineal nerve",
        "阴部神经在阴部管前端分出的终支之一，伴会阴动脉进入会阴，分为浅支和深支：浅支为阴囊后神经，分布于阴囊后部皮肤；深支（肌支）支配会阴浅横肌、球海绵体肌、坐骨海绵体肌、尿道括约肌和肛提肌前部，并发出尿道球神经。",
        [[n0, n1] + gzn + [fwn, lerp(fwn, sc_m, 0.5) + med(s) * 2, sc_m + med(s) * 2.5], [fwn, lerp(fwn, sc_l, 0.5), sc_l + lat(s) * 2.5],
         [n1, lerp(n1, stp_c, 0.6), stp_c], [gzn[0], lerp(gzn[0], ic_c, 0.6), ic_c], [gzn[0], lerp(gzn[0], bs_c, 0.6), bs_c],
         [n1, R(-42, -484, -52), lerp(R(-42, -484, -52), ume, 0.7) + lat(s) * 3]], r=0.55, r_end=0.4, s=s)


def perineal_body():
    pb = perineal_body_pt()
    add("s_perineal_body", "mus_pl_floor", "会阴中心腱（会阴体）", "Perineal body",
        "位于肛门与尿道球（女性为阴道前庭后端）之间的纤维肌性结构，是会阴浅横肌、会阴深横肌、球海绵体肌、肛门外括约肌和肛提肌的附着点，对盆底的承托作用很重要。女性分娩时易撕裂，必要时行会阴切开保护。", [],
        blobs=[(pb, [A(6, 0, 0), A(0, 5, 0), A(0, 0, 6.5)])], tail="原始数据里没有这一结构，这里按肛门和尿道球的位置推算出示意形态。")


# ====================================================================== umbilicus, round ligament, paraumbilical veins, portal branches
def umbilical():
    la = surf("b_linea_alba", 3.0)
    def wall_z(y):
        for w in (2.0, 4.0, 8.0):
            sl = la[np.abs(la[:, 1] - y) < w]
            if len(sl): return sl[:, 2].min()
    umb = A(MID, -262, wall_z(-262) - 3)
    pv = "b_hepatic_portal_vein"; pv_b = at_y(pv, -105)
    tr = pv_b + A(9, 0, 4); um0 = A(-19, -107, 21); um1 = A(-20, -112, 33)
    notch = LM["Notch for ligamentum teres"]; fis = LM["Fissure for ligamentum teres"]
    add("s_left_portal_v", "vein_abd", "肝门静脉左支", "Left branch of hepatic portal vein",
        "肝门静脉在肝门处分为左、右支。左支先在肝门横沟内向左横行（横部），再在肝圆韧带裂内转向前（脐部），末端连接肝圆韧带，起始处连接静脉韧带；分支分布于肝左外叶、左内叶（方叶）和尾状叶。原始数据的肝门静脉只有主干，这里补出左支。",
        [[pv_b + A(2, 0, 1), tr, um0, um1]], r=3.0, r_end=2.4)
    rp = pv_b + A(-14, 0, -3)
    add("s_right_portal_v", "vein_abd", "肝门静脉右支", "Right branch of hepatic portal vein",
        "肝门静脉在肝门处分出的右支，较左支短而粗，进入肝右叶后分为前支和后支，分别分布于肝右前叶（Ⅴ、Ⅷ段）和右后叶（Ⅵ、Ⅶ段），并发小支到尾状叶。原始数据的肝门静脉只有主干，这里补出右支。",
        [[pv_b + A(-2, 0, 0), rp, rp + A(-14, 4, 8), rp + A(-30, 8, 16)], [rp + A(-14, 4, 8), rp + A(-26, -2, -10), rp + A(-40, -8, -22)]], r=3.4, r_end=2.6)
    wall = [A(MID - 1, y, wall_z(y) - 7) for y in (-245, -220, -195, -170, -150)]
    teres = [umb] + wall + [notch + A(0, -2, 2), fis, um1]
    teres = smooth(dens(teres, 8), 2); teres[0] = umb; teres[-1] = um1
    add("s_ligamentum_teres", "vein_abd", "肝圆韧带", "Ligamentum teres hepatis (round ligament of liver)",
        "胎儿脐静脉在出生后闭锁形成的纤维索，从脐沿镰状韧带的游离缘向上到肝下缘的肝圆韧带切迹，再经肝圆韧带裂连到肝门静脉左支。其周围伴有附脐静脉。",
        [teres], r=1.5, r_end=1.3, tail="原始数据里没有这一结构，这里按脐和肝圆韧带裂的位置推算出示意走行。")
    ivc = np.vstack([P[k] for k in ("ivc", "b_hepatic_veins") if k in P])
    iv = ivc[np.argmin(((ivc - A(-17, -86, -6)) ** 2).sum(1))]
    add("s_ligamentum_venosum", "vein_abd", "静脉韧带", "Ligamentum venosum",
        "胎儿静脉导管在出生后闭锁形成的纤维索，位于肝脏面左侧的静脉韧带裂内，从肝门静脉左支连到肝左静脉或下腔静脉。",
        [[um0 + A(-1, 1, -2), A(-16, -100, 10), lerp(A(-16, -100, 10), iv, 0.6) + A(0, 0, 2), iv]], r=1.1, tail="原始数据里没有这一结构，这里按静脉韧带裂的位置推算出示意走行。")
    # paraumbilical veins spiralling round the round ligament
    T = dens(teres, 4)
    pu = []
    for ph in (0.0, np.pi):
        q = []
        for k, c in enumerate(T):
            t = unit(T[min(k + 1, len(T) - 1)] - T[max(k - 1, 0)]); u = unit(np.cross(t, A(1, 0, 0))); w = np.cross(t, u)
            a = ph + k * 0.45; q.append(c + (np.cos(a) * u + np.sin(a) * w) * 2.6)
        pu.append(q[:-2] + [um1 + A(0, 0, -2)])
    add("s_paraumbilical_v", "vein_abd", "附脐静脉", "Paraumbilical veins",
        "数条细小静脉，沿肝圆韧带从脐走向肝，注入肝门静脉左支，连通脐周静脉网和肝门静脉，是门腔静脉之间的吻合途径之一。门静脉高压时附脐静脉扩张，门静脉血经此逆流到脐周静脉网。",
        pu, r=0.55)
    # periumbilical venous network in the subcutaneous tissue
    sf = np.vstack([surf("b_umbilical_region_r"), surf("b_umbilical_region_l")])
    def skin(x, y, dd=6.0):
        m = (np.abs(sf[:, 0] - x) < 5) & (np.abs(sf[:, 1] - y) < 5)
        z = sf[m][:, 2].max() if m.sum() else wall_z(y) + 14
        return A(x, y, max(z - dd, wall_z(y) + 3))
    rings = []
    for rad, ph in ((10, 0.2), (22, 0.0)):
        q = [skin(MID + rad * np.cos(a), -262 + rad * np.sin(a) * 1.1) for a in np.linspace(ph, ph + 2 * np.pi, 13)]
        rings.append(q)
    spokes = [[rings[0][k], rings[1][k]] for k in range(0, 12, 2)]
    sev = [P["b_superficial_epigastric_vein_" + s] for s in ("r", "l")]
    sev_p = [v[np.argmin(((v - A(v[:, 0].mean(), -268, 75)) ** 2).sum(1))] for v in sev]
    links = []
    for k, s in enumerate(("r", "l")):
        a0 = rings[1][6 if s == "r" else 0]
        links.append([a0, lerp(a0, sev_p[k], 0.5) + A(0, -3, 0), sev_p[k]])
        up = skin(MID + sg(s) * 30, -225); up2 = skin(MID + sg(s) * 44, -195)
        links.append([rings[1][3 if s == "l" else 4], up, up2])
        iev = P["b_inferior_epigastric_vein_" + s]; ie = iev[np.argmin(np.abs(iev[:, 1] + 255))]
        b_ = rings[1][1 if s == "l" else 5]
        links.append([b_, lerp(b_, ie, 0.5), ie])
    links.append([rings[0][9], umb + A(0, 2, 0), pu[0][1]])
    add("s_periumbilical_venous_network", "vein_abd", "脐周静脉网", "Periumbilical venous network",
        "脐周皮下的静脉网：向上经胸腹壁静脉入腋静脉，向下经腹壁浅静脉入大隐静脉和股静脉，深部与腹壁上、下静脉相连，并经附脐静脉与肝门静脉相通。门静脉高压时这些静脉曲张，从脐向四周放射，称“海蛇头”。",
        rings + spokes + links, r=0.6)


# ====================================================================== portocaval anastomoses: oesophageal and rectal veins
def portocaval():
    eso = "eso"
    def ering(y, r_out=2.0):
        e = surf(eso, 1.0); sl = e[np.abs(e[:, 1] - y) < 2.0]; c = sl.mean(0)
        return c, sl
    lines = []
    for ang in (0.6, 2.4, 4.2):                       # three longitudinal veins on the oesophagus
        q = []
        for y in (-94, -84, -74, -64, -54, -44):
            c, sl = ering(y); dv = A(np.cos(ang), 0, np.sin(ang))
            r_ = np.percentile(((sl - c) * A(1, 0, 1)) @ dv, 95)
            q.append(c + dv * (max(r_, 4) + 1.6))
        lines.append(q)
    cross = [[lines[0][k], lines[1][k], lines[2][k]] for k in (1, 3, 5)]
    az = P["azygos"]; hz = P["hazy"]
    a1 = az[np.argmin(np.abs(az[:, 1] + 50) + np.abs(az[:, 2] + 50) * 0.1)]
    h1 = hz[np.argmin(((hz - A(-12, -70, -50)) ** 2).sum(1))]
    lgv_top = [q for q in OUT if q["id"] == "s_left_gastric_v"]
    st_ = snap("stomach", LM["Cardia"], 3.0)
    add("s_esophageal_v", "vein_abd", "食管静脉（食管下段静脉丛）", "Oesophageal veins (lower oesophageal plexus)",
        "食管下段黏膜下和外膜的静脉丛，向下经胃左静脉注入肝门静脉，向上经食管静脉注入奇静脉和半奇静脉（上腔静脉系），是门腔静脉吻合的重要部位。门静脉高压时曲张，破裂可致呕血。",
        lines + cross + [[lines[1][-1], lerp(lines[1][-1], a1, 0.5) + A(0, 0, -4), a1], [lines[2][3], lerp(lines[2][3], h1, 0.5), h1], [lines[0][0], st_]], r=0.6)
    # rectal veins
    imv = P["b_inferior_mesenteric_vein"]; im0 = imv[np.argmin(imv[:, 1])]
    sra = centerline("b_superior_anorectal_artery", 10, A(-17, -316, -10))
    rc, an = "b_rectum", "b_anal_canal"
    srv = [im0] + [q + A(3, 0, -2) for q in sra if q[1] < im0[1] - 6]
    rv = surf(rc, 1.0); ac = surf(an, 1.0)
    def ring(src, y, off=2.2, n=14):
        sl = src[np.abs(src[:, 1] - y) < 2.0]; c = sl.mean(0); d2 = (sl - c) * A(1, 0, 1)
        th = np.arctan2(d2[:, 2], d2[:, 0]); rr = np.linalg.norm(d2, axis=1); q = []
        for a in np.linspace(0, 2 * np.pi, n + 1):
            m = np.abs(np.angle(np.exp(1j * (th - a)))) < 0.3
            r_ = np.percentile(rr[m], 85) if m.sum() >= 3 else rr.max()
            q.append(c + A(np.cos(a), 0, np.sin(a)) * (r_ + off))
        return q
    rings = [ring(rv, -444), ring(rv, -456), ring(ac, -466), ring(ac, -476)]
    longi = [[rings[k][j] for k in range(4)] for j in range(0, 14, 2)]
    rb = snap(rc, srv[-1], 2.0)
    add("s_superior_rectal_v", "vein_pel", "直肠上静脉", "Superior rectal vein",
        "直肠静脉丛上部的血液汇入直肠上静脉，伴直肠上动脉上行，越过左髂总血管续为肠系膜下静脉，经脾静脉或肠系膜上静脉回流到肝门静脉（门静脉系）。",
        [srv + [rb], [rb, rings[0][10], rings[1][10]], [rb, rings[0][4], rings[1][4]]], r=1.2, r_end=0.9)
    add("s_rectal_venous_plexus", "vein_pel", "直肠静脉丛", "Rectal venous plexus",
        "位于直肠下段和肛管的黏膜下（内丛）与肌层外面（外丛），上部经直肠上静脉回流到肝门静脉，下部经直肠下静脉和肛静脉回流到髂内静脉（下腔静脉系），是门腔静脉吻合的部位之一。齿状线以上的黏膜下静脉丛曲张形成内痔，齿状线以下的皮下静脉丛曲张形成外痔。图中把直肠下段和肛管周围的静脉丛画成一层示意网。",
        rings + longi, r=0.55)
    for s in ("r", "l"):
        e = "_" + s; R = lambda *p: mir(A(*p), s)
        iiv = P["b_internal_iliac_vein" + e]; iv0 = iiv[np.argmin(iiv[:, 1])]
        r_lat = max(rings[1], key=lambda q: (q[0] - MID) * sg(s))
        add("s_middle_rectal_v", "vein_pel", "直肠下静脉（直肠中静脉）", "Middle rectal vein",
            "国内教材称直肠下静脉，国际解剖学名词称直肠中静脉。收集直肠静脉丛中部的血液，伴同名动脉向外注入髂内静脉（下腔静脉系）。",
            [[r_lat, R(-50, -440, -66), R(-52, -410, -60), R(-50, -380, -50), iv0]], r=1.0, s=s)
        ipv = P["b_internal_pudendal_vein" + e]; ip0 = ipv[np.argmin(np.abs(ipv[:, 1] + 455) + np.abs(ipv[:, 2] + 79) * 0.3)]
        a_lat = max(rings[3], key=lambda q: (q[0] - MID) * sg(s))
        add("s_inferior_rectal_v", "vein_pel", "肛静脉", "Inferior rectal vein",
            "国际解剖学名词称直肠下静脉。收集肛管和肛门周围的静脉血，伴肛动脉穿过坐骨肛门窝，注入阴部内静脉，再入髂内静脉（下腔静脉系）。",
            [[a_lat, lerp(a_lat, ip0, 0.5) + A(0, 3, -2), ip0]], r=0.8, s=s)


for s in ("r", "l"):
    head(s)
brain_veins()
abdomen()
for s in ("r", "l"):
    pelvis(s); upper_limb(s); lower_limb(s)
    head_ganglia(s); cervical_symp(s); perineum(s)
lymph_trunks()
perineal_body()
umbilical()
portocaval()

if __name__ == "__main__":
    finalize(OUT, D, "b_sch")
    json.dump(META, open(D + "b_sch.meta.json", "w"), ensure_ascii=False)
    print("schematic parts", len(OUT))
    import pickle
    pickle.dump([(a, g, [p.tolist() for p in ps]) for a, g, ps in AUD], open(D + "sch_paths.pkl", "wb"))
