"""High-resolution bundles for specimen 1: the same parts as the low-resolution chunks, finer, for close-up viewing."""
import sys, os, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from common_out import finalize, annotate

out = sys.argv[1]
L = {p["id"]: p for p in pickle.load(open(os.path.join(out, "body_cache.pkl" if os.environ.get("BODY") else "z_cache.pkl"), "rb"))["parts"]}
H = [p for p in pickle.load(open(os.path.join(out, "body_cache_hi.pkl" if os.environ.get("BODY") else "z_cache_hi.pkl"), "rb"))["parts"] if p["id"] in L]
H = [p for p in H if len(p["V"]) >= 1.25 * len(L[p["id"]]["V"]) and len(p["V"]) > 300]
BUNDLES = {"zh_heart": {"wall", "pap"}, "zh_lung": {"lung", "air", "medi", "abd"}, "zh_bone": {"chest", "lig"}, "zh_mus": {"mus_sup", "mus_wall", "mus_back"}}
if os.environ.get("BODY"):
    gs = {p["group"] for p in H}
    pick = lambda *pre: {g for g in gs if g.startswith(pre)}
    BUNDLES.update({"hb_skull": pick("bone_head", "teeth"), "hb_bone": pick("bone_ul", "bone_ll", "bone_abd", "bone_pel", "joint_"),
                    "hb_mus_ul": pick("mus_ul_"), "hb_mus_ll": pick("mus_ll_"), "hb_mus_tr": pick("mus_hd_", "mus_bk_", "mus_ab_", "mus_pl_"),
                    "hb_cns": pick("cns_"), "hb_visc": pick("visc_", "sense_")})
vessels = [L[k] for k in L if L[k]["group"] in ("cor", "cvein")]
for key, groups in BUNDLES.items():
    parts = [p for p in H if p["group"] in groups]
    if not parts:
        continue
    if key == "zh_heart":
        annotate(parts + vessels)        # epicardial fat from the coronary vessels, inner/outer wall surface
    for p in parts:
        p.pop("chunk", None); p.pop("closed", None)
    finalize(parts, out, key)
    print(f"  {key}: {len(parts)} parts, {sum(len(p['V']) for p in parts)} verts")
