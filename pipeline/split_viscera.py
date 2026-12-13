"""Split the source's intestine meshes by textbook boundaries (run after post_z in BODY mode).

In this model the "Sigmoid colon" mesh runs vertically in front of the sacrum down to the anus (it is the
rectosigmoid end, the rectum and the anal canal), the "Descending colon" mesh carries on into the pelvis
(it includes the sigmoid loop), the "Ascending colon" includes the caecum, and "Jejunum" is the whole
jejuno-ileum. Pieces are cut by planes at the textbook levels:
  descending | sigmoid at the iliac crest; sigmoid | rectum at S3; rectum | anal canal at the levator ani;
  ascending colon | caecum at the ileocaecal level (base of the appendix); jejunum | ileum by position
  (jejunum mainly upper left, ileum lower right).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy  # noqa: F401  (makes mathutils importable)
from common_out import finalize

out = sys.argv[1]
key = "b_abd"
m = json.load(open(f"{out}/{key}.manifest.json"))
buf = open(f"{out}/{key}.bin", "rb").read()
parts = []
for p in m["parts"]:
    q = np.frombuffer(buf, dtype="<u2", count=p["nv"] * 3, offset=p["vo"]).reshape(-1, 3).astype(float)
    V = q / 65535 * m["ext"] + np.array(m["min"])
    F = np.frombuffer(buf, dtype="<u4" if p["big"] else "<u2", count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(np.int64)
    parts.append(dict(id=p["id"], group=p["group"], src=p["src"], V=V, F=F))
P = {p["id"]: p for p in parts}
if "b_rectum" in P:
    print("already split"); sys.exit(0)


def pick(p, mask_f):
    F = p["F"][mask_f]
    used = np.unique(F)
    remap = -np.ones(len(p["V"]), np.int64); remap[used] = np.arange(len(used))
    return p["V"][used], remap[F]


def split(pid, fn, pieces):
    p = P[pid]
    c = p["V"][p["F"]].mean(1)
    lab = fn(c)
    res = []
    for k, (nid, grp) in enumerate(pieces):
        msk = lab == k
        if not msk.any():
            continue
        V, F = pick(p, msk)
        res.append(dict(id=nid, group=grp, src=p["src"] + (["split"] if nid != pid else []), V=V, F=F))
        print(f"  {pid} -> {nid}: {len(F)} tris")
    return res


def merge(a, b, nid):
    return dict(id=nid, group=a["group"], src=sorted(set(a["src"] + b["src"])), V=np.vstack([a["V"], b["V"]]), F=np.vstack([a["F"], b["F"] + len(a["V"])]))


Y_CREST, Y_S3, Y_ANORECT = -290.0, -380.0, -462.0
app = P["b_vermiform_appendix"]["V"]
Y_ICV = float(app[:, 1].max()) - 6.0              # ileocaecal level: just below the base of the appendix
mid = float(np.median(P["b_sigmoid_colon"]["V"][:, 0]))
new = []
d = split("b_descending_colon", lambda c: (c[:, 1] < Y_CREST).astype(int), [("b_descending_colon", "visc_abd"), ("b_sigmoid_colon_a", "visc_abd")])
s = split("b_sigmoid_colon", lambda c: np.where(c[:, 1] > Y_S3, 0, np.where(c[:, 1] > Y_ANORECT, 1, 2)),
          [("b_sigmoid_colon_b", "visc_abd"), ("b_rectum", "visc_pel"), ("b_anal_canal", "visc_pel")])
sig = merge([x for x in d if x["id"] == "b_sigmoid_colon_a"][0], [x for x in s if x["id"] == "b_sigmoid_colon_b"][0], "b_sigmoid_colon")
new += [x for x in d if x["id"] == "b_descending_colon"] + [sig] + [x for x in s if x["id"] in ("b_rectum", "b_anal_canal")]
new += split("b_ascending_colon", lambda c: (c[:, 1] < Y_ICV).astype(int), [("b_ascending_colon", "visc_abd"), ("b_caecum", "visc_abd")])
J = P["b_jejunum"]; jc = J["V"][J["F"]].mean(1)
score = (jc[:, 0] - mid) * 0.8 + (jc[:, 1] - np.median(jc[:, 1])) * 1.0
thr = np.percentile(score, 60)                     # jejunum about 2/5 of the length, ileum 3/5
new += split("b_jejunum", lambda c: ((c[:, 0] - mid) * 0.8 + (c[:, 1] - np.median(jc[:, 1])) < thr).astype(int), [("b_jejunum", "visc_abd"), ("b_ileum", "visc_abd")])
gone = {"b_descending_colon", "b_sigmoid_colon", "b_ascending_colon", "b_jejunum"}
parts = [p for p in parts if p["id"] not in gone] + new
finalize(parts, out, key)
print(f"  levels: iliac crest {Y_CREST}, S3 {Y_S3}, anorectal {Y_ANORECT}, ileocaecal {Y_ICV:.0f}")
