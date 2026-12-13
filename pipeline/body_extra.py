# Structures the source does not have, built from the surrounding real geometry (chunk b_ext):
# peritoneum and its folds and recesses, the three cerebral meninges, missing nerves and small organs,
# and the regional spaces (canals, triangles, axilla) as translucent volumes.
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:   # Windows: run in UTF-8 mode so files and console use UTF-8
    import subprocess as _sp; _sys.exit(_sp.call([_sys.executable, "-X", "utf8"] + _sys.argv))
import sys, os, json, math
_HERE = os.path.dirname(os.path.abspath(__file__)); _BUILD = os.path.normpath(os.path.join(_HERE, "..", "src", "content"))   # shared content modules
sys.path.insert(0, _HERE); sys.path.insert(0, _BUILD)
import numpy as np
try:
    import bpy  # noqa: F401  (Blender's Python module; only mathutils is really needed)
except ImportError:
    pass
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from schematic import tube, blob
from common_out import finalize

D = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else os.path.join(_HERE, "..", "data", "meshes")).replace("\\", "/").rstrip("/") + "/"
KEYS = ["b0", "z", "zx", "b_head", "b_cns", "b_abd", "b_pel", "b_back", "b_ul", "b_ll", "b_sch"]
MAN = {}
for k in KEYS:
    m = json.load(open(D + k + ".manifest.json")); b = open(D + k + ".bin", "rb").read()
    for p in m["parts"]:
        MAN[p["id"]] = (p, m, b)


def mesh(pid):
    p, m, b = MAN[pid]
    q = np.frombuffer(b, dtype="<u2", count=p["nv"] * 3, offset=p["vo"]).reshape(-1, 3).astype(float)
    V = q / 65535 * m["ext"] + np.array(m["min"])
    F = np.frombuffer(b, dtype="<u4" if p["big"] else "<u2", count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(np.int64)
    return V, F


def V_(*pids):
    return np.concatenate([mesh(p)[0] for p in pids])


def group_ids(*groups):
    return [k for k, (p, m, b) in MAN.items() if p["group"] in groups]


MID = (float(np.median(V_("b_hip_bone_r")[:, 0])) + float(np.median(V_("b_hip_bone_l")[:, 0]))) / 2
SIDES = ("r", "l")
def lat(s): return np.array([-1.0, 0, 0]) if s == "r" else np.array([1.0, 0, 0])
def unit(v): return v / (np.linalg.norm(v) + 1e-12)


PARTS, META = [], {}
SCH = "原始数据里没有这一结构，这里按周围结构推算出示意形态。"


def add(pid, group, zh, en, d, V, F, tail=SCH, src=None):
    PARTS.append(dict(id=pid, group=group, src=src or ["schematic"], V=np.asarray(V, float), F=np.asarray(F, np.int64)))
    META[pid] = {"zh": zh, "en": en, "d": d + (tail or "")}


def add2(base, group, zh, en, d, mk, tail=SCH):
    """left and right copies: mk(side) -> (V, F) or None"""
    for s in SIDES:
        r = mk(s)
        if r is None:
            print("  skipped", base, s); continue
        add(f"{base}_{s}", group, zh + ("（右）" if s == "r" else "（左）"), en + (", right" if s == "r" else ", left"), d, r[0], r[1], tail)


# ---------------------------------------------------------------- voxel tools
class Grid:
    def __init__(self, lo, hi, h):
        self.o = np.asarray(lo, float) - 2 * h; self.h = h
        self.n = np.ceil((np.asarray(hi, float) + 2 * h - self.o) / h).astype(int) + 1
    def ijk(self, P): return np.round((np.asarray(P) - self.o) / self.h).astype(int)
    def xyz(self, I): return self.o + np.asarray(I) * self.h
    def empty(self, dt=bool): return np.zeros(self.n, dt)
    def coords(self):
        return [self.o[a] + np.arange(self.n[a]) * self.h for a in range(3)]


def tri_samples(V, F, step):
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    L = np.maximum(np.linalg.norm(B - A, axis=1), np.maximum(np.linalg.norm(C - A, axis=1), np.linalg.norm(C - B, axis=1)))
    out = [A, B, C]
    for k in np.unique(np.ceil(L / step).astype(int)):
        if k < 2: continue
        sel = np.ceil(L / step).astype(int) == k
        a, b, c = A[sel], B[sel], C[sel]
        for i in range(k + 1):
            for j in range(k + 1 - i):
                u, v = i / k, j / k
                out.append(a + (b - a) * u + (c - a) * v)
    return np.concatenate(out)


def voxelize(G, pids, fill=True, dilate=0):
    m = G.empty()
    for pid in ([pids] if isinstance(pids, str) else pids):
        V, F = mesh(pid)
        P = tri_samples(V, F, G.h * 0.45)
        I = G.ijk(P)
        ok = np.all((I >= 0) & (I < G.n), axis=1)
        sh = G.empty(); sh[tuple(I[ok].T)] = True
        if fill:
            sh = ndi.binary_fill_holes(ndi.binary_closing(sh, iterations=1))
        m |= sh
    if dilate: m = ndi.binary_dilation(m, iterations=dilate)
    return m


def taubin(V, F, it=8, lam=0.5, mu=-0.53):
    n = len(V)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.concatenate([E, E[:, ::-1]])
    deg = np.bincount(E[:, 0], minlength=n).astype(float)[:, None] + 1e-9
    for _ in range(it):
        for f in (lam, mu):
            S = np.zeros_like(V); np.add.at(S, E[:, 0], V[E[:, 1]])
            V = V + f * (S / deg - V)
    return V


def cluster(V, F, g):
    key = np.floor(V / g).astype(np.int64)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    NV = np.zeros((inv.max() + 1, 3)); np.add.at(NV, inv, V); NV /= np.bincount(inv)[:, None]
    NF = inv[F]
    NF = NF[(NF[:, 0] != NF[:, 1]) & (NF[:, 1] != NF[:, 2]) & (NF[:, 0] != NF[:, 2])]
    srt = np.sort(NF, 1); _, u = np.unique(srt, axis=0, return_index=True)
    NF = NF[np.sort(u)]
    used = np.unique(NF); remap = -np.ones(len(NV), np.int64); remap[used] = np.arange(len(used))
    return NV[used], remap[NF]


def vmesh(mask, G, sigma=1.0, smooth=6, decim=None):
    f = ndi.gaussian_filter(mask.astype(np.float32), sigma) if sigma else mask.astype(np.float32)
    if f.max() < 0.5: return None
    V, F, _, _ = marching_cubes(np.pad(f, 1), 0.5)
    V = (V - 1) * G.h + G.o
    F = F[:, ::-1].astype(np.int64)          # outward winding
    if smooth: V = taubin(V, F, smooth)
    if decim: V, F = cluster(V, F, decim)
    return V, F


def dist_to(G, mask):
    return ndi.distance_transform_edt(~mask) * G.h


def largest(mask):
    lab, n = ndi.label(mask)
    if n == 0: return mask
    sz = ndi.sum(mask, lab, range(1, n + 1))
    return lab == (1 + int(np.argmax(sz)))


def sheet(pts_rows):
    """quad strip mesh from rows of points (rows x cols x 3), double-sided by the viewer"""
    R = np.asarray(pts_rows); r, c, _ = R.shape
    V = R.reshape(-1, 3); F = []
    for i in range(r - 1):
        for j in range(c - 1):
            a, b, cc, d = i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j
            F += [(a, b, cc), (a, cc, d)]
    return V, np.array(F)


def slab(V, F, thick):
    """give a single-sided sheet a little thickness (closed shell)"""
    n = len(V)
    N = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for j in range(3): np.add.at(N, F[:, j], fn)
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    VV = np.concatenate([V + N * thick / 2, V - N * thick / 2])
    FF = [F, F[:, ::-1] + n]
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = np.sort(E, 1); u, c = np.unique(key, axis=0, return_counts=True)
    bset = {tuple(e) for e in u[c == 1]}
    side = []
    for a, b in E:
        if (min(a, b), max(a, b)) in bset:
            side += [(a, b, b + n), (a, b + n, a + n)]
    if side: FF.append(np.array(side))
    return VV, np.concatenate(FF)


def path_tube(P, r0, r1=None):
    V, F = tube(np.asarray(P, float), r0, r1)
    return V, F


def nearest_on(pid, p):
    V = mesh(pid)[0]
    return V[np.argmin(np.linalg.norm(V - p, axis=1))]


def extreme(pid, d, frac=0.02):
    V = mesh(pid)[0]; s = V @ unit(np.asarray(d, float))
    return V[s >= np.quantile(s, 1 - frac)].mean(0)


def centroid(*pids): return V_(*pids).mean(0)


# ================================================================ 1. cerebral meninges, internal capsule, substantia nigra, diaphragma sellae
def brain():
    ids = group_ids("cns_cortex", "cns_deep", "cns_cbl", "cns_stem")
    P = V_(*ids)
    G = Grid(P.min(0), P.max(0), 1.25)
    m = voxelize(G, ids)
    m = ndi.binary_fill_holes(m)
    print("  brain voxels", m.sum(), G.n)
    ball = ndi.generate_binary_structure(3, 1)
    pia = ndi.binary_dilation(m, ball, iterations=1)
    arach = ndi.binary_dilation(ndi.binary_closing(m, ball, iterations=4), ball, iterations=2)
    arach = ndi.binary_fill_holes(arach)
    dura = ndi.binary_dilation(arach, ball, iterations=2)
    r = vmesh(pia, G, sigma=0.7, smooth=4, decim=1.9)
    add("x_pia_mater", "cns_mening", "软脑膜", "Pia mater",
        "紧贴脑表面、随脑回深入脑沟的薄膜，富含血管；软脑膜和血管、室管膜上皮一起突入脑室形成脉络丛，产生脑脊液。软脑膜与蛛网膜之间的蛛网膜下隙充满脑脊液，脑的动脉和静脉走在这个间隙里，动脉瘤破裂即蛛网膜下腔出血。", *r)
    r = vmesh(arach, G, sigma=1.0, smooth=6, decim=2.6)
    add("x_arachnoid_mater", "cns_mening", "蛛网膜", "Arachnoid mater",
        "位于硬脑膜深面的透明薄膜，无血管，跨越脑沟而不深入。它与软脑膜之间是蛛网膜下隙，在某些部位扩大为蛛网膜下池（小脑延髓池、脚间池等）。蛛网膜在上矢状窦两旁形成蛛网膜粒，脑脊液经此回流入静脉窦。硬膜下血肿位于硬脑膜与蛛网膜之间（桥静脉撕裂）。", *r)
    r = vmesh(dura, G, sigma=1.0, smooth=6, decim=3.0)
    add("x_dura_mater_cranial", "cns_mening", "硬脑膜", "Cranial dura mater",
        "厚而坚韧的双层膜，外层即颅骨内面的骨膜，两层在某些部位分开形成硬脑膜窦（上矢状窦、横窦等）；内层折叠形成大脑镰、小脑幕、小脑镰和鞍膈。硬脑膜与颅骨之间是潜在的硬膜外隙，脑膜中动脉破裂形成硬膜外血肿。这里把硬脑膜画成包住整个脑的一层，大脑镰和小脑幕另有结构。", *r)
    # diaphragma sellae: a ring over the pituitary fossa with a hole for the infundibulum
    hy = V_("b_adenohypophysis", "b_neurohypophysis")
    top = hy[hy[:, 1] >= np.quantile(hy[:, 1], 0.92)].mean(0) + np.array([0, 1.2, 0])
    rows = []
    for rr in np.linspace(2.6, 8.5, 6):
        rows.append([top + rr * np.array([math.cos(t), 0, math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 40)])
    Vs, Fs = sheet(rows); Vs, Fs = slab(Vs, Fs, 0.9)
    add("x_diaphragma_sellae", "cns_mening", "鞍膈", "Diaphragma sellae",
        "硬脑膜内层在蝶鞍上方形成的水平小隔，张于前床突、鞍结节和鞍背之间，中央有小孔通过垂体柄（漏斗）。垂体瘤向上生长可顶起鞍膈，压迫其上方的视交叉，引起双颞侧偏盲。", Vs, Fs)
    # internal capsule and substantia nigra, per side
    for s in SIDES:
        L, C, T = f"b_lentiform_nucleus_{s}", f"b_caudate_nucleus_{s}", f"b_thalamus_{s}"
        P = V_(L, C, T); G2 = Grid(P.min(0) - 6, P.max(0) + 6, 0.9)
        mL, mM = voxelize(G2, L), voxelize(G2, [C, T])
        dL, dM = dist_to(G2, mL), dist_to(G2, mM)
        yL = mesh(L)[0][:, 1]
        X, Y, Z = np.meshgrid(*G2.coords(), indexing="ij")
        ic = (~mL) & (~mM) & (dL < 6.5) & (dM < 6.5) & (dL + dM < 10.5) & (Y > yL.min() + 2) & (Y < yL.max() + 4)
        ic = largest(ic)
        r = vmesh(ic, G2, sigma=0.9, smooth=6, decim=1.2)
        add(f"x_internal_capsule_{s}", "cns_deep", "内囊" + ("（右）" if s == "r" else "（左）"), "Internal capsule" + (", right" if s == "r" else ", left"),
            "位于背侧丘脑、尾状核与豆状核之间的白质板，水平切面上呈尖向内侧的“><”形：前肢在尾状核头与豆状核之间（额桥束、丘脑前辐射），膝部有皮质核束，后肢在背侧丘脑与豆状核之间（皮质脊髓束、丘脑中央辐射，后部有视辐射和听辐射）。"
            "内囊由豆纹动脉等供血，这些细小动脉破裂或闭塞（内囊出血或梗死）会引起对侧偏瘫、偏身感觉障碍和对侧同向偏盲，即“三偏”征。", *r)
        cr, rn, mb = f"b_base_of_peduncle_{s}", f"b_red_nucleus_{s}", f"b_midbrain_{s}"
        P = V_(cr, rn); G3 = Grid(P.min(0) - 5, P.max(0) + 5, 0.6)
        mC, mR = voxelize(G3, cr), voxelize(G3, rn)
        dC, dR = dist_to(G3, mC), dist_to(G3, mR)
        dCR = float(np.linalg.norm(mesh(cr)[0].mean(0) - mesh(rn)[0].mean(0)))
        yR = mesh(rn)[0][:, 1]
        X, Y, Z = np.meshgrid(*G3.coords(), indexing="ij")
        sn = (~mC) & (~mR) & (dC < 2.4) & (dR > 1.0) & (dR < dCR) & (Y > yR.min() - 6) & (Y < yR.max() + 2)
        sn = largest(sn)
        r = vmesh(sn, G3, sigma=0.6, smooth=4)
        add(f"x_substantia_nigra_{s}", "cns_deep", "黑质" + ("（右）" if s == "r" else "（左）"), "Substantia nigra" + (", right" if s == "r" else ", left"),
            "中脑内位于大脑脚底与被盖之间的板状灰质，从上丘延伸到下丘平面。致密部的多巴胺能神经元发出黑质纹状体纤维到纹状体，这些神经元变性是帕金森病的病理基础；网状部是基底核的输出核之一。", *r)


# ================================================================ 2. peritoneum
def peritoneum():
    walls = ["diaph", "b_transversalis_fascia", "recta_r", "recta_l", "b_psoas_major_r", "b_psoas_major_l", "b_quadratus_lumborum_muscle_r", "b_quadratus_lumborum_muscle_l",
             "b_iliacus_muscle_r", "b_iliacus_muscle_l", "b_sacrum", "b_coccyx", "b_hip_bone_r", "b_hip_bone_l", "b_inguinal_ligament_r", "b_inguinal_ligament_l", "t11", "t12", "l1",
             "b_vertebra_l2", "b_vertebra_l3", "b_vertebra_l4", "b_vertebra_l5"]
    walls += [k for k in MAN if MAN[k][0]["group"] in ("mus_ab_wall",) or any(w in k for w in ("levator_ani", "iliococcygeus", "pubococcygeus", "pubo_analis", "obturator_internus", "coccygeus_muscle", "piriformis_muscle"))]
    walls = [w for w in dict.fromkeys(walls) if w in MAN]
    lev = [k for k in MAN if any(w in k for w in ("iliococcygeus", "pubococcygeus", "pubo_analis", "coccygeus_muscle")) and MAN[k][0]["group"].startswith("mus")]
    lo = np.minimum(V_("diaph").min(0), V_("b_hip_bone_r", "b_hip_bone_l").min(0)); hi = np.maximum(V_("diaph").max(0), V_("b_hip_bone_r", "b_hip_bone_l").max(0))
    lo[2] = min(lo[2], V_("b_vertebra_l3")[:, 2].min()); hi[2] = max(hi[2], V_("recta_r")[:, 2].max())
    G = Grid(lo, hi, 3.0)
    W = voxelize(G, walls, fill=True)
    LV = voxelize(G, lev, fill=True)
    y_lev = float(V_(*lev)[:, 1].max()) - 25           # below this only the inside of the levator funnel counts
    disk = ndi.generate_binary_structure(2, 1)
    cav = G.empty()
    ys = G.coords()[1]
    for j in range(G.n[1]):
        Sl = (LV[:, j, :] if ys[j] < y_lev else W[:, j, :])
        if not Sl.any(): continue
        Sc = ndi.binary_closing(np.pad(Sl, 6), disk, iterations=5)[6:-6, 6:-6]
        Fl = ndi.binary_fill_holes(Sc)
        cav[:, j, :] = Fl & ~ndi.binary_dilation(Sl, disk, iterations=1)
    seed = G.ijk(V_("b_jejunum").mean(0))
    lab, n = ndi.label(cav); cav = lab == lab[tuple(seed)]
    print("  peritoneal cavity voxels", int(cav.sum()))
    retro = ["b_kidney_r", "b_kidney_l", "b_suprarenal_gland_r", "b_suprarenal_gland_l", "b_ureter_r", "b_ureter_l", "b_pancreas", "b_duodenum", "b_ascending_colon",
             "b_descending_colon", "b_rectum", "b_urinary_bladder", "b_prostate", "b_seminal_gland_r", "b_seminal_gland_l", "b_inferior_vena_cava_abdominal_part"]
    retro += [k for k in MAN if ("abdominal_aorta" in k or "common_iliac" in k) and MAN[k][0]["group"].startswith(("art", "vein"))]
    retro = [k for k in retro if k in MAN]
    R = voxelize(G, retro, dilate=1)
    Pm = largest(cav & ~R)
    Pm = ndi.binary_opening(Pm, iterations=1)
    Pm = largest(Pm)
    r = vmesh(Pm, G, sigma=1.3, smooth=10, decim=5.0)
    add("x_peritoneum", "perit", "腹膜（壁腹膜）", "Parietal peritoneum",
        "衬于腹、盆壁内面的浆膜。壁腹膜和覆盖在脏器表面的脏腹膜相互移行，围成腹膜腔——男性完全封闭，女性经输卵管、子宫和阴道与外界相通。腹膜腔内只有少量浆液，脏器都在腹膜腔之外、被腹膜不同程度地包被："
        "胃、空回肠、横结肠、乙状结肠、脾等几乎全被包被（腹膜内位器官）；肝、胆囊、升结肠、降结肠、膀胱等三面被包被（腹膜间位器官）；肾、肾上腺、输尿管、胰、十二指肠大部分只有前面被覆盖（腹膜外位器官）。"
        "这里的面是腹膜腔的外边界：贴着腹前外侧壁和膈的下面，在后方从腹膜外位器官的前面越过。壁腹膜受躯体神经支配，痛觉定位准确，腹膜炎时有明显的压痛和反跳痛。", *r)
    return G, Pm, W


# ================================================================ 3. peritoneal folds, lesser sac, recesses
def split_mesh(pid, keep):
    """keep(centroids) -> bool mask over triangles; returns (V, F) of the kept triangles"""
    V, F = mesh(pid)
    c = V[F].mean(1); m = keep(c)
    f = F[m]; u, inv = np.unique(f, return_inverse=True)
    return V[u], inv.reshape(-1, 3)


def bridge(pa, pb, axis, n_rows=14, frac=(0.2, 0.8), near=None, cols=7):
    """a sheet spanning the gap between two organs: rows along `axis`, each row joins the closest points"""
    A, B = mesh(pa)[0], mesh(pb)[0]
    if near is not None:
        A = A[np.linalg.norm(A - near, axis=1) < 45]; B = B[np.linalg.norm(B - near, axis=1) < 60]
    tb = cKDTree(B)
    d, j = tb.query(A)
    close = A[d < np.quantile(d, 0.25)]
    ax = np.asarray(axis, float)
    t = close @ ax
    rows = []
    for tt in np.linspace(np.quantile(t, frac[0]), np.quantile(t, frac[1]), n_rows):
        sel = close[np.abs(close @ ax - tt) < 6]
        if not len(sel): continue
        dd, jj = tb.query(sel); k = int(np.argmin(dd))
        a, b = sel[k], B[jj[k]]
        rows.append([a + (b - a) * u for u in np.linspace(0, 1, cols)])
    if len(rows) < 3: return None
    rows = np.array(rows)
    for _ in range(3):   # smooth the two edges along the rows
        rows[1:-1] = (rows[:-2] + rows[1:-1] * 2 + rows[2:]) / 4
    V, F = sheet(rows)
    return slab(V, F, 1.2)


def folds(G, Pm):
    org = {k: voxelize(G, k) for k in ("liver", "stomach", "spleen", "b_pancreas", "b_kidney_r", "b_kidney_l", "b_transverse_colon", "b_duodenum", "b_urinary_bladder", "b_rectum",
                                       "b_lesser_omentum", "b_ascending_colon", "b_jejunum", "b_ileum") if k in MAN}
    allorg = np.zeros_like(Pm)
    for v in org.values(): allorg |= v
    X, Y, Z = np.meshgrid(*G.coords(), indexing="ij")
    free = Pm & ~ndi.binary_dilation(allorg, iterations=1)
    # ---- omental bursa: columns with stomach / lesser omentum in front and pancreas / kidney behind
    front = org["stomach"] | org["b_lesser_omentum"]
    back = org["b_pancreas"] | org["b_kidney_l"] | voxelize(G, ["b_suprarenal_gland_l", "diaph"] if "diaph" in MAN else ["b_suprarenal_gland_l"])
    zf = np.where(front.any(2), np.argmax(front, axis=2), -1)                       # most posterior front voxel (smallest z index)
    zb = np.where(back.any(2), back.shape[2] - 1 - np.argmax(back[:, :, ::-1], axis=2), -1)   # most anterior back voxel
    pv = mesh("b_hepatic_portal_vein")[0]
    xr = pv[:, 0].max() - 2
    tc = mesh("b_transverse_colon")[0]
    ylo = np.quantile(tc[:, 1], 0.6)
    bur = G.empty()
    xs, ys, zs = G.coords()
    for i in range(G.n[0]):
        if xs[i] < xr: continue
        for j in range(G.n[1]):
            if ys[j] < ylo: continue
            a, b_ = zf[i, j], zb[i, j]
            if a > 0 and b_ > 0 and a - b_ > 1:
                bur[i, j, b_ + 1:a] = True
    bur &= ~allorg
    bur = largest(ndi.binary_opening(bur, iterations=1))
    r = vmesh(bur, G, sigma=1.1, smooth=8, decim=3.0)
    if r:
        add("x_omental_bursa", "space", "网膜囊（小腹膜腔）", "Omental bursa (lesser sac)",
            "位于小网膜和胃后方、胰前方的扁窄腹膜腔隙，是腹膜腔的一部分。前壁为小网膜、胃后壁和胃结肠韧带，后壁为覆盖胰、左肾、左肾上腺的腹膜，上壁为肝尾状叶和膈，下壁为横结肠及其系膜，左侧到脾门（脾隐窝），右侧经网膜孔与大腹膜腔相通。"
            "胃后壁穿孔时胃内容物先积聚在网膜囊内；胰腺炎渗液也常积于此，形成胰腺假性囊肿。这里画的是一个“潜在腔隙”，实际上前后壁大部分贴在一起。", *r)
    # ---- epiploic foramen: between the portal vein (free edge of lesser omentum) and the IVC
    ivc = mesh("b_inferior_vena_cava_abdominal_part")[0]
    du = mesh("b_duodenum")[0]
    pv2 = pv[(pv[:, 1] > du[:, 1].max() - 5)]
    d, j = cKDTree(ivc).query(pv2)
    k = int(np.argmin(d)); c = (pv2[k] + ivc[j[k]]) / 2
    ax = unit(np.array([1.0, 0, 0.15]))
    u1 = unit(np.cross(ax, [0, 1, 0])); u2 = np.cross(ax, u1)
    Vt, Ft = tube([c + 8 * (math.cos(t) * u1 + math.sin(t) * u2) for t in np.linspace(0, 2 * math.pi, 25)], 1.4)
    add("x_epiploic_foramen", "space", "网膜孔（Winslow 孔）", "Omental (epiploic) foramen",
        "网膜囊通大腹膜腔的唯一孔道，约可容 1–2 指。前界为肝十二指肠韧带游离缘（内有肝门静脉、肝固有动脉和胆总管），后界为覆盖下腔静脉的腹膜，上界为肝尾状叶，下界为十二指肠上部。手术时把示指伸入网膜孔、拇指在前方捏住肝十二指肠韧带，可以暂时阻断入肝血流（Pringle 手法）。这里用环标出孔的位置。", Vt, Ft)
    # ---- hepatorenal recess (Morison pouch) and rectovesical pouch
    dL, dK = dist_to(G, org["liver"]), dist_to(G, org["b_kidney_r"])
    hr = free & (dL < 14) & (dK < 14) & (X < MID)
    hr = largest(hr)
    r = vmesh(hr, G, sigma=1.0, smooth=6, decim=2.5)
    if r:
        add("x_hepatorenal_recess", "space", "肝肾隐窝（Morison 陷凹）", "Hepatorenal recess (Morison pouch)",
            "位于肝右叶后下面与右肾、结肠右曲之间的腹膜腔隙。仰卧位时是腹膜腔的最低部位，腹腔积液、积血和腹膜炎渗液首先在这里积聚；创伤超声检查（FAST）首先查看这里。", *r)
    bl = mesh("b_urinary_bladder")[0]
    dB, dR = dist_to(G, org["b_urinary_bladder"]), dist_to(G, org["b_rectum"])
    rv = free & (dB < 16) & (dR < 16) & (Y < bl[:, 1].max() + 5)
    rv = largest(rv)
    r = vmesh(rv, G, sigma=1.0, smooth=6, decim=2.5)
    if r:
        add("x_rectovesical_pouch", "space", "直肠膀胱陷凹", "Rectovesical pouch",
            "男性腹膜从直肠前面反折到膀胱后面形成的陷凹，站立或半卧位时是腹膜腔的最低部位，盆腔积液、积脓多在此处，可经直肠指检触到或经直肠穿刺引流。女性相应部位是直肠子宫陷凹（Douglas 腔）。", *r)
    # ---- liver ligaments: bare area, coronary and triangular ligaments, falciform ligament
    H = 2.0
    Lv, Lf = mesh("liver"); Dv = mesh("diaph")[0]
    G2 = Grid(np.minimum(Lv.min(0), Dv.min(0)) - 4, np.maximum(Lv.max(0), Dv.max(0)) + 4, H)
    mL = voxelize(G2, "liver")
    lc = Lv.mean(0)
    dd = cKDTree(Dv).query(Lv)[0]
    gap = float(np.quantile(dd, 0.02))
    con = (dd < gap + 4.0) & (Lv[:, 2] < lc[2] + 10) & (Lv[:, 1] > lc[1] - 15)
    nbr = [[] for _ in range(len(Lv))]
    for a_, b_, c_ in Lf:
        nbr[a_] += [b_, c_]; nbr[b_] += [a_, c_]; nbr[c_] += [a_, b_]
    # keep the largest connected contact patch
    lab = -np.ones(len(Lv), int); best, bsz = -1, 0
    for i in np.where(con)[0]:
        if lab[i] >= 0: continue
        st, comp = [i], 0; lab[i] = i
        while st:
            u = st.pop(); comp += 1
            for w in nbr[u]:
                if con[w] and lab[w] < 0: lab[w] = i; st.append(w)
        if comp > bsz: best, bsz = i, comp
    con = lab == best
    hop = np.full(len(Lv), 99); fr = [i for i in np.where(con)[0] if any(not con[w] for w in nbr[i])]
    for i in fr: hop[i] = 0
    k = 0
    while fr and k < 4:
        nf = []
        for u in fr:
            for w in nbr[u]:
                if con[w] and hop[w] > k + 1: hop[w] = k + 1; nf.append(w)
        fr = nf; k += 1
    print("  liver-diaphragm gap", round(gap, 1), "contact vertices", int(con.sum()))
    fn = np.cross(Lv[Lf[:, 1]] - Lv[Lf[:, 0]], Lv[Lf[:, 2]] - Lv[Lf[:, 0]])
    Nn = np.zeros_like(Lv)
    for j in range(3): np.add.at(Nn, Lf[:, j], fn)
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    xs_c = Lv[con, 0]; x0, x1 = np.quantile(xs_c, 0.02), np.quantile(xs_c, 0.98)
    def patch(vsel, off):
        m = vsel[Lf].all(1); f = Lf[m]
        if not len(f): return None
        u, inv = np.unique(f, return_inverse=True)
        return Lv[u] + Nn[u] * off, inv.reshape(-1, 3)
    rimv = con & (hop <= 3); inv_ = con & (hop > 3)
    for pid, zh, en, vs, d_ in (
        ("x_bare_area_of_liver", "肝裸区", "Bare area of liver", inv_,
         "肝膈面后部没有腹膜覆盖、直接与膈相贴的区域，由冠状韧带上、下层围成。这里肝与膈之间只有结缔组织，肝的感染可以经此蔓延到膈下或胸腔。"),
        ("x_coronary_ligament", "冠状韧带", "Coronary ligament", rimv & (Lv[:, 0] > x0 + 18) & (Lv[:, 0] < x1 - 18),
         "腹膜从膈下面反折到肝膈面形成的前后两层，两层之间即肝裸区。前层向前与镰状韧带相续，两层在左右两端合成三角韧带。"),
        ("x_right_triangular_ligament", "右三角韧带", "Right triangular ligament", con & (Lv[:, 0] <= x0 + 18),
         "冠状韧带上、下两层在肝右叶右端合成的三角形皱襞，连于膈。"),
        ("x_left_triangular_ligament", "左三角韧带", "Left triangular ligament", con & (Lv[:, 0] >= x1 - 18),
         "冠状韧带两层在肝左叶左端合成的皱襞，连于膈，内常含小血管和迷走的胆管，切断时要结扎。")):
        r = patch(vs, 0.8 if "bare" in pid else 1.4)
        if r: add(pid, "perit", zh, en, d_, *r)
    # falciform ligament: a sagittal sheet between the liver and the anterior wall / diaphragm, with the round ligament in its free edge
    import pickle
    teres = None
    try:
        teres = np.array([e for e in pickle.load(open(D + "sch_paths.pkl", "rb")) if e[0] == "s_ligamentum_teres"][0][2][0])
    except Exception as e:
        print("  no teres path", e)
    xf = float(np.median(teres[:, 0])) if teres is not None else float(Lv[:, 0].mean())
    wall = voxelize(G2, [k for k in ("b_transversalis_fascia", "recta_r", "recta_l", "diaph") if k in MAN], fill=False)
    wall = ndi.binary_dilation(wall, iterations=1)
    i0 = G2.ijk([xf, 0, 0])[0]
    rows = []
    c2 = np.array([xf, lc[1] - 5, lc[2]])
    for ang in np.linspace(math.radians(-25), math.radians(115), 46):
        dirv = np.array([0, math.sin(ang), math.cos(ang)])
        pts = c2 + dirv[None, :] * np.arange(0, 220, H / 2)[:, None]
        I = G2.ijk(pts); ok = np.all((I >= 0) & (I < G2.n), axis=1)
        I = I[ok]; pts = pts[ok]
        inL = mL[tuple(I.T)]; inW = wall[tuple(I.T)]
        if not inL.any(): continue
        e = len(inL) - 1 - int(np.argmax(inL[::-1]))      # last liver sample
        wh = np.where(inW[e:])[0]
        if not len(wh): continue
        w = e + int(wh[0])
        if (w - e) * H / 2 > 45: continue
        rows.append([pts[e] + (pts[w] - pts[e]) * u for u in np.linspace(0, 1, 6)])
    if teres is not None:
        tw = [p for p in teres if p[1] < lc[1]]
        for p in tw[::2]:
            pp = np.array([xf, p[1], p[2]])
            pts = pp + np.array([0, 0, 1.0])[None, :] * np.arange(0, 80, H / 2)[:, None]
            I = G2.ijk(pts); ok = np.all((I >= 0) & (I < G2.n), axis=1)
            wh = np.where(wall[tuple(I[ok].T)])[0]
            if not len(wh): continue
            q = pts[ok][int(wh[0])]
            rows.insert(0, [pp + (q - pp) * u for u in np.linspace(0, 1, 6)])
    if len(rows) > 4:
        Vf, Ff = sheet(np.array(rows)); Vf, Ff = slab(Vf, Ff, 1.4)
        add("x_falciform_ligament", "perit", "镰状韧带", "Falciform ligament",
            "腹膜从腹前壁上部和膈下面连到肝膈面的双层矢状皱襞，大致位于正中线右侧，把肝分为左、右叶（解剖学分叶）。其下缘游离、增厚，内含肝圆韧带（胚胎时期脐静脉闭锁而成），从脐连到肝的脐切迹；门静脉高压时附脐静脉开放，在脐周形成“海蛇头”。", Vf, Ff)
    # ---- lesser omentum split into hepatogastric and hepatoduodenal ligaments
    xcut = float(pv[:, 0].max()) + 6
    Vh, Fh = split_mesh("b_lesser_omentum", lambda c: c[:, 0] < xcut)
    Vg, Fg = split_mesh("b_lesser_omentum", lambda c: c[:, 0] >= xcut)
    add("x_hepatoduodenal_ligament", "perit", "肝十二指肠韧带", "Hepatoduodenal ligament",
        "小网膜的右侧部，连于肝门与十二指肠上部之间，右缘游离，构成网膜孔的前界。内有三个重要结构：右前方为胆总管，左前方为肝固有动脉，两者后方为肝门静脉。", Vh, Fh,
        tail="原始数据的小网膜是一个整体，这里按肝门静脉左缘把它分为肝十二指肠韧带和肝胃韧带，分界是示意的。")
    add("x_hepatogastric_ligament", "perit", "肝胃韧带", "Hepatogastric ligament",
        "小网膜的左侧大部分，连于肝门、静脉韧带裂与胃小弯之间，内有胃左、右动静脉和胃小弯侧的淋巴结、迷走神经分支。", Vg, Fg,
        tail="原始数据的小网膜是一个整体，这里按肝门静脉左缘把它分为肝十二指肠韧带和肝胃韧带，分界是示意的。")
    # ---- mesocolon split into transverse and sigmoid parts
    sg = mesh("b_sigmoid_colon")[0]
    ycut = (float(tc[:, 1].min()) + float(sg[:, 1].max())) / 2
    for pid, zh, en, f, d_ in (
        ("x_transverse_mesocolon", "横结肠系膜", "Transverse mesocolon", lambda c: c[:, 1] >= ycut,
         "把横结肠连于腹后壁的双层腹膜，根部横过十二指肠降部、胰头和胰体前面。内有中结肠动静脉、淋巴管和神经。横结肠系膜把腹膜腔分为结肠上区和结肠下区。"),
        ("x_sigmoid_mesocolon", "乙状结肠系膜", "Sigmoid mesocolon", lambda c: c[:, 1] < ycut,
         "把乙状结肠连于盆壁的腹膜皱襞，根部呈倒“V”形附着于左髂窝和骶骨前面，内有乙状结肠动静脉和直肠上动静脉。系膜较长，乙状结肠活动度大，是肠扭转的好发部位。")):
        Vm, Fm = split_mesh("b_mesocolon", f)
        if len(Fm): add(pid, "perit", zh, en, d_, Vm, Fm, tail="形态取自原始数据的结肠系膜；原始数据只有横结肠这一部分。", src=["Mesocolon"])
        elif "sigmoid" in pid:
            r = bridge("b_sigmoid_colon", "b_sacrum", [1, 0, 0], frac=(0.1, 0.9))
            if r: add(pid, "perit", zh, en, d_, *r)
    # ---- mesentery of the small intestine: root plus fan
    du3 = du[du[:, 1] < np.quantile(du[:, 1], 0.35)]
    djf = du3[np.argmax(du3[:, 0])] + np.array([0, 8, 10])            # duodenojejunal flexure (left of L2)
    ce = mesh("b_caecum")[0]
    ilc = ce[np.argmax(ce[:, 0])] + np.array([-5, 10, -8])               # ileocaecal junction region (right sacroiliac)
    root = [djf + (ilc - djf) * u for u in np.linspace(0, 1, 18)]
    root = [p + np.array([0, 0, 6]) for p in root]
    Vr, Fr = tube(root, 4.0)
    gut = np.concatenate([mesh("b_jejunum")[0], mesh("b_ileum")[0]])
    tg = cKDTree(gut)
    rows = []
    for k, p in enumerate(root):
        dirv = unit(np.array([0, -0.25, 1.0]) + 0.5 * unit(gut.mean(0) - p))
        hit = None
        for dd in np.arange(8, 160, 2.0):
            q = p + dirv * dd
            if tg.query(q)[0] < 4: hit = q; break
        if hit is None: hit = p + dirv * 60
        rows.append([p + (hit - p) * u for u in np.linspace(0, 1, 9)])
    Vs, Fs = sheet(np.array(rows)); Vs, Fs = slab(Vs, Fs, 1.2)
    Vm = np.concatenate([Vr, Vs]); Fm = np.concatenate([Fr, Fs + len(Vr)])
    add("x_mesentery", "perit", "小肠系膜（肠系膜）", "Mesentery of small intestine",
        "把空肠和回肠连于腹后壁的扇形双层腹膜。系膜根长约 15 cm，从第 2 腰椎左侧的十二指肠空肠曲斜向右下，到右骶髂关节前方，依次越过十二指肠水平部、腹主动脉、下腔静脉、右输尿管和右腰大肌；肠缘则长达 5–7 m，因而形成许多皱褶。系膜内有肠系膜上动静脉的空回肠支、淋巴结和神经。"
        "这里粗线表示系膜根，扇面是示意的，没有画出系膜的皱褶。", Vm, Fm)
    # ---- gastrosplenic, splenorenal and gastrocolic ligaments
    sp_c = mesh("spleen")[0]
    hil = sp_c[np.argsort(np.linalg.norm(sp_c - mesh("stomach")[0].mean(0), axis=1))[:200]].mean(0)
    r = bridge("spleen", "stomach", [0, 1, 0], near=hil)
    if r: add("x_gastrosplenic_ligament", "perit", "胃脾韧带", "Gastrosplenic ligament",
              "连于胃底、胃大弯上部与脾门之间的双层腹膜，是网膜囊左界的一部分，内有胃短动静脉和胃网膜左动静脉的起始部。脾切除时需切断此韧带并结扎胃短血管。", *r)
    hil2 = sp_c[np.argsort(np.linalg.norm(sp_c - mesh("b_kidney_l")[0].mean(0), axis=1))[:200]].mean(0)
    r = bridge("spleen", "b_kidney_l", [0, 1, 0], near=hil2)
    if r: add("x_splenorenal_ligament", "perit", "脾肾韧带", "Splenorenal ligament",
              "连于脾门与左肾前面之间的双层腹膜，内有脾动静脉和胰尾。脾切除时要先切开此韧带才能把脾翻出。", *r)
    r = bridge("stomach", "b_transverse_colon", [1, 0, 0], frac=(0.15, 0.85))
    if r: add("x_gastrocolic_ligament", "perit", "胃结肠韧带", "Gastrocolic ligament",
              "大网膜连于胃大弯与横结肠之间的部分，内有胃网膜左、右血管弓。切开胃结肠韧带是进入网膜囊、显露胰腺和胃后壁的常用途径。", *r,
              tail="原始数据的大网膜没有单独分出这一部分，这里在胃大弯和横结肠之间补出示意的韧带面。")


# ================================================================ 4. missing nerves of the orbit and maxillary region
def centerline(pid, nb=14, axis=None, V=None):
    V = mesh(pid)[0] if V is None else V
    c = V.mean(0)
    if axis is None:
        u, sv, vt = np.linalg.svd(V - c, full_matrices=False); axis = vt[0]
    t = (V - c) @ axis
    edges = np.linspace(t.min(), t.max(), nb + 1)
    pts = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (t >= a) & (t <= b)
        if m.sum() > 2: pts.append(V[m].mean(0))
    return np.array(pts)


def sch_path(pid):
    import pickle
    for e in pickle.load(open(D + "sch_paths.pkl", "rb")):
        if e[0] == pid: return np.array(e[2][0])
    return None


def top_track(pid, axis_z=True, n=6, up=1.6):
    V = mesh(pid)[0]
    t = V[:, 2]; edges = np.linspace(np.quantile(t, 0.08), np.quantile(t, 0.92), n + 1)
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (t >= a) & (t <= b)
        if m.sum(): w = V[m]; out.append(w[np.argmax(w[:, 1])] + np.array([0, up, 0]))
    return np.array(out)


def nerves():
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        on = mesh(f"b_ophthalmic_nerve_{s}")[0]
        on_end = on[np.argsort(-on[:, 2])[:6]].mean(0)
        lev = top_track(f"b_levator_palpebrae_superioris_{s}")
        so, st_ = sch_path(f"s_supraorbital_n_{s}"), sch_path(f"s_supratrochlear_n_{s}")
        so0 = so[np.argmin(so[:, 2])] if so is not None else lev[-1] + np.array([0, 2, 8])
        st0 = st_[np.argmin(st_[:, 2])] if st_ is not None else so0 + lat(s) * -10
        split = lev[-2] + np.array([0, 0.8, 0])
        P = [on_end] + [p for p in lev[1:-1]] + [split]
        V1, F1 = tube(P, 1.1, 0.95)
        V2, F2 = tube([split, (split + so0) / 2 + np.array([0, 0.6, 0]), so0], 0.85)
        V3, F3 = tube([split, (split + st0) / 2 + np.array([0, 0.6, 0]), st0], 0.6)
        Vf = np.concatenate([V1, V2, V3]); Ff = np.concatenate([F1, F2 + len(V1), F3 + len(V1) + len(V2)])
        add(f"x_frontal_nerve_{s}", "nerve_head", "额神经" + sz, "Frontal nerve" + se,
            "眼神经最大的分支，经眶上裂入眶，在上睑提肌上面前行，分为眶上神经和滑车上神经，分布于额部、上睑和头顶前部的皮肤。", Vf, Ff)
        lr = top_track(f"b_lateral_rectus_muscle_{s}", up=1.4)
        lg = mesh(f"b_lacrimal_gland_{s}")[0].mean(0)
        V_l, F_l = tube([on_end + lat(s) * 1.5] + [p for p in lr[1:-1]] + [lg], 0.7)
        add(f"x_lacrimal_nerve_{s}", "nerve_head", "泪腺神经" + sz, "Lacrimal nerve" + se,
            "眼神经最细的分支，沿外直肌上缘前行到泪腺，分布于泪腺、结膜和上睑外侧的皮肤。来自翼腭神经节的副交感节后纤维经颧神经交通支加入泪腺神经，支配泪腺分泌。", V_l, F_l)
        opt = centerline(f"b_optic_nerve_ii_{s}", 6)
        omid = opt[len(opt) // 2] + np.array([0, 3.2, 0])
        mr = top_track(f"b_medial_rectus_muscle_{s}", up=1.4)
        ae = mesh(f"b_anterior_ethmoidal_artery_{s}")[0]
        aef = ae[np.argmax(np.abs(ae[:, 0] - MID))]
        mc = mr[-1] + np.array([0, 2, 6])
        V_n, F_n = tube([on_end - lat(s) * 1.0 - np.array([0, 1.5, 0]), omid, mr[2], aef], 0.85)
        V_n2, F_n2 = tube([mr[2], mr[-2], mc], 0.55)
        add(f"x_nasociliary_nerve_{s}", "nerve_head", "鼻睫神经" + sz, "Nasociliary nerve" + se,
            "眼神经的分支，经总腱环内入眶，越过视神经上方到眶内侧壁，沿内直肌上缘前行。发出睫状长神经（含瞳孔开大肌的交感纤维和角膜感觉纤维，是角膜反射的传入支）、到睫状神经节的感觉根、筛后神经和筛前神经（到鼻腔和鼻背、鼻尖的皮肤），终支为滑车下神经（到内眦附近）。鼻尖出现带状疱疹提示鼻睫神经受累、可能波及角膜。",
            np.concatenate([V_n, V_n2]), np.concatenate([F_n, F_n2 + len(V_n)]))
        mx = mesh(f"b_maxillary_nerve_{s}")[0]
        mx_end = mx[np.argsort(-mx[:, 2])[:6]].mean(0)
        ioa = centerline(f"b_infra_orbital_artery_{s}", 10)
        if np.linalg.norm(ioa[0] - mx_end) > np.linalg.norm(ioa[-1] - mx_end): ioa = ioa[::-1]
        P = [mx_end] + [p + lat(s) * -1.2 + np.array([0, 0.8, 0]) for p in ioa]
        Vi, Fi = tube(P, 1.2, 0.9)
        add(f"x_infraorbital_nerve_{s}", "nerve_head", "眶下神经" + sz, "Infraorbital nerve" + se,
            "上颌神经的终支，经眶下裂入眶，在眶下沟、眶下管内前行，出眶下孔到面部，分布于下睑、鼻侧、颊部和上唇的皮肤和黏膜；在管内发出上牙槽前、中神经到上颌牙。上颌骨骨折累及眶下管时可出现面颊和上唇麻木。眶下孔位于眶下缘中点下方约 1 cm，是眶下神经阻滞的部位。", Vi, Fi)
        zb = mesh(f"b_zygomatic_bone_{s}")[0]
        lrm = mesh(f"b_lateral_rectus_muscle_{s}")[0]
        iof = lrm[np.argmin(lrm[:, 2])] + np.array([0, -7, 2]) - lat(s) * 2
        zo = zb[np.argmin(np.linalg.norm(zb - lrm.mean(0) - np.array([0, -4, 8]), axis=1))]
        zt = zb[np.argmin(zb[:, 2] - 0.5 * (zb @ lat(s)))] + lat(s) * 1.5
        zf = zb[np.argmax(zb[:, 2] + 0.8 * (zb @ lat(s)))] + np.array([0, 0, 1.2])
        Vz, Fz = tube([mx_end, iof, zo], 0.75)
        Vz2, Fz2 = tube([zo, (zo + zt) / 2, zt], 0.5)
        Vz3, Fz3 = tube([zo, (zo + zf) / 2, zf], 0.5)
        add(f"x_zygomatic_nerve_{s}", "nerve_head", "颧神经" + sz, "Zygomatic nerve" + se,
            "上颌神经在翼腭窝发出，经眶下裂入眶，沿眶外侧壁前行，分为颧颞支（到颞前部皮肤）和颧面支（到颧部皮肤）。它还把来自翼腭神经节的副交感节后纤维经交通支送到泪腺神经，控制泪腺分泌。",
            np.concatenate([Vz, Vz2, Vz3]), np.concatenate([Fz, Fz2 + len(Vz), Fz3 + len(Vz) + len(Vz2)]))
        pg = mesh(f"s_pterygopalatine_ganglion_{s}")[0].mean(0) if f"s_pterygopalatine_ganglion_{s}" in MAN else None
        gpa = centerline(f"b_greater_palatine_artery_{s}", 10)
        if pg is None: pg = gpa[0]
        if np.linalg.norm(gpa[0] - pg) > np.linalg.norm(gpa[-1] - pg): gpa = gpa[::-1]
        Vg, Fg = tube([pg] + [p - lat(s) * 1.0 for p in gpa], 0.8, 0.6)
        add(f"x_greater_palatine_nerve_{s}", "nerve_head", "腭大神经" + sz, "Greater palatine nerve" + se,
            "从翼腭神经节下行，经翼腭管出腭大孔，在硬腭下面前行，分布于硬腭的黏膜、腺体和腭侧牙龈。腭大孔位于第 3 磨牙内侧，是腭大神经阻滞麻醉的部位。", Vg, Fg)


# ================================================================ 5. small organs and folds
def small():
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        V, F = mesh(f"b_inferior_nasal_concha_bone_{s}")
        c = V.mean(0)
        for pid, zh, en, sc, dy, dz, d_ in (
            ("x_middle_nasal_concha", "中鼻甲", "Middle nasal concha", (0.95, 0.9, 0.8), 15.5, -5,
             "筛骨的一部分，从鼻腔外侧壁向内下卷曲，下方为中鼻道。中鼻道内有半月裂孔和筛漏斗，额窦、上颌窦和前、中筛窦都开口于此，是鼻内镜手术的关键区域。"),
            ("x_superior_nasal_concha", "上鼻甲", "Superior nasal concha", (0.75, 0.6, 0.45), 26, -15,
             "筛骨的一部分，最小，位于中鼻甲后上方，下方为上鼻道，后筛窦开口于上鼻道。上鼻甲和鼻中隔上部的黏膜是嗅区。")):
            W = (V - c) * np.array(sc) + c + np.array([0, dy, dz]) + lat(s) * -1.0
            add(f"{pid}_{s}", "bone_head", zh + sz, en + se, d_, W, F, tail="原始数据里没有，这里按下鼻甲的形态缩小、上移画出示意位置。")
        mx = mesh(f"b_maxilla_{s}")[0]
        eye = mesh(f"b_anterior_segment_of_eyeball_{s}")[0].mean(0)
        body = mx[(mx[:, 1] < eye[1] - 12) & (mx[:, 1] > eye[1] - 48) & (np.abs(mx[:, 0] - MID) > 14)]
        cc = body.mean(0)
        G = Grid(cc - 30, cc + 30, 1.0)
        X, Y, Z = np.meshgrid(*G.coords(), indexing="ij")
        from scipy.spatial import Delaunay
        hull = Delaunay(body)
        P = np.stack([X, Y, Z], -1).reshape(-1, 3)
        inside = (hull.find_simplex(P) >= 0).reshape(X.shape)
        inside = ndi.binary_erosion(inside, iterations=2)
        ell = (((X - cc[0]) / 15) ** 2 + ((Y - cc[1] - 1) / 15) ** 2 + ((Z - cc[2] + 2) / 17) ** 2) < 1
        sinus = largest(inside & ell)
        r = vmesh(sinus, G, sigma=1.2, smooth=6, decim=1.6)
        if r:
            add(f"x_maxillary_sinus_{s}", "bone_head", "上颌窦" + sz, "Maxillary sinus" + se,
                "最大的鼻旁窦，位于上颌骨体内，呈锥形：上壁是眶下壁，底壁是上颌骨牙槽突（与上颌第 2 前磨牙和第 1、2 磨牙的牙根很近，牙根感染可引起牙源性上颌窦炎），前壁有尖牙窝。窦口开口于中鼻道，位置高于窦底，引流不畅，因而上颌窦炎最常见。", *r)
            META[f"x_maxillary_sinus_{s}"]["col"] = 0xa9cde6
    th = mesh("thyroid")[0]
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        lobe = th[((th[:, 0] - MID) * lat(s)[0]) > 8]
        y0, y1 = lobe[:, 1].min(), lobe[:, 1].max()
        for pid, zh, en, yy in (("x_parathyroid_sup", "上甲状旁腺", "Superior parathyroid gland", y1 - 0.38 * (y1 - y0)),
                                ("x_parathyroid_inf", "下甲状旁腺", "Inferior parathyroid gland", y0 + 0.16 * (y1 - y0))):
            band = lobe[np.abs(lobe[:, 1] - yy) < 3]
            q = band[np.argmin(band[:, 2] + 0.3 * np.abs(band[:, 0] - MID))]
            Vb, Fb = blob(q + np.array([0, 0, -2.4]), (2.6, 3.0, 1.6))
            add(f"{pid}_{s}", "visc_head", zh + sz, en + se,
                "甲状旁腺是扁椭圆形的黄褐色小体，约 6 mm × 4 mm × 2 mm，通常上下各一对，贴在甲状腺侧叶后面的纤维囊内（偶尔埋在甲状腺实质内或异位到纵隔）。分泌甲状旁腺素，升高血钙。上一对位置较恒定，约在侧叶后面上、中 1/3 交界处；下一对位置变化较大，多在侧叶下端附近、甲状腺下动脉附近。"
                "甲状腺手术误切甲状旁腺会引起低钙抽搐。", Vb, Fb)
            META[f"{pid}_{s}"]["col"] = 0xc79a4f
    # vocal and vestibular folds
    tc_ = mesh("thycart")[0]
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        ar = mesh(f"b_arytenoid_cartilage_{s}")[0]
        low = ar[ar[:, 1] < np.quantile(ar[:, 1], 0.4)]
        vp = low[np.argmax(low[:, 2])]
        mid = tc_[np.abs(tc_[:, 0] - MID) < 3.5]
        ymid = vp[1] + 2
        cand = mid[np.abs(mid[:, 1] - ymid) < 4]
        ta = cand[np.argmin(cand[:, 2])] if len(cand) else mid[np.argmin(np.abs(mid[:, 1] - ymid))]
        ta = ta + np.array([0, 0, -1.5]) + lat(s) * 1.0
        for pid, zh, en, dy, inset, w, h, d_ in (
            ("x_vocal_fold", "声襞（声带）", "Vocal fold", 0.0, 0.0, 7.0, (2.0, 3.5),
             "从甲状软骨前角内面连到杓状软骨声带突的黏膜皱襞，内含声韧带和声带肌（甲杓肌内侧部）。两侧声襞之间的裂隙为声门裂，是喉腔最窄的部位。喉返神经损伤时声带麻痹，单侧声音嘶哑，双侧可引起呼吸困难。"),
            ("x_vestibular_fold", "前庭襞（室襞）", "Vestibular fold", 5.5, 1.8, 6.0, (1.5, 2.5),
             "位于声襞上方的一对黏膜皱襞，也叫室带或假声带，内含前庭韧带。两侧前庭襞之间为前庭裂；前庭襞与声襞之间向外侧的隐窝为喉室。")):
            A = vp + np.array([0, dy, 0]) + lat(s) * inset; B = ta + np.array([0, dy, 0]) + lat(s) * inset
            secs = []
            for t in np.linspace(0, 1, 12):
                m0 = A + (B - A) * t
                ww = w * (0.55 + 0.45 * math.sin(math.pi * min(1, t * 1.2)))
                secs.append([m0, m0 + lat(s) * ww + np.array([0, h[0], 0]), m0 + lat(s) * ww - np.array([0, h[1], 0])])
            secs = np.array(secs); n = len(secs)
            Vv = secs.reshape(-1, 3); Fv = []
            for i in range(n - 1):
                for a_ in range(3):
                    b_ = (a_ + 1) % 3
                    p, q, r_, t_ = i * 3 + a_, i * 3 + b_, (i + 1) * 3 + b_, (i + 1) * 3 + a_
                    Fv += [(p, q, r_), (p, r_, t_)]
            Fv += [(0, 2, 1), ((n - 1) * 3, (n - 1) * 3 + 1, (n - 1) * 3 + 2)]
            add(f"{pid}_{s}", "visc_head", zh + sz, en + se, d_, Vv, np.array(Fv))
            META[f"{pid}_{s}"]["col"] = 0xe0a8a0 if "vocal" in pid else 0xd49080
    # triangular fibrocartilage
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        ul, ra = mesh(f"b_ulna_{s}")[0], mesh(f"b_radius_{s}")[0]
        uh = ul[ul[:, 1] < ul[:, 1].min() + 6]
        sty = uh[np.argmin(uh[:, 1])]
        rd = ra[ra[:, 1] < ra[:, 1].min() + 14]
        notch = rd[np.argsort(np.linalg.norm(rd - uh.mean(0), axis=1))[:30]]
        y = uh[:, 1].min() - 1.5
        nb = notch.mean(0); spread = np.array([0, 0, 6.0])
        R1, R2 = nb - spread, nb + spread
        U = sty + (nb - sty) * 0.15
        for P_ in (R1, R2, U): P_[1] = y
        rows = [[R1 + (U - R1) * u for u in np.linspace(0, 1, 6)], [R2 + (U - R2) * u for u in np.linspace(0, 1, 6)]]
        rows = [[(np.array(a) + np.array(b)) / 2 * 0 + np.array(a) * (1 - k / 5) + np.array(b) * (k / 5) for a, b in zip(rows[0], rows[1])] for k in range(6)]
        Vt, Ft = sheet(np.array(rows)); Vt, Ft = slab(Vt, Ft, 2.0)
        add(f"x_tfcc_{s}", "joint_ul", "三角纤维软骨（关节盘）" + sz, "Triangular fibrocartilage (articular disc)" + se,
            "位于尺骨头与月骨、三角骨之间的三角形纤维软骨盘，底附于桡骨尺切迹下缘，尖附于尺骨茎突根部，把桡尺远侧关节与桡腕关节分开。它是三角纤维软骨复合体（TFCC）的核心，跌倒手撑地时易损伤，表现为腕尺侧疼痛。", Vt, Ft)
    # internal vertebral venous plexus along the spinal dura
    du = mesh("dura")[0]
    ys = np.arange(du[:, 1].min() + 15, du[:, 1].max() - 10, 8.0)
    chains = {"r": [], "l": []}
    for y in ys:
        sl = du[np.abs(du[:, 1] - y) < 4]
        if len(sl) < 6: continue
        cx = MID; hw = max(4.0, float(np.abs(sl[:, 0] - cx).max()))
        zf = float(sl[:, 2].max())
        for s in SIDES:
            chains[s].append(np.array([cx + lat(s)[0] * 0.5 * hw, y, zf + 1.6]))
    Vs, Fs = [], []; off = 0
    for s in SIDES:
        Vt, Ft = tube(chains[s], 1.2); Vs.append(Vt); Fs.append(Ft + off); off += len(Vt)
    vids = ["b_vertebra_c3", "b_vertebra_c4", "b_vertebra_c5", "c6", "c7"] + [f"t{i}" for i in range(1, 13)] + ["l1", "b_vertebra_l2", "b_vertebra_l3", "b_vertebra_l4", "b_vertebra_l5"]
    for v in vids:
        if v not in MAN: continue
        yv = float(mesh(v)[0][:, 1].mean())
        a = min(chains["r"], key=lambda p: abs(p[1] - yv)); b = min(chains["l"], key=lambda p: abs(p[1] - yv))
        if abs(a[1] - yv) > 8: continue
        mid_ = (a + b) / 2 + np.array([0, 0, 0.8])
        Vt, Ft = tube([a, mid_, b], 0.8); Vs.append(Vt); Fs.append(Ft + off); off += len(Vt)
    add("x_internal_vertebral_venous_plexus", "vein_abd", "椎内静脉丛（前部）", "Internal vertebral venous plexus (anterior)",
        "位于椎管内硬膜外隙的静脉丛，前部沿椎体和椎间盘后面纵行，在每个椎体后面有横支相连（椎体后静脉），并接受椎体静脉；后部在椎弓内面。椎内静脉丛没有静脉瓣，上通颅内硬脑膜窦，下与盆腔静脉相连，因而是盆腔、腹腔肿瘤（如前列腺癌）向椎骨和颅内转移的通路。"
        "这里只画了前部的两条纵干和横支。", np.concatenate(Vs), np.concatenate(Fs))
    # right lymphatic duct at the right venous angle
    ij, sv = mesh("ijv_r")[0], mesh("rsv")[0]
    d, j = cKDTree(sv).query(ij)
    ang = (ij[np.argmin(d)] + sv[j[np.argmin(d)]]) / 2
    P = [ang + np.array([-7, 11, -6]), ang + np.array([-4, 6, -4]), ang + np.array([-1, 1.5, -1.5])]
    Vt, Ft = tube(P, 1.3)
    add("x_right_lymphatic_duct", "lymph_head", "右淋巴导管", "Right lymphatic duct",
        "长约 1 cm 的短干，由右颈干、右锁骨下干和右支气管纵隔干汇合而成，注入右静脉角（右颈内静脉与右锁骨下静脉的汇合处），收集右上半身（右头颈、右上肢和右胸部）的淋巴，约占全身淋巴的 1/4。三条淋巴干也常各自单独注入静脉。", Vt, Ft)
    # spermatic cord and tunica vaginalis
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        dd = mesh(f"b_ductus_deferens_{s}")[0]
        te = mesh(f"b_testis_{s}")[0]
        ing = mesh(f"b_inguinal_ligament_{s}")[0]
        im = ing.mean(0)
        pubz = float(mesh("b_pubic_symphysis")[0][:, 2].max())
        cord = dd[(dd[:, 2] > pubz - 12) & (dd[:, 1] > te[:, 1].max() - 4) & (dd[:, 1] < im[1] + 30)]
        if len(cord) < 10: print("  no cord", s); continue
        P = centerline(None, 10, axis=np.array([0, -1.0, 0]), V=cord)
        deep = im + np.array([0, 14, -10]) + lat(s) * 4
        P = np.concatenate([[deep], P, [te[np.argmax(te[:, 1])] + np.array([0, 3, 0])]])
        Vc, Fc = tube(P, 5.5, 5.0)
        add(f"x_spermatic_cord_{s}", "visc_pel", "精索" + sz, "Spermatic cord" + se,
            "从腹股沟管深环到睾丸上端的柔软索状结构，长约 11.5–15 cm。内有输精管、睾丸动脉、蔓状静脉丛（精索静脉曲张即此丛扩张，多见于左侧）、输精管动静脉、神经（生殖股神经生殖支）和淋巴管，外面包着三层被膜：精索外筋膜（来自腹外斜肌腱膜）、提睾肌（来自腹内斜肌和腹横肌）和精索内筋膜（来自腹横筋膜）。", Vc, Fc)
        META[f"x_spermatic_cord_{s}"]["col"] = 0xd9b8a8
        Vt, Ft = mesh(f"b_testis_{s}")
        Nn = np.zeros_like(Vt); fn = np.cross(Vt[Ft[:, 1]] - Vt[Ft[:, 0]], Vt[Ft[:, 2]] - Vt[Ft[:, 0]])
        for j in range(3): np.add.at(Nn, Ft[:, j], fn)
        Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
        add(f"x_tunica_vaginalis_{s}", "visc_pel", "睾丸鞘膜" + sz, "Tunica vaginalis" + se,
            "来自腹膜鞘突的浆膜囊，分脏层（贴在睾丸和附睾表面）和壁层，两层在睾丸后缘相互移行，之间是鞘膜腔，内有少量浆液。鞘膜腔积液过多即鞘膜积液；鞘突未闭合则形成交通性鞘膜积液或先天性腹股沟斜疝。", Vt + Nn * 2.6, Ft)
        META[f"x_tunica_vaginalis_{s}"]["col"] = 0xd8e2e8
    # costodiaphragmatic recess: between the diaphragm and the lower chest wall, below the lung base
    wall_ids = [k for k in MAN if (k.startswith("rib") and k[3:].split("_")[0].isdigit() and int(k[3:].split("_")[0]) >= 6)
                or k in ("eic_r", "eic_l", "iic_r", "iic_l", "iicm_r", "iicm_l")]
    lung_ids = ["lung_rs", "lung_rm", "lung_ri", "lung_ls", "lung_li"]
    Dv = V_("diaph"); Lw = V_(*lung_ids)
    lo = np.minimum(Dv.min(0), Lw.min(0)) - 10; hi = np.maximum(Dv.max(0), Lw.max(0)) + 10
    hi[1] = float(np.quantile(Lw[:, 1], 0.35))
    G = Grid(lo, hi, 2.5)
    mD = voxelize(G, "diaph", fill=False); mW = voxelize(G, wall_ids); mL = voxelize(G, lung_ids, dilate=1)
    dD, dW = dist_to(G, mD), dist_to(G, mW)
    has = mL.any(1); low = np.where(has, np.argmax(mL, axis=1), 10 ** 6)
    hasd = mD.any(1); top = np.where(hasd, mD.shape[1] - 1 - np.argmax(mD[:, ::-1, :], axis=1), -1)
    J = np.arange(G.n[1])[None, :, None]
    rec = (~mL) & (~mD) & (~mW) & (dD < 11) & (dW < 11) & (J < low[:, None, :]) & (J > top[:, None, :] - 2)
    X, Y, Z = np.meshgrid(*G.coords(), indexing="ij")
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        m = rec & (((X - MID) * lat(s)[0]) > 25)
        print("  recess voxels", s, int(m.sum()))
        m = largest(m)
        r = vmesh(m, G, sigma=1.0, smooth=6, decim=3.0)
        if r:
            add(f"x_costodiaphragmatic_recess_{s}", "space", "肋膈隐窝" + sz, "Costodiaphragmatic recess" + se,
                "肋胸膜与膈胸膜转折处的半环形胸膜腔间隙，深吸气时肺下缘也不能充满它。是胸膜腔的最低部位，胸腔积液首先积聚于此（胸片上肋膈角变钝），胸膜腔穿刺多在肩胛线或腋后线第 8、9 肋间进针。", *r)


# ================================================================ 6. regional spaces
def spaces():
    H_ = {}
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        # inguinal canal along the spermatic cord between the deep and superficial rings
        cord = next((p for p in PARTS if p["id"] == f"x_spermatic_cord_{s}"), None)
        ing = mesh(f"b_inguinal_ligament_{s}")[0]; im = ing.mean(0)
        pub = mesh("b_pubic_symphysis")[0]
        tub = pub[np.argmax(pub[:, 1])] + lat(s) * 22 + np.array([0, 4, 6])
        deep = im + np.array([0, 14, -10]) + lat(s) * 4
        sup = tub + np.array([0, 10, 6])
        mid_ = (deep + sup) / 2 + np.array([0, 2, 6])
        Vc, Fc = tube([deep, mid_, sup], 8.5, 7.0)
        add(f"x_inguinal_canal_{s}", "space", "腹股沟管" + sz, "Inguinal canal" + se,
            "腹前外侧壁下部、腹股沟韧带内侧半上方的斜行肌筋膜裂隙，长 4–5 cm，男性有精索、女性有子宫圆韧带通过。两口：深环（腹环）在腹股沟韧带中点上方约 1.5 cm，是腹横筋膜的卵圆形孔；浅环（皮下环）在耻骨结节外上方，是腹外斜肌腱膜的三角形裂孔。"
            "四壁：前壁为腹外斜肌腱膜（外侧 1/3 有腹内斜肌），后壁为腹横筋膜（内侧有腹股沟镰），上壁为腹内斜肌和腹横肌的弓状下缘，下壁为腹股沟韧带。腹股沟斜疝经深环进入管内，直疝从腹股沟三角直接向前突出。", Vc, Fc)
        # femoral canal medial to the femoral vein just below the inguinal ligament
        fv = mesh(f"b_femoral_vein_{s}")[0]
        top = fv[(fv[:, 1] < im[1] - 2) & (fv[:, 1] > im[1] - 30)]
        med = top[np.argmin(top @ lat(s))] if len(top) else fv[np.argmax(fv[:, 1])]
        a = med - lat(s) * 6 + np.array([0, 4, 0]); a[1] = im[1] - 2
        b = a + np.array([0, -16, 2])
        Vc, Fc = tube([a, (a + b) / 2, b], 5.0, 2.6)
        add(f"x_femoral_canal_{s}", "space", "股管" + sz, "Femoral canal" + se,
            "股鞘内侧份的漏斗形间隙，长约 1.5 cm，位于股静脉内侧，内有脂肪和腹股沟深淋巴结（Cloquet 淋巴结）。上口为股环：前界腹股沟韧带，后界耻骨梳韧带，内侧界腔隙韧带，外侧界股静脉。腹腔内容物经股环进入股管即股疝，多见于女性；股环边界坚韧，股疝容易嵌顿。", Vc, Fc)
        # adductor canal around the femoral artery in the middle third of the thigh
        fa = centerline(f"b_femoral_artery_{s}", 16)
        fa = fa[np.argsort(-fa[:, 1])]
        fe = mesh(f"b_femur_{s}")[0]
        yH, yK = fe[:, 1].max(), fe[:, 1].min()
        pa = mesh(f"b_popliteal_artery_{s}")[0]
        y_top = yH - 0.32 * (yH - yK); y_bot = float(pa[:, 1].max()) + 4
        seg = [p for p in fa if y_bot <= p[1] <= y_top]
        if len(seg) >= 3:
            Vc, Fc = tube(seg, 9.0)
            add(f"x_adductor_canal_{s}", "space", "收肌管（Hunter 管）" + sz, "Adductor canal" + se,
                "位于大腿中 1/3 前内侧的肌间管，长约 15 cm，上口接股三角尖，下口为收肌腱裂孔通腘窝。前壁为张于股内侧肌与大收肌之间的收肌腱板（其浅面有缝匠肌覆盖），外侧壁为股内侧肌，后壁为长收肌和大收肌。管内有股动脉、股静脉、隐神经和股内侧肌支（隐神经在下端穿出前壁）。收肌管阻滞是膝关节手术后常用的镇痛方法。", Vc, Fc)
        # carpal tunnel under the flexor retinaculum
        fr = mesh(f"b_flexor_retinaculum_of_wrist_{s}")[0]
        c = fr.mean(0) + np.array([0, 0, -7.5])
        y0, y1 = fr[:, 1].min() - 4, fr[:, 1].max() + 4
        rings = []
        for y in np.linspace(y1, y0, 8):
            rings.append([np.array([c[0] + 10.5 * math.cos(t), y, c[2] + 5.5 * math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 22)[:-1]])
        rings = np.array(rings); n, m_, _ = rings.shape
        Vc = rings.reshape(-1, 3); Fc = []
        for i in range(n - 1):
            for j in range(m_):
                a_, b_ = i * m_ + j, i * m_ + (j + 1) % m_
                Fc += [(a_, b_, b_ + m_), (a_, b_ + m_, a_ + m_)]
        Vc = np.concatenate([Vc, [rings[0].mean(0), rings[-1].mean(0)]]); c0, c1 = len(Vc) - 2, len(Vc) - 1
        for j in range(m_):
            Fc += [(c0, (j + 1) % m_, j), (c1, (n - 1) * m_ + j, (n - 1) * m_ + (j + 1) % m_)]
        add(f"x_carpal_tunnel_{s}", "space", "腕管" + sz, "Carpal tunnel" + se,
            "由屈肌支持带（腕横韧带）和腕骨沟围成的骨纤维管道，内有正中神经和 9 条屈肌腱（指浅屈肌腱 4 条、指深屈肌腱 4 条和拇长屈肌腱）。管腔狭窄或内容物增多压迫正中神经即腕管综合征：桡侧三个半手指麻木、鱼际肌萎缩，Tinel 征和 Phalen 试验阳性。", Vc, np.array(Fc))
        # tarsal tunnel behind the medial malleolus along the posterior tibial artery
        pt = centerline(f"b_posterior_tibial_artery_{s}", 70)
        mm = mesh(f"b_medial_malleolus_{s}")[0] if f"b_medial_malleolus_{s}" in MAN else mesh(f"b_tibia_{s}")[0]
        my = float(mm[:, 1].min())
        seg = [p for p in pt if my - 22 <= p[1] <= my + 35]
        seg = sorted(seg, key=lambda p: -p[1])
        if f"b_medial_plantar_artery_{s}" in MAN:
            mp = centerline(f"b_medial_plantar_artery_{s}", 8)
            mp = mp[np.argsort(np.linalg.norm(mp - seg[-1], axis=1))] if len(seg) else mp
            seg += [q for q in mp[:3]]
        if len(seg) >= 3:
            Vc, Fc = tube(seg, 8.0)
            add(f"x_tarsal_tunnel_{s}", "space", "踝管（跗管）" + sz, "Tarsal tunnel" + se,
                "内踝后下方由屈肌支持带与跟骨内侧面围成的骨纤维管，内容物由前向后依次为胫骨后肌腱、趾长屈肌腱、胫后动静脉和胫神经、拇长屈肌腱（“Tom, Dick and very nervous Harry”）。胫神经在此受压即踝管综合征，表现为足底麻木疼痛。", Vc, Fc)
        # axilla as a four-sided pyramid
        hu = mesh(f"b_humerus_{s}")[0]
        se_ = mesh(f"serra_{s}")[0]
        pm = np.concatenate([mesh(k)[0] for k in (f"pmajs_{s}", f"pmaja_{s}")])
        ss = mesh(f"subsc_{s}")[0]
        cl = mesh(f"clav_{s}")[0]
        yb = float(np.quantile(pm[:, 1], 0.12))
        hb = hu[np.abs(hu[:, 1] - yb) < 6]; hm = hb[np.argmin(hb @ lat(s))]
        sb = se_[np.abs(se_[:, 1] - yb) < 8]; sl = sb[np.argmax(sb @ lat(s))]
        zf = float(np.quantile(pm[np.abs(pm[:, 1] - yb) < 30][:, 2], 0.2)) - 3
        zb = float(np.quantile(ss[:, 2], 0.85)) + 3
        clm = cl[np.argsort(np.abs((cl - cl.mean(0)) @ lat(s)))[:30]].mean(0)
        apex = clm + np.array([0, -10, -4]) + lat(s) * 4
        x_m, x_l = sl[0], hm[0]
        base = [np.array([x_m, yb, zf]), np.array([x_l, yb, zf]), np.array([x_l, yb, zb]), np.array([x_m, yb, zb])]
        Va = np.array(base + [apex]); Fa = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 2, 1), (0, 3, 2)])
        # subdivide so the viewer can light it smoothly
        add(f"x_axilla_{s}", "space", "腋窝" + sz, "Axilla" + se,
            "臂上部与胸外侧壁之间的锥形腔隙。顶（颈腋管）由锁骨中 1/3、第 1 肋外缘和肩胛骨上缘围成，与颈根部相通；底为腋筋膜和皮肤。前壁为胸大肌、胸小肌和锁胸筋膜，后壁为肩胛下肌、大圆肌和背阔肌，内侧壁为前锯肌和上部胸壁，外侧壁为肱骨结节间沟和肱二头肌短头、喙肱肌。"
            "内有腋动脉及其分支、腋静脉、臂丛的锁骨下部、腋淋巴结和脂肪。这里画成四面锥体，只表示大致范围。", Va, Fa)
        # carotid triangle
        scm, om, dg = mesh(f"scm_{s}")[0], mesh(f"omohy_{s}")[0], mesh(f"b_posterior_belly_of_digastric_muscle_{s}")[0]
        tS = cKDTree(scm)
        oa = om[np.abs(om[:, 0] - MID) < 50]
        A = oa[np.argmin(tS.query(oa)[0])]
        B = dg[np.argmin(tS.query(dg)[0])]
        C = dg[np.argmin(cKDTree(oa).query(dg)[0])]
        C = (C + oa[np.argmin(cKDTree(dg).query(oa)[0])]) / 2
        n_ = unit(np.cross(B - A, C - A))
        if n_[2] < 0: n_ = -n_
        tri = [A, B, C]
        Vt = np.array([p + n_ * 3 for p in tri] + [p - n_ * 6 for p in tri])
        Ft = np.array([(0, 1, 2), (3, 5, 4), (0, 3, 4), (0, 4, 1), (1, 4, 5), (1, 5, 2), (2, 5, 3), (2, 3, 0)])
        add(f"x_carotid_triangle_{s}", "space", "颈动脉三角" + sz, "Carotid triangle" + se,
            "由胸锁乳突肌前缘、二腹肌后腹和肩胛舌骨肌上腹围成。三角内有颈总动脉分叉为颈内、颈外动脉（约平甲状软骨上缘），颈内静脉、迷走神经、舌下神经和颈袢上根，以及颈外动脉的甲状腺上动脉、舌动脉、面动脉等分支。颈动脉窦和颈动脉小球在分叉处，压迫颈动脉窦可引起心率减慢、血压下降。这里画成三角形薄片。", Vt, Ft)


# ================================================================ 7. kidney interior
def cone(apex, base, rb, n=14):
    ax = unit(base - apex); u1 = unit(np.cross(ax, [0.3, 1, 0.2])); u2 = np.cross(ax, u1)
    ring = [base + rb * (math.cos(t) * u1 + math.sin(t) * u2) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    V = np.array([apex] + ring + [base]); F = []
    for i in range(n):
        F += [(0, 1 + (i + 1) % n, 1 + i), (n + 1, 1 + i, 1 + (i + 1) % n)]
    return V, np.array(F)


def cup(center, axis, r, depth, n=12, m=4):
    ax = unit(axis); u1 = unit(np.cross(ax, [0.3, 1, 0.2])); u2 = np.cross(ax, u1)
    rows = []
    for k in range(m + 1):
        a = (k / m) * (math.pi / 2)
        rr = r * math.sin(a) + 0.4; dz = depth * (1 - math.cos(a))
        rows.append([center - ax * dz + rr * (math.cos(t) * u1 + math.sin(t) * u2) for t in np.linspace(0, 2 * math.pi, n + 1)])
    V, F = sheet(np.array(rows)); return slab(V, F, 0.8)


def kidney():
    for s in SIDES:
        sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
        K = mesh(f"b_kidney_{s}")[0]; Pv = mesh(f"b_renal_pelvis_{s}")[0]
        c = K.mean(0); u, sv, vt = np.linalg.svd(K - c, full_matrices=False)
        ax_long = vt[0] if vt[0][1] > 0 else -vt[0]
        pc = Pv.mean(0)
        w = unit((c - pc) - ax_long * ((c - pc) @ ax_long))          # from the hilum towards the lateral border
        n_ = unit(np.cross(ax_long, w))                               # front-back direction of the kidney
        sinus = pc + w * 12
        tk = cKDTree(K)
        def radius(d):
            best = 0
            for t in np.arange(5, 90, 1.0):
                q = sinus + d * t
                if tk.query(q)[0] < 3.0: best = t
            return best
        pyr_V, pyr_F, pap_V, pap_F, cal_V, cal_F, col_V, col_F = [], [], [], [], [], [], [], []
        def push(LV, LF, V, F):
            LF.append(F + sum(len(x) for x in LV)); LV.append(V)
        angs = np.radians(np.linspace(-105, 105, 7))
        apices = []
        for layer in (-0.42, 0.42):
            for a in angs:
                d = unit(w * math.cos(a) + ax_long * math.sin(a) + n_ * layer)
                R = radius(d)
                if R < 15: continue
                base = sinus + d * (R - 7.5); apex = sinus + d * max(7.0, R * 0.38)
                Vc, Fc = cone(apex, base, max(4.0, min(9.0, (R - 7.5) * 0.36)))
                push(pyr_V, pyr_F, Vc, Fc)
                Vb, Fb = blob(apex + d * 1.0, (2.2, 2.2, 2.2)); push(pap_V, pap_F, Vb, Fb)
                Vk, Fk = cup(apex - d * 0.4, -d, 4.2, 3.2); push(cal_V, cal_F, Vk, Fk)
                apices.append((a, apex, d))
        # minor calyces drain into 2-3 major calyces and the renal pelvis
        majors = []
        for lo, hi, nm in ((0.35, 2, "upper"), (-0.35, 0.35, "mid"), (-2, -0.35, "lower")):
            grp = [x for x in apices if lo <= x[0] < hi]
            if not grp: continue
            mj = sinus + unit(sum(x[2] for x in grp)) * 6
            majors.append(mj)
            for a, apex, d in grp:
                Vt, Ft = tube([apex - d * 3.5, (apex + mj) / 2, mj], 2.2, 3.0); push(cal_V, cal_F, Vt, Ft)
            Vt, Ft = tube([mj, (mj + pc) / 2, pc], 3.6, 4.5); push(cal_V, cal_F, Vt, Ft)
        # renal columns: radial slabs of cortex between neighbouring pyramids
        for layer in (-0.42, 0.42):
            for a0, a1 in zip(angs[:-1], angs[1:]):
                a = (a0 + a1) / 2
                d = unit(w * math.cos(a) + ax_long * math.sin(a) + n_ * layer)
                R = radius(d)
                if R < 15: continue
                p0, p1 = sinus + d * max(8, R * 0.4), sinus + d * (R - 5)
                side = unit(np.cross(d, n_))
                rows = [[p0 + side * t + n_ * h for t in (-2.0, 2.0)] for h in np.linspace(-7, 7, 5)]
                rows2 = [[p1 + side * t + n_ * h for t in (-2.6, 2.6)] for h in np.linspace(-9, 9, 5)]
                Vq = np.array([np.array(r) for r in rows] + [np.array(r) for r in rows2]).reshape(-1, 3)
                # two quads strips: inner edge to outer edge, as a closed box
                c0, c1 = p0, p1
                Vb_, Fb_ = path_tube([c0, c1], 2.4, 3.2)
                push(col_V, col_F, Vb_, Fb_)
        for pid, zh, en, LV, LF, col, d_ in (
            ("x_renal_pyramids", "肾锥体", "Renal pyramids", pyr_V, pyr_F, 0x8c3b34,
             "肾髓质由 15–20 个肾锥体组成，锥体底朝向皮质，尖端（肾乳头）朝向肾窦。锥体内主要是集合管和髓袢，切面上呈放射状条纹，颜色比皮质深。这里只画了一个冠状切面附近的两排锥体。"),
            ("x_renal_papillae", "肾乳头", "Renal papillae", pap_V, pap_F, 0x6e2a26,
             "肾锥体的尖端，2–3 个锥体常合成一个肾乳头，乳头上有 10–30 个乳头孔，尿液经此流入肾小盏。"),
            ("x_renal_calyces", "肾小盏和肾大盏", "Minor and major renal calyces", cal_V, cal_F, 0xe2cdb6,
             "肾小盏呈漏斗形，包绕肾乳头，承接尿液；2–3 个肾小盏合成一个肾大盏，2–3 个肾大盏汇合成肾盂。肾盂出肾门后逐渐变细，移行为输尿管。肾结石常停留在肾盏或肾盂。"),
            ("x_renal_columns", "肾柱", "Renal columns", col_V, col_F, 0xb8645a,
             "肾皮质伸入相邻肾锥体之间的部分，内有叶间动静脉通过。")):
            if not LV: continue
            add(f"{pid}_{s}", "visc_abd", zh + sz, en + se, d_, np.concatenate(LV), np.concatenate(LF),
                tail="原始数据只有肾的外形和肾盂，这里按肾门、肾盂和肾的外形推算出示意的内部结构。")
            META[f"{pid}_{s}"]["col"] = col


# ================================================================ run
if __name__ == "__main__":
    which = sys.argv[2:] or ["brain", "perit", "folds", "nerves", "small", "spaces", "kidney"]
    if "brain" in which: brain()
    if "perit" in which or "folds" in which:
        Gp, Pm, Wp = peritoneum()
        if "folds" in which: folds(Gp, Pm)
    if "nerves" in which: nerves()
    if "small" in which: small()
    if "spaces" in which: spaces()
    if "kidney" in which: kidney()
    for p in PARTS: print(" ", p["id"], len(p["V"]), len(p["F"]))
    if "nowrite" not in which:
        finalize(PARTS, D, "b_ext")
        json.dump(META, open(D + "b_ext.meta.json", "w"), ensure_ascii=False)
