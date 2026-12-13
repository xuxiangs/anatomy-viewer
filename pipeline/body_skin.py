# Dermatomes and cutaneous nerve territories painted onto the body surface.
# The skin is the union of the source's surface-region patches; every point is labelled from landmarks taken
# from the skeleton (Keegan-Garrett dermatome chart, ASIA key sensory points, textbook cutaneous nerve maps),
# triangles across a boundary are subdivided three times so the borders follow the rules smoothly.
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
from scipy.spatial import cKDTree
from common_out import finalize

D = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else os.path.join(_HERE, "..", "data", "meshes")).replace("\\", "/").rstrip("/") + "/"
KEYS = ["b0", "z", "zx", "b_head", "b_cns", "b_abd", "b_pel", "b_back", "b_ul", "b_ll", "b_sch"]
H = open(os.path.join(_HERE, "..", "dist", "web", "index.html"), encoding="utf-8").read()
_i = H.index("var META = ") + len("var META = ")
ZH = {k: v["zh"] for k, v in json.JSONDecoder().raw_decode(H[_i:])[0].items()}
MAN, BUF = {}, {}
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


def V_(pid): return mesh(pid)[0]


MID = (float(np.median(V_("b_hip_bone_r")[:, 0])) + float(np.median(V_("b_hip_bone_l")[:, 0]))) / 2
SIDES = ("r", "l")
def lat_of(s): return np.array([-1.0, 0, 0]) if s == "r" else np.array([1.0, 0, 0])


# ---------------------------------------------------------------- skin
def skin_parts():
    out = []
    for pid, (p, m, b) in MAN.items():
        g = p["group"]
        if (g.startswith("surf_") and g != "surf_hair") or (g == "surface" and pid.startswith("reg_")):
            out.append(pid)
    return sorted(out)


NECK = ("lateral_region_of_neck", "posterior_region_of_neck", "muscular_triangle", "submandibular_triangle", "submental_triangle", "reg_scm", "reg_gsf")
AURICLE = ("antihelix", "auricle", "helix", "concha", "conchae", "tragus", "intertragic", "scapha", "triangular_fossa", "fossa_antihelica", "eminentia", "lobule", "crura_of_antihelix")


def cls_of(pid):
    g = MAN[pid][0]["group"]
    if any(n in pid for n in NECK): return "neck"
    if g == "surf_head": return "ear" if any(n in pid for n in AURICLE) else "head"
    if "hip_region" in pid: return "ll"
    if g == "surf_ul": return "ul"
    if "gluteal" in pid: return "glut"
    if "sacral_region" in pid: return "sacral"
    if "urogenital" in pid: return "perineum"
    if g == "surf_ll": return "ll"
    return "trunk"


def build_skin():
    Vs, Fs, C, P = [], [], [], []
    n = 0
    names = skin_parts()
    for pid in names:
        V, F = mesh(pid)
        Vs.append(V); Fs.append(F + n); n += len(V)
        C += [cls_of(pid)] * len(V); P += [pid] * len(V)
    V = np.concatenate(Vs); F = np.concatenate(Fs); C = np.array(C); P = np.array(P)
    # weld coincident vertices of neighbouring patches
    key = np.round(V / 0.05).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    V = V[first]; C = C[first]; P = P[first]; F = inv[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    srt = np.sort(F, 1)
    _, u = np.unique(srt, axis=0, return_index=True)
    F = F[np.sort(u)]
    return V, F, C, P, names


def vnormals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for j in range(3): np.add.at(N, F[:, j], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)


# ---------------------------------------------------------------- landmarks
def spine_tip(pid):
    V = V_(pid); c = V[np.abs(V[:, 0] - MID) < 10]
    if not len(c): c = V
    return c[np.argmin(c[:, 2])]


VERT = {"C2": "b_axis_c2", "C3": "b_vertebra_c3", "C4": "b_vertebra_c4", "C5": "b_vertebra_c5", "C6": "c6", "C7": "c7",
        **{f"T{i}": f"t{i}" for i in range(1, 13)}, "L1": "l1", **{f"L{i}": f"b_vertebra_l{i}" for i in range(2, 6)}}
SP = {k: spine_tip(v) for k, v in VERT.items()}
sac = V_("b_sacrum")
SAC_TOP, SAC_BOT = float(sac[:, 1].max()), float(sac[:, 1].min())

mam = np.concatenate([V_("reg_mam_r"), V_("reg_mam_l")])
NIPPLE_Y = float(mam[np.argsort(-mam[:, 2])[:40], 1].mean())
STERNAL_ANGLE_Y = float(V_("manub")[:, 1].min())
XIPH_Y = float(V_("xiph")[:, 1].mean())
umb = np.concatenate([V_("b_umbilical_region_r"), V_("b_umbilical_region_l")])
UMB_Y = float(umb[:, 1].mean())
ing = np.concatenate([V_("b_inguinal_ligament_r"), V_("b_inguinal_ligament_l")])
ING_Y = float(ing[:, 1].mean())
CLAV_Y = float(np.concatenate([V_("clav_r"), V_("clav_l")])[:, 1].mean())
THY_Y = float(V_("thycart")[:, 1].mean())
anal = V_("b_anal_canal"); ANUS = anal[np.argmin(anal[:, 1])]
glut = {s: V_("b_gluteal_region_" + s) for s in SIDES}
CREST_Y = float(np.concatenate([V_("b_hip_bone_r"), V_("b_hip_bone_l")])[:, 1].max())
_cx = [k for k in MAN if "coccyx" in k and MAN[k][0]["group"].startswith("bone")]
COCCYX = (np.concatenate([V_(k) for k in _cx]) if _cx else sac)
COCCYX = COCCYX[np.argmin(COCCYX[:, 1])]
FOLD_Y = {s: float(glut[s][:, 1].min()) for s in SIDES}

# anterior band centres (midclavicular line, ASIA key points) and posterior centres (spinous processes)
ANT = {"C4": CLAV_Y + 12, "T2": STERNAL_ANGLE_Y, "T4": NIPPLE_Y, "T6": XIPH_Y, "T10": UMB_Y, "T12": ING_Y + 18, "L1": ING_Y - 22}
ANT["T3"] = (ANT["T2"] + ANT["T4"]) / 2; ANT["T5"] = (ANT["T4"] + ANT["T6"]) / 2
for i, f in ((7, .25), (8, .5), (9, .75)): ANT[f"T{i}"] = ANT["T6"] + (ANT["T10"] - ANT["T6"]) * f
ANT["T11"] = (ANT["T10"] + ANT["T12"]) / 2
for i in range(2, 6): ANT[f"L{i}"] = ANT["L1"] - 60 * (i - 1)
POST = {"C4": float(SP["C6"][1]), "T2": float(SP["T2"][1])}
for i in range(3, 13): POST[f"T{i}"] = float(SP[f"T{i}"][1])
for i in range(1, 6): POST[f"L{i}"] = float(SP[f"L{i}"][1])
TRUNK_SEGS = ["C4", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]

# trunk centre line (front and back skin along the midline) for the angular coordinate
def build_mid(V):
    mid = V[np.abs(V[:, 0] - MID) < 12]
    ys = np.arange(-600, 400, 10.0)
    zf, zb = [], []
    for y in ys:
        c = mid[np.abs(mid[:, 1] - y) < 8]
        zf.append(c[:, 2].max() if len(c) else np.nan); zb.append(c[:, 2].min() if len(c) else np.nan)
    zf = np.array(zf); zb = np.array(zb)
    ok = ~np.isnan(zf)
    zc = np.interp(ys, ys[ok], ((zf + zb) / 2)[ok])
    return ys, zc


# limbs
def top_mean(V, frac=0.06):
    return V[V[:, 1] >= np.quantile(V[:, 1], 1 - frac)].mean(0)
def bottom_mean(V, frac=0.06):
    return V[V[:, 1] <= np.quantile(V[:, 1], frac)].mean(0)

UL, LL = {}, {}
for s in SIDES:
    hu = V_("b_humerus_" + s); ra = V_("b_radius_" + s); ul = V_("b_ulna_" + s)
    S = top_mean(hu, 0.05)
    E = bottom_mean(hu, 0.06)
    W = (bottom_mean(ra, 0.03) + bottom_mean(ul, 0.03)) / 2
    tip = V_("b_distal_phalanx_of_third_finger_of_hand_" + s); T = tip[np.argmin(tip[:, 1])]
    rays = []
    for i, w in enumerate(("first", "second", "third", "fourth", "fifth"), 1):
        ids = [f"b_{w}_metacarpal_bone_{s}", f"b_proximal_phalanx_of_{w}_finger_of_hand_{s}", f"b_middle_phalanx_of_{w}_finger_of_hand_{s}", f"b_distal_phalanx_of_{w}_finger_of_hand_{s}"]
        for lev, pid in enumerate(ids):
            if pid in MAN:
                v = V_(pid); v = v[::max(1, len(v) // 300)]
                rays.append((i, lev, v))
    UL[s] = dict(S=S, E=E, W=W, T=T, rays=rays)
    fe = V_("b_femur_" + s); ti = V_("b_tibia_" + s); fi = V_("b_fibula_" + s); ca = V_("b_calcaneus_" + s)
    Hh = top_mean(fe, 0.04)
    K = bottom_mean(fe, 0.05)
    A = (bottom_mean(ti, 0.02) + bottom_mean(fi, 0.02)) / 2
    rays = []
    for i, w in enumerate(("first", "second", "third", "fourth", "fifth"), 1):
        ids = [f"b_{w}_metatarsal_bone_{s}", f"b_proximal_phalanx_of_{w}_finger_of_foot_{s}", f"b_middle_phalanx_of_{w}_finger_of_foot_{s}", f"b_distal_phalanx_of_{w}_finger_of_foot_{s}"]
        for lev, pid in enumerate(ids):
            if pid in MAN:
                v = V_(pid); v = v[::max(1, len(v) // 300)]
                rays.append((i, lev, v))
    for pid, i in ((f"b_medial_cuneiform_bone_{s}", 1), (f"b_navicular_bone_{s}", 1.5), (f"b_intermediate_cuneiform_bone_{s}", 2),
                   (f"b_lateral_cuneiform_bone_{s}", 3), (f"b_cuboid_bone_{s}", 4.5)):
        v = V_(pid); rays.append((i, -1, v[::max(1, len(v) // 300)]))
    LL[s] = dict(H=Hh, K=K, A=A, heel_z=float(ca[:, 2].min()), calc_mid_z=float(ca[:, 2].mean()), rays=rays,
                 mt1_z=float(V_(f"b_first_metatarsal_bone_{s}")[:, 2].mean()), x4=float(V_(f"b_fourth_metatarsal_bone_{s}")[:, 0].mean()))


def ray_tree(rays):
    pts = np.concatenate([r[2] for r in rays]); ray = np.concatenate([[r[0]] * len(r[2]) for r in rays]); lev = np.concatenate([[r[1]] * len(r[2]) for r in rays])
    return cKDTree(pts), ray.astype(float), lev


for s in SIDES:
    UL[s]["kd"] = ray_tree(UL[s]["rays"]); LL[s]["kd"] = ray_tree(LL[s]["rays"])


def ray_coord(kd, p):
    tree, ray, lev = kd
    d, j = tree.query(p, k=12)
    w = 1 / (d + 2) ** 4
    return float((ray[j] * w).sum() / w.sum()), int(lev[j[0]]), float(d[0])


# head
eye = np.concatenate([V_("b_anterior_segment_of_eyeball_r"), V_("b_anterior_segment_of_eyeball_l")])
EYE_Y = float(eye[:, 1].mean())
MOUTH_Y = (float(np.concatenate([V_("b_upper_medial_incisor_r"), V_("b_upper_medial_incisor_l")])[:, 1].min()) +
           float(np.concatenate([V_("b_lower_medial_incisor_r"), V_("b_lower_medial_incisor_l")])[:, 1].max())) / 2
TRAG = {s: V_("b_tragus_" + s).mean(0) for s in SIDES}
mand = V_("b_mandible")
GON = {}
for s in SIDES:
    side = mand[(mand[:, 0] - MID) * (-1 if s == "r" else 1) > 30]
    GON[s] = side[np.argmin(side[:, 1] + side[:, 2])]
nose = np.concatenate([V_("b_nasal_region_r"), V_("b_nasal_region_l")])
NOSE_TIP = nose[np.argmax(nose[:, 2])]
SP_C4_Y = float(SP["C4"][1])
PUB_Z = float(V_("b_pubic_symphysis")[:, 2].max())
PENIS = cKDTree(np.concatenate([V_(k) for k in ("b_corpus_cavernosum_of_penis", "b_corpus_spongiosum_of_penis", "b_glans_penis")]))
TESTIS = {s: V_("b_testis_" + s).mean(0) for s in SIDES}
TEST_Z = float(np.mean([TESTIS[s][2] for s in SIDES]))


# ---------------------------------------------------------------- labelling
def limb_t(p, pts):
    """piecewise position along a hanging limb from the y coordinate: joints listed proximal -> distal"""
    y = p[1]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if y >= b[1] or i == len(pts) - 2:
            f = (a[1] - y) / max(1e-6, a[1] - b[1])
            if i == 0: f = max(f, 0.0)
            return i + f, a + (b - a) * min(max(f, 0), 1)
    return 0.0, pts[0]


def phi(p, axisp, s):
    v = p - axisp
    return math.degrees(math.atan2(float(np.dot(v, lat_of(s))), float(v[2])))


def side_of(p): return "r" if p[0] < MID else "l"


def label(p, n, c, pid, ys, zc):
    """returns (dermatome, cutaneous nerve)"""
    s = side_of(p)
    x, y, z = p
    if c == "ul":
        L = UL[s]
        t, ap = limb_t(p, [L["S"], L["E"], L["W"], L["T"]])
        f = phi(p, ap, s)
        if "deltoid" in pid or t < 0.12:
            d = "C5"; cn = "axil" if t > 0.02 or y < L["S"][1] - 15 else "supcl"
            if f < -40: d = "T2"; cn = "icb"
            return d, cn
        if t < 1:
            if -165 < f <= -15: d = "T2" if t < 0.45 else "T1"
            else: d = "C5"
            if -150 < f <= -15: cn = "icb" if t < 0.3 else "mbc"
            elif abs(f) > 150: cn = "pbc"
            else: cn = "axil" if t < 0.5 else "lbc_low"
            return d, cn
        if t < 2:
            if f > 0 and not (abs(f) > 150 and t > 1.3): d = "C6"
            elif abs(f) > 150 and t > 1.3: d = "C7"
            else: d = "T1" if t < 1.45 else "C8"
            if abs(f) >= 140: cn = "pfc"
            elif f > 0: cn = "lfc"
            else: cn = "mfc"
            return d, cn
        rc, lev, _ = ray_coord(L["kd"], p)
        d = "C6" if rc < 2.5 else "C7" if rc < 3.5 else "C8"
        palmar = n[2] > 0.15
        if palmar: cn = "median" if rc < 4.0 else "ulnar"
        else:
            if rc > 4.0: cn = "ulnar"
            elif rc > 1.6 and lev >= 2: cn = "median"
            else: cn = "sradial"
        return d, cn
    if c in ("ll",):
        L = LL[s]
        foot = ("foot" in pid or "sole" in pid or "digits_of_foot" in pid or "heel" in pid or "metatarsal_region" in pid
                or "hallucial" in pid or "longitudinal_arch" in pid or "nail_plate_foot" in pid or "perionyx_foot" in pid)
        if not foot:
            t, ap = limb_t(p, [L["H"], L["K"], L["A"]])
            f = phi(p, ap, s)
            if "hip_region" in pid:
                return ("L1" if y > L["H"][1] + 20 else "L2"), "lfcn" if f > 30 else "ilhy_lat"
            if t < 1.08:
                if abs(f) < 125:
                    tt = t + 0.22 * math.sin(math.radians(f))
                    d = "L1" if tt < 0.2 else "L2" if tt < 0.62 else "L3"
                else:
                    d = "S2" if abs(f) >= 140 else ("L3" if f > 0 else ("S3" if t < 0.35 else "S2"))
                if t < 0.12 and -30 < f < 45: cn = "gfem"
                elif t < 0.18 and f <= -30 and f > -120: cn = "ilin"
                elif 50 < f < 135 and t < 0.9: cn = "lfcn"
                elif -130 < f <= -45 and t < 0.9: cn = "obt"
                elif abs(f) >= 130 or (f >= 135): cn = "pfcn"
                elif t >= 0.85: cn = "saph_ip" if f < 0 else "femac"
                else: cn = "femac"
                return d, cn
            # leg
            if abs(f) >= 160: d = "S2" if t < 1.55 else "S1"
            elif f >= 125 or (t > 1.8 and f > 70): d = "S1"
            elif f >= 0: d = "L5"
            else: d = "L4"
            if -160 < f < -20: cn = "saph"
            elif (abs(f) >= 160 or f >= 120) and t < 1.3: cn = "pfcn"
            elif (abs(f) >= 150 or f >= 115) and t >= 1.3: cn = "sural"
            elif t < 1.5 and f > 20: cn = "lscn"
            else: cn = "sfib"
            return d, cn
        rc, lev, dist = ray_coord(L["kd"], p)
        plantar = n[1] < -0.45
        heel = z < L["calc_mid_z"] + 5
        if plantar:
            d = "S1" if (heel or rc >= 2.6) else ("L4" if rc < 1.15 and "medial" in pid else "L5")
            if heel: cn = "calc"
            elif lev >= 1: cn = "mplant" if rc < 4.0 else "lplant"
            else: cn = "mplant" if (x - L["x4"]) * lat_of(s)[0] < 0 else "lplant"
            return d, cn
        if heel: return "S1", ("sural" if f_lat(p, s, L) > 0 else "calc")
        if "lateral" in pid or rc >= 4.55: d = "S1"
        elif rc < 1.3 and ("medial" in pid or lev <= 0 or n_med(n, s) > 0.4): d = "L4"
        else: d = "L5"
        if rc >= 4.5 or "lateral_border" in pid or "lateral_part" in pid: cn = "sural"
        elif 1.15 < rc < 1.9 and dist < 22 and (lev == 1 or (lev == 0 and z > L["mt1_z"])): cn = "dfib"
        elif "medial_border" in pid or (rc < 1.2 and lev < 0): cn = "saph"
        else: cn = "sfib"
        return d, cn
    if c == "glut":
        r = abs(x - MID) / 160.0
        h = (y - FOLD_Y[s]) / max(1.0, CREST_Y - FOLD_Y[s])
        da = float(np.linalg.norm(p - ANUS))
        if da < 30: return "S45", "anal"
        if da < 42: return "S3", "anal"
        dx = abs(x - MID)
        e = math.hypot(dx, (y - COCCYX[1]) / 1.25)
        yy = y + 0.45 * dx                       # the lumbar bands run down and outwards over the buttock
        if e < 62 and y < COCCYX[1] + 45: d = "S3"
        elif yy > CREST_Y + 15: d = "L1"
        elif yy > CREST_Y - 35: d = "L2"
        elif yy > CREST_Y - 85 or dx > 120: d = "L3"
        else: d = "S2"
        if h > 0.55: cn = "ilhy_lat" if r > 0.8 else "sclun"
        elif r < 0.4 and h > 0.22: cn = "mclun"
        else: cn = "iclun"
        return d, cn
    if c == "sacral":
        f = (y - SAC_BOT) / max(1, SAC_TOP - SAC_BOT)
        return ("S1" if f > 0.66 else "S2" if f > 0.33 else "S3"), "mclun"
    if c == "perineum":
        da = float(np.linalg.norm(p - ANUS))
        if da < 42: return ("S45" if da < 30 else "S3"), "anal"
        dpen, _ = PENIS.query(p)
        if dpen < 11 and p[2] > PUB_Z - 10: return "S2", "dpen"
        dt = min(float(np.linalg.norm(p - TESTIS[s2])) for s2 in SIDES)
        if p[2] > TEST_Z: return "L1", "ilin"         # front of the scrotum and the root of the penis
        return "S3", "perin"
    if c in ("head", "ear", "neck"):
        return head_label(p, n, c, pid, s)
    # trunk
    i = np.searchsorted(ys, y); i = min(max(i, 0), len(ys) - 1)
    zc_ = zc[i]
    th = math.atan2(abs(x - MID), z - zc_)
    a = th / math.pi                     # 0 front .. 1 back
    a_front = 1 - a                      # 1 front .. 0 back
    w = a_front * a_front * (3 - 2 * a_front)       # bands level off at the front and back midlines, slope on the flanks
    cen = [(sg, POST[sg] + (ANT[sg] - POST[sg]) * w) for sg in TRUNK_SEGS]
    best = min(cen, key=lambda q: abs(q[1] - y))[0]
    if y > cen[0][1]: best = "C4"
    if best == "C4" or "reg_gsf" in pid:
        return "C4", "supcl"
    if best.startswith("L"):
        if a_front > 0.6: return "L1", ("ilhy" if y < ING_Y + 30 else "ic_ant")
        return best, ("lumb_post" if a_front < 0.35 else "ilhy_lat")
    if a_front < 0.3: cn = "thor_post"
    elif a_front < 0.72: cn = "ic_lat"
    else: cn = "ic_ant"
    if best == "T12" and a_front > 0.72 and y < ING_Y + 30: cn = "ilhy"
    return best, cn


def f_lat(p, s, L):
    return float(np.dot(p - L["A"], lat_of(s)))


def n_med(n, s):
    return float(np.dot(n, -lat_of(s)))


def head_label(p, n, c, pid, s):
    x, y, z = p
    T = TRAG[s]
    if c == "ear":
        if y > T[1] - 2 and z > T[2] - 14: return "V3", "atemp"
        return "C2", "gaur"
    if c == "neck":
        if "posterior_region_of_neck" in pid:
            return ("C3" if y > SP_C4_Y else "C4"), "cdors"
        if "reg_gsf" in pid: return "C4", "supcl"
        if "lateral_region_of_neck" in pid:
            return ("C3" if y > THY_Y else "C4"), ("tcerv" if y > THY_Y + 10 else "supcl")
        return ("C3" if y > THY_Y - 5 else "C4"), ("tcerv" if y > CLAV_Y + 25 else "supcl")
    # face and scalp
    dx = abs(x - MID)
    behind = z < T[2] + (y - T[1]) * 0.05 - 4
    if ("occipital" in pid or "mastoid" in pid or "posterior_auricular" in pid or (("parietal" in pid or "temporal" in pid) and behind)):
        return "C2", ("gocc" if dx < 42 else "locc")
    if "parotideomasseteric" in pid or "buccal" in pid:
        g = GON[s]
        if math.dist(p, g) < 28 or (z < g[2] + 12 and y < MOUTH_Y - 5): return "C2", "gaur"
        if y > MOUTH_Y + 8 and z > T[2] + 30: return "V2", "max"
        return "V3", ("buc" if z > T[2] + 22 else "atemp")
    if "temporal" in pid:
        if z < T[2] + 22: return "V3", "atemp"
        if y > EYE_Y + 38: return "V1", "oph"
        return "V2", "max"
    if "nasal" in pid:
        if y > EYE_Y - 12 or dx < 8: return "V1", "oph"
        return "V2", "max"
    if "orbital_region" in pid and "infra" not in pid:
        return ("V1", "oph") if y > EYE_Y else ("V2", "max")
    if "frontal" in pid or "parietal" in pid: return "V1", "oph"
    if "zygomatic" in pid or "infra_orbital" in pid: return "V2", "max"
    if "oral" in pid or "labial_commissure" in pid:
        return ("V2", "max") if y > MOUTH_Y else ("V3", "ment")
    if "mental" in pid: return "V3", "ment"
    if "auricular_region" in pid:
        if y > T[1] - 2 and z > T[2] - 14: return "V3", "atemp"
        return "C2", "gaur"
    return ("V2", "max") if y > MOUTH_Y else ("V3", "ment")


# ---------------------------------------------------------------- subdivision along borders
def refine(V, F, N, C, P, which, levels=3):
    ys, zc = build_mid(V)
    lab = [label(V[i], N[i], C[i], P[i], ys, zc)[which] for i in range(len(V))]
    V = list(map(np.array, V)); N = list(map(np.array, N)); C = list(C); P = list(P)
    F = [tuple(f) for f in F]
    for lv in range(levels):
        mids = {}
        def mid(a, b):
            k = (a, b) if a < b else (b, a)
            if k in mids: return mids[k]
            pnt = (V[a] + V[b]) / 2; nn = N[a] + N[b]; nn = nn / (np.linalg.norm(nn) + 1e-9)
            V.append(pnt); N.append(nn); C.append(C[a]); P.append(P[a])
            lab.append(label(pnt, nn, C[a], P[a], ys, zc)[which])
            mids[k] = len(V) - 1
            return mids[k]
        NF = []
        for (a, b, c) in F:
            if lab[a] == lab[b] == lab[c]:
                NF.append((a, b, c)); continue
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NF += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        F = NF
    V = np.array(V); N = np.array(N); F = np.array(F)
    # each triangle takes the label at its centroid (ties broken by the vertices)
    out = []
    for (a, b, c) in F:
        la, lb, lc = lab[a], lab[b], lab[c]
        if la == lb or la == lc: out.append(la)
        elif lb == lc: out.append(lb)
        else:
            cen = (V[a] + V[b] + V[c]) / 3; nn = N[a] + N[b] + N[c]
            out.append(label(cen, nn / np.linalg.norm(nn), C[a], P[a], ys, zc)[which])
    return V, N, F, np.array(out), np.array(lab)


def split(V, N, F, L, prefix, offset):
    parts = []
    cen = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3
    sd = np.where(cen[:, 0] < MID, "r", "l")
    for code in sorted(set(L)):
        for s in SIDES:
            m = (L == code) & (sd == s)
            if m.sum() < 4: continue
            f = F[m]; u, inv = np.unique(f, return_inverse=True)
            Vp = V[u] + N[u] * offset
            parts.append(dict(id=f"{prefix}_{code.lower()}_{s}", group=prefix, src=["computed"], V=Vp, F=inv.reshape(-1, 3), code=code, side=s))
    return parts


if __name__ == "__main__":
    V, F, C, P, names = build_skin()
    N = vnormals(V, F)
    print("skin", len(V), len(F), "patches", len(names))
    allp = []
    for which, prefix, off in ((0, "derm", 0.35), (1, "cutan", 0.35)):
        Vr, Nr, Fr, Lf, lab = refine(V, F, N, C, P, which)
        parts = split(Vr, Nr, Fr, Lf, prefix, off)
        print(prefix, len(Fr), "tris", len(parts), "parts", sorted(set(Lf)))
        allp += parts
    import pickle
    pickle.dump([{k: v for k, v in p.items()} for p in allp], open(D + "skin_parts.pkl", "wb"))
    for p in allp: p.pop("code"); p.pop("side")
    finalize(allp, D, "b_skin")
    print("written", D + "b_skin")
