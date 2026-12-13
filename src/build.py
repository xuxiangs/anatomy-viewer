import json, base64, os, sys, math
if os.name == "nt" and not sys.flags.utf8_mode:   # Windows: run in UTF-8 mode so every file and the console use UTF-8
    import subprocess; sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))

def _no_cdn_fonts(h):
    # 离线版和服务器版不引用 Google Fonts：在国内常常连不上，而样式表会挡住页面显示；没有它时标题用系统宋体/衬线字体
    import re as _re
    h = _re.sub(r'<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>\n?', '', h)
    h = _re.sub(r'<link href="https://fonts\.googleapis\.com/[^"]*" rel="stylesheet">\n?', '', h)
    assert 'fonts.googleapis' not in h
    return h.replace('<head>', '<head>\n<link rel="icon" href="data:,">', 1)
SERVE_PY = r"""#!/usr/bin/env python3
# 人体逐层解剖：静态文件服务器。只用 Python 标准库。
# 用法：python3 serve.py [端口，默认 8080] [监听地址，默认 0.0.0.0]
import email.utils, gzip, http.server, os, sys
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
host = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ZIP = {}
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{".wasm": "application/octet-stream", ".json": "application/json", ".js": "text/javascript"})
    def do_GET(self):
        p = self.translate_path(self.path)
        if os.path.isdir(p): p = os.path.join(p, "index.html")
        if not (p.endswith((".html", ".json", ".js")) and os.path.isfile(p) and "gzip" in self.headers.get("Accept-Encoding", "")):
            return super().do_GET()
        st = os.stat(p); key = (st.st_mtime_ns, st.st_size)
        try:
            since = email.utils.parsedate_to_datetime(self.headers.get("If-Modified-Since", "")).timestamp()
        except (TypeError, ValueError):
            since = None
        if since is not None and int(st.st_mtime) <= since:
            self.send_response(304); self.end_headers(); return
        z = ZIP.get(p)
        if not z or z[0] != key:
            with open(p, "rb") as f: z = ZIP[p] = (key, gzip.compress(f.read(), 6))
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(p)); self.send_header("Content-Encoding", "gzip"); self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(z[1]))); self.send_header("Last-Modified", email.utils.formatdate(st.st_mtime, usegmt=True))
        self.end_headers(); self.wfile.write(z[1])
    def end_headers(self):
        # 数据文件内容不变，让浏览器缓存一天；页面本身每次都检查更新
        self.send_header("Cache-Control", "public, max-age=86400" if self.path.startswith("/data/") or self.path.startswith("/vendor/") else "no-cache")
        super().end_headers()
    def log_message(self, fmt, *a): pass
print("人体逐层解剖：http://%s:%d/" % ("localhost" if host in ("0.0.0.0", "127.0.0.1") else host, port), flush=True)
http.server.ThreadingHTTPServer((host, port), H).serve_forever()
"""
import numpy as np
# ---- where things are (paths are relative to this file, so the repository can live anywhere)
#   src/build.py          this script
#   src/web/              page code (app/00-core.js, then one module per file in name order; shaders.js follows 00-structures.js), layout and styles (head.html, tail.html), test-page hooks (test-hooks.js), three.js
#   src/content/          Chinese names, descriptions, dissection steps, muscle supply, trace trees, motions
#   data/meshes/          intermediate meshes, one chunk per region (input)
#   dist/offline/         offline copy, opens with a double click          <- written here
#   dist/server/          server copy with serve.py                        <- written here
#   dist/web/             online copy (three.js from a CDN) + test page    <- written here
SRC = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
ROOT = os.path.dirname(SRC.rstrip("/")).replace("\\", "/") + "/"
WEB = SRC + "web/"
CONTENT = SRC + "content/"
D = (os.environ.get("ANATOMY_MESHES") or ROOT + "data/meshes/").replace("\\", "/").rstrip("/") + "/"
PACK_CACHE = ROOT + "data/cache/packed/"
DIST = ROOT + "dist/"
OUT_WEB, OUT_LOCAL, OUT_SERVER = DIST + "web/", DIST + "offline/", DIST + "server/"
THREE, ORBIT = WEB + "vendor/three.min.js", WEB + "vendor/OrbitControls.js"
b = CONTENT    # older code below reads its inputs relative to b
print("meshes:", D, "\noutput:", DIST, flush=True)
c = json.load(open(CONTENT + "thorax.json", encoding="utf-8"))


def js(o): return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")


# ---- whole body: manifests of every chunk, META for the body parts, steps per region
sys.path.insert(0, CONTENT)
import body_meta, body_steps
KEYS = ["b0", "z", "zx", "b_head", "b_cns", "b_abd", "b_pel", "b_back", "b_ul", "b_ll", "b_sch", "b_skin", "b_ext"]
BOX, GRP, CH = body_meta.load_manifests(D, KEYS)
import desc_body
bmeta, miss, _bp = body_meta.build_meta(D, desc_body.D, KEYS)
if miss:
    print("WARNING no Chinese name for", sorted(set(miss)))
for k, v in bmeta.items():
    c["META"].setdefault(k, v)
SPLIT_META = {
    "b_rectum": {"zh": "直肠", "en": "Rectum", "d": "在第 3 骶椎平面续于乙状结肠，沿骶、尾骨前面下行，穿盆膈续为肛管，长 10–14 cm。矢状面上有两个弯曲：骶曲凸向后，会阴曲凸向前；下部膨大为直肠壶腹，内有 3 条直肠横襞，中间一条最大且恒定，距肛门约 7 cm。男性直肠前方是膀胱、精囊和前列腺，直肠指检可以摸到前列腺。原始数据的直肠与乙状结肠是一个网格，这里按第 3 骶椎和盆膈两个平面切分。"},
    "b_anal_canal": {"zh": "肛管", "en": "Anal canal", "d": "直肠穿过盆膈以下的部分，长约 4 cm，周围有肛门内括约肌（平滑肌）和肛门外括约肌（骨骼肌）。内面有肛柱、肛瓣和齿状线，齿状线上下的血供、神经和淋巴回流不同，是内痔和外痔的分界。原始数据的肛管与直肠是一个网格，这里按盆膈平面切分。"},
    "b_caecum": {"zh": "盲肠", "en": "Caecum", "d": "大肠的起始部，位于右髂窝，下端为盲端，上续升结肠，左侧有回肠末端开口（回盲口，有回盲瓣），后内侧壁有阑尾附着。原始数据的盲肠与升结肠是一个网格，这里按阑尾根部稍下方的回盲口平面切分。"},
    "b_ileum": {"zh": "回肠", "en": "Ileum", "d": "小肠的末段，约占空、回肠全长的远侧 3/5，主要位于腹腔右下部和盆腔。管径较细、管壁较薄、颜色较淡，有集合淋巴滤泡，末端在右髂窝经回盲口通盲肠。原始数据把空肠和回肠做成一个网格，这里按位置（右下部为回肠）切分，分界是示意的。"},
}
for k, v in SPLIT_META.items():
    c["META"][k] = v
for k, v in json.load(open(D + "b_sch.meta.json")).items():
    c["META"][k] = v
for k, v in json.load(open(D + "b_ext.meta.json")).items():
    c["META"][k] = v
import skin_meta
for _p in json.load(open(D + "b_skin.manifest.json"))["parts"]:
    c["META"][_p["id"]] = skin_meta.meta_for(_p["id"])
# left/right text checked against where the structure actually lies (the source names a few pieces with the wrong side)
_side = body_meta.load_vertices(D, KEYS, lambda p: p["id"].startswith(("b_", "a_", "att_")) and p["id"].endswith(("_r", "_l")))
_mid = (float(np.median(_side["b_hip_bone_r"][:, 0])) + float(np.median(_side["b_hip_bone_l"][:, 0]))) / 2
_fixed = []
for k, v in _side.items():
    x = float(np.median(v[:, 0])) - _mid
    want = "r" if x < 0 else "l"
    if abs(x) > 3 and want != k[-1] and k in c["META"]:
        mm = c["META"][k]
        a_, b_ = ("（右）", "（左）") if want == "l" else ("（左）", "（右）")
        mm["zh"] = mm["zh"].replace(a_, b_)
        mm["en"] = mm["en"].replace(", right", ", left") if want == "l" else mm["en"].replace(", left", ", right")
        _fixed.append(k)
print("  side text corrected by position:", _fixed)
# corrections found in the whole-model audit
import re as _re, fixes_meta
_sidez = {"r": ("（右）", ", right"), "l": ("（左）", ", left")}
for _side in ("r", "l"):
    for _b, (_zh, _en, _role, _d) in fixes_meta.ATT.items():
        _k = _b + "_" + _side
        if _k in CH:
            c["META"][_k] = {"zh": _zh + _sidez[_side][0], "en": _en + _sidez[_side][1], "d": _d, "att": _role}
for _k, _v in c["META"].items():
    _b = _re.sub(r"_[rl]$", "", _k)
    if _b in fixes_meta.D:
        _v["d"] = fixes_meta.D[_b]
    _v["d"] = _v["d"].replace("标本一里", "")
    if CH.get(_k) in ("z", "zx") and _k not in fixes_meta.KEEP_PARTIAL:
        _v["d"] = _re.sub(fixes_meta.PARTIAL_NOTE, "", _v["d"])
for _side in ("r", "l"):
    for _b, (_zh, _en, _role, _d) in fixes_meta.ATT_BODY.items():
        _k = _b + "_" + _side
        if _k in c["META"]:
            c["META"][_k].update(zh=_zh + _sidez[_side][0], en=_en + _sidez[_side][1], d=_d, att=_role)
for _k, (_zh, _en, _d) in fixes_meta.ZH.items():
    if _k in c["META"]:
        c["META"][_k].update(zh=_zh, en=_en, d=_d)
for _k, _z in fixes_meta.ZHN.items():
    if _k in c["META"]:
        c["META"][_k]["zh"] = _z
# nerve and blood supply of every muscle
import muscle_supply
_n, _miss = muscle_supply.apply(c["META"], body_meta.SUBG)
print("  muscle supply added:", _n, "without entry:", _miss)
# names that already say the side ("右睾丸动脉") do not need the side suffix again
for k, v in c["META"].items():
    for a_, b_ in (("右", "（右）"), ("左", "（左）")):
        if v.get("zh", "").startswith(a_) and v["zh"].endswith(b_):
            v["zh"] = v["zh"][: -len(b_)]
for k in ("recta_r", "recta_l", "eao_r", "eao_l", "iliol_r", "iliol_l"):
    if k in c["META"]:
        c["META"][k]["zh"] = c["META"][k]["zh"].replace("（上部）", "")
        c["META"][k]["en"] = c["META"][k]["en"].replace(" (upper part)", "")
PINIDS = set()
for key in ("z", "zx"):
    PINIDS |= {q["id"] for q in json.load(open(D + key + ".manifest.json")).get("pins", [])}
# whole-body landmarks from the source's label anchors
import lm_zh
LMB = {}
for l in json.load(open(D + "lm_body.json")):
    name = l["id"][3:]
    lim = 25 if any(w in name.lower() for w in ("foramen", "canal", "hiatus", "fossa", "notch", "sulcus", "groove", "fissure")) else 8
    if l["id"] in PINIDS or name in lm_zh.SKIP or l["d"] > lim or l["host"] not in CH or l["host"] not in c["META"]:
        continue
    zh = lm_zh.LZ.get(name) or lm_zh.LZ.get(name.strip())
    if not zh:
        print("  landmark without a Chinese name:", name); continue
    hz = c["META"][l["host"]]["zh"]
    d = lm_zh.LD.get(name) or f"{hz}上的标志点，位置来自原始数据。"
    c["META"][l["id"]] = {"zh": zh, "en": name.strip("()[] "), "d": d}
    LMB.setdefault(CH[l["host"]], []).append({k: l[k] for k in ("id", "p", "n", "src", "host")})
    CH[l["id"]] = CH[l["host"]]
PINIDS |= {q["id"] for v in LMB.values() for q in v}
print("  body landmarks:", sum(len(v) for v in LMB.values()))
# chest steps: region thorax; keep those whose structures exist
def has(k):
    return k in GRP or k in BOX or k in PINIDS
chest = []
for s in c["STEPS"]:
    if s.get("needs") and not all(has(k) for k in s["needs"]):
        continue
    if s["id"] in ("overall",) and False:
        continue
    s = dict(s); s["region"] = "thorax"; s.pop("needs", None)
    if s["states"].get("lymph") in ("s", "g"):
        s["states"] = dict(s["states"]); s["states"].update({g: "h" for g in ("lymph_head", "lymph_abd", "lymph_pel", "lymph_ul", "lymph_ll")})
    chest.append(s)
ALLSTEPS, warn = body_meta.process_steps(body_steps.STEPS[:0] + chest, GRP, BOX, CH, c["META"], PINIDS)
for s in ALLSTEPS:
    s["chunks"] = sorted(set(s["chunks"]) | {"b0", "z", "zx"}, key=lambda x: (x != "b0", x != "z", x))
bsteps, warn2 = body_meta.process_steps(body_steps.STEPS, GRP, BOX, CH, c["META"], PINIDS)
ORDER = [r["key"] for r in body_steps.REGIONS]
ALLSTEPS = sorted(bsteps + ALLSTEPS, key=lambda s: ORDER.index(s["region"]))
# step warnings: a state or label that names no structure. The ones in known_warnings.json are harmless
# (thorax steps name compound labels; one step lists both spellings of a left/right pair), so only new ones are shown.
_known_w = {tuple(x) for x in json.load(open(CONTENT + "known_warnings.json", encoding="utf-8"))} if os.path.exists(CONTENT + "known_warnings.json") else set()
_new_w = [w for w in warn + warn2 if tuple(w) not in _known_w]
for w in _new_w:
    print("  !! 步骤里有找不到的结构（步骤编号, state/label, 结构编号）:", w)
print("  步骤检查：%d 条新警告，%d 条已知的无害警告" % (len(_new_w), len(warn + warn2) - len(_new_w)))
c["STEPS"] = ALLSTEPS
zman = json.load(open(D + "z.manifest.json"))
HIB = [k for k in ("zh_heart", "zh_lung", "zh_bone", "zh_mus", "hb_skull", "hb_bone", "hb_mus_ul", "hb_mus_ll", "hb_mus_tr", "hb_cns", "hb_visc") if os.path.exists(D + k + ".manifest.json")]
sp = [x for x in c["SPECS"] if x["key"] == "z"][0]
sp["man"] = {"axis": zman["axis"], "lvc": zman["lvc"], "lvr": zman["lvr"]}
SPLIT_SRC = {"b_jejunum", "b_sigmoid_colon", "b_descending_colon", "b_ascending_colon"}      # low-res parts cut after export: no matching hi mesh
sp["hi"] = [{"file": "data/" + k, "ids": [p["id"] for p in json.load(open(D + k + ".manifest.json"))["parts"] if p["id"] not in SPLIT_SRC and p["id"] not in body_meta.DROP]} for k in HIB]
sp.pop("ext", None)
_nskin = sum(1 for k in BOX if k.startswith(("derm_", "cutan_")))
sp["sub"] = ("模型是一名成年男性，几何数据来自 BodyParts3D，经 Z-Anatomy 整理，共约 " + str(len(BOX) - _nskin) + " 个结构：骨和骨连结、骨骼肌及其附着点、动脉、静脉、神经、脑和脊髓、"
             "感觉器、内脏、淋巴结和体表分区，另有 " + str(_nskin) + " 块皮节和皮神经分布区。心腔内的结构、心传导系、心包、腹膜及其形成的结构、三层脑膜、局部解剖的管和间隙、肾的内部结构等，"
             "原始数据里没有，是按周围结构推算的示意。数据按部位分块，用到哪个部位才下载哪一块。")
sp["missing"] = ["模型是男性，没有女性生殖器。",
                 "直肠、肛管、盲肠、回肠和乙状结肠在原始数据里与相邻肠管连成一个网格，这里按教科书的分界平面切开；空肠和回肠的分界是按位置划分的示意。",
                 "脑和脊髓的传导束沿用原始数据里的示意形态。",
                 "心包、心传导系、二尖瓣和三尖瓣的前瓣没有真实形态的数据，胸部用的是推算的示意结构。",
                 "胸部以外的肌附着点，按教科书的起止骨核对过；靠近关节、难以判断的少数附着点保留原始标记。",
                 "空腔脏器的黏膜面、肾的内部结构、腹膜、脑膜和局部解剖的间隙，是按周围结构推算的示意形态。",
                 "关节动作演示里，肌和皮肤的形变是简化的，不是真实的软组织力学；断层影像对照是按组织类型计算的示意图。"]
c["SPECS"] = [sp]
# other names people search for
ALIAS = {"reg_icf_r": "胸三角 锁胸三角 三角肌胸大肌三角", "reg_icf_l": "胸三角 锁胸三角 三角肌胸大肌三角", "b_uvula_of_palate": "悬雍垂",
         "b_caudate_nucleus_r": "基底核 纹状体", "b_caudate_nucleus_l": "基底核 纹状体", "b_lentiform_nucleus_r": "基底核 纹状体 壳 苍白球", "b_lentiform_nucleus_l": "基底核 纹状体 壳 苍白球",
         "x_peritoneum": "腹膜腔 脏腹膜 腹膜", "x_omental_bursa": "小网膜囊", "x_vocal_fold_r": "声带 声门", "x_vocal_fold_l": "声带 声门", "x_vestibular_fold_r": "室带 假声带",
         "x_vestibular_fold_l": "室带 假声带", "x_hepatorenal_recess": "Morison 肝肾陷凹", "b_hepatic_portal_vein": "门静脉", "x_epiploic_foramen": "Winslow 小网膜孔",
         "x_rectovesical_pouch": "膀胱直肠陷凹 Douglas", "x_adductor_canal_r": "Hunter 管", "x_adductor_canal_l": "Hunter 管", "x_tarsal_tunnel_r": "跗管 踝管", "x_tarsal_tunnel_l": "跗管 踝管",
         "x_dura_mater_cranial": "脑膜 硬膜", "x_arachnoid_mater": "脑膜 蛛网膜下隙 蛛网膜下腔", "x_pia_mater": "脑膜", "x_internal_vertebral_venous_plexus": "椎静脉丛 Batson",
         "x_tfcc_r": "TFCC 关节盘", "x_tfcc_l": "TFCC 关节盘", "x_mesentery": "肠系膜根 小肠系膜根"}
for _k, _c in {"x_dura_mater_cranial": 0xd2c094, "x_arachnoid_mater": 0xbfd6ea, "x_pia_mater": 0xd99a96}.items():
    if _k in c["META"]: c["META"][_k]["col"] = _c
for _k, _a in ALIAS.items():
    if _k in c["META"]: c["META"][_k]["a"] = _a
# chunk of every structure (search loads it on demand) and the origin / drainage chains
import trace_tree
_vs = body_meta.load_vertices(D, KEYS, lambda p: True)
_vs = {k: v[np.linspace(0, len(v) - 1, min(len(v), 400)).astype(int)] for k, v in _vs.items()}
_T, _R, _N, _S, _un, _far = trace_tree.build(c["META"], body_meta.SUBG, _vs, _mid)
if _un: print("  trace: unresolved", _un)
for _k, _v in _T.items(): c["META"][_k]["tp"] = _v
for _k, _v in _R.items(): c["META"][_k]["tr"] = _v
for _k, _v in _N.items(): c["META"][_k]["tn"] = _v
for _k, _v in _S.items(): c["META"][_k]["ts"] = _v
print("  trace links:", len(_T), "roots:", len(_R))
for _k, _v in c["META"].items():
    if _k in CH: _v["c"] = CH[_k]
    if _k in PINIDS: _v["pin"] = 1
import motions
_mv = body_meta.load_vertices(D, KEYS, lambda p: p["id"] in ("b_humerus_r", "b_radius_r", "b_ulna_r", "b_femur_r", "b_tibia_r", "b_fibula_r", "b_distal_phalanx_of_second_finger_of_foot_r"))
MOTIONS = motions.build(_mv, c["META"], _mid)
print("  motions:", [(m["id"], len(m["ago"]), len(m["ant"])) for m in MOTIONS])
CHUNKS = {}
for k in KEYS:
    CHUNKS[k] = {"file": "data/" + k, "mb": round(os.path.getsize(D + k + ".bin") / 1e6, 1), "label": body_steps.CHUNK_LABEL[k][0]}
present = set(GRP)
BODYG = [{"id": g, "name": n, "color": col} for g, n, col in body_meta.GNAME if g in present]
_known = {g["id"] for g in BODYG}
for key in KEYS:
    for p in json.load(open(D + key + ".manifest.json"))["parts"]:
        if p.get("sch") and p["id"] in c["META"]:
            c["META"][p["id"]]["sch"] = 1
        if key in ("z", "zx"):
            continue
        cg = body_meta.coarse(p["group"])
        if cg not in _known and cg not in ("chest", "mus_back", "lig", "nerve", "lymph", "fascia", "surface", "attach"):
            _known.add(cg); BODYG.append({"id": cg, "name": cg, "color": "#bbbbbb"}); print("  group without a name:", cg)
# old frame() kept for the thorax steps' frame keys
# index of every structure for developers: id, Chinese and English name, chunk (python dev.py find 关键词)
os.makedirs(DIST, exist_ok=True)
with open(DIST + "structures.tsv", "w", encoding="utf-8") as _f:
    _f.write("id\tzh\ten\tchunk\n")
    for _k, _v in sorted(c["META"].items()):
        if isinstance(_v, dict):
            _f.write("%s\t%s\t%s\t%s\n" % (_k, _v.get("zh", ""), _v.get("en", ""), _v.get("c", "")))
CORE = "00-core.js"
MODULES = [(_re.sub(r"^\d+-|\.js$", "", f), "app/" + f) for f in sorted(os.listdir(WEB + "app")) if f.endswith(".js") and f != CORE]
MODULES.insert([m for m, f in MODULES].index("structures") + 1, ("shaders", "shaders.js"))
_mods = {m for m, f in MODULES}
assert len(_mods) == len(MODULES) and not _mods & {"halted", "$", "fail", "use", "module", "hooks"}
def _module_text(mod, path, known):
    t = open(WEB + path, encoding="utf-8").read()
    if not t.startswith("AV.module('%s', function (" % mod) or not t.rstrip().endswith("});"):
        sys.exit("%s 应该以 AV.module('%s', function (…) { 开头，以 }); 结尾" % (path, mod))
    for a, u in _re.findall(r"([A-Za-z_$][\w$]*) = AV\.use\('([^']*)'\)", t):
        if u not in known: sys.exit("%s 里的 AV.use('%s')：没有这个模块" % (path, u))
        if a != u[0].upper() + u[1:]: sys.exit("%s：模块 %s 要用 %s 这个名字引入，现在写的是 %s" % (path, u, u[0].upper() + u[1:], a))
    return t
def _check_exports(texts):
    name = lambda m: m[0].upper() + m[1:]
    exported = {m: set(_re.findall(r"(?<![\w$.])%s\.([A-Za-z_$][\w$]*)\s*=(?!=)" % name(m), t)) for m, t in texts.items()}
    for m, t in texts.items():
        for o in exported:
            if o == m: continue
            for n in sorted(set(_re.findall(r"(?<![\w$.])%s\.([A-Za-z_$][\w$]*)" % name(o), t)) - exported[o]):
                sys.exit("模块 %s 用了 %s.%s，但模块 %s 没有导出它（在它的文件里写 %s.%s = …）" % (m, name(o), n, o, name(o), n))
APP_OPEN, APP_CLOSE = "(function () {\n  'use strict';\n", "})();\n"
_texts = {m: _module_text(m, f, _mods) for m, f in MODULES}
_hooks = _module_text("hooks", "test-hooks.js", _mods | {"hooks"})
_check_exports(dict(_texts, hooks=_hooks))
app = APP_OPEN + open(WEB + "app/" + CORE, encoding="utf-8").read() + "".join(_texts[m] for m, f in MODULES)
app = app.replace("__META__", js(c["META"])).replace("__SPECS__", js(c["SPECS"])).replace("__STEPS__", js(c["STEPS"])).replace("__REGIONS__", js(body_steps.REGIONS)).replace("__BODYG__", js(BODYG)).replace("__MOTIONS__", js(MOTIONS))
head = open(WEB + "head.html", encoding="utf-8").read()
TAIL = APP_CLOSE + open(WEB + "tail.html", encoding="utf-8").read()
out = head + "<script>\n" + app + TAIL
S = OUT_WEB
os.makedirs(S + "data", exist_ok=True)
# open meshes (boundary edges) keep their cut-face mesh; closed ones only need it while a cut plane is on
def open_flags(m, buf):
    for p in m["parts"]:
        idx = np.frombuffer(buf, dtype="<u4" if p["big"] else "<u2", count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(np.int64)
        e = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]])
        e.sort(1)
        _, cnt = np.unique(e[:, 0] * 4294967296 + e[:, 1], return_counts=True)
        if (cnt != 2).any(): p["open"] = 1
        else: p.pop("open", None)
for f in os.listdir(S + "data"):
    if f.endswith(".json") and not f.endswith(".m.json"): os.remove(S + "data/" + f)
for f in os.listdir(S + "data"):
    if f.split(".")[0] in ("vhf", "vhm"): os.remove(S + "data/" + f)
# hollow organs: add an inner (mucosal) surface so a cut shows the wall and the lumen
WALL = {"stomach": 5.0, "b_duodenum": 3.0, "b_jejunum": 2.4, "b_ileum": 2.2, "b_caecum": 3.0, "b_ascending_colon": 3.0, "b_transverse_colon": 3.0,
        "b_descending_colon": 3.0, "b_sigmoid_colon": 3.0, "b_rectum": 4.0, "b_urinary_bladder": 4.0, "b_gallbladder": 2.0}
def hollow_chunk(m, buf):
    if not any(p["id"] in WALL for p in m["parts"]): return m, buf
    mn = np.array(m["min"]); ext = m["ext"]; out = bytearray(); parts = []
    def pad():
        while len(out) % 4: out.append(0)
    for p in m["parts"]:
        p = dict(p)
        q = np.frombuffer(buf, dtype="<u2", count=p["nv"] * 3, offset=p["vo"]).reshape(-1, 3)
        F = np.frombuffer(buf, dtype="<u4" if p["big"] else "<u2", count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(np.int64)
        ao = np.frombuffer(buf, dtype="u1", count=p["nv"], offset=p["ao"]) if "ao" in p else None
        af = np.frombuffer(buf, dtype="u1", count=p["nv"], offset=p["af"]) if "af" in p else None
        if p["id"] in WALL and not p.get("hol"):
            V = q.astype(float) / 65535 * ext + mn
            fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            if (fn * V[F[:, 0]]).sum() < 0: fn = -fn; F = F[:, ::-1]          # outward winding
            N = np.zeros_like(V)
            for j in range(3): np.add.at(N, F[:, j], fn)
            N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            Vi = V - N * WALL[p["id"]]
            V = np.concatenate([V, Vi]); F = np.concatenate([F, F[:, ::-1] + len(q)])
            q = np.round((V - mn) / ext * 65535).clip(0, 65535).astype("<u2")
            if ao is not None: ao = np.concatenate([ao, ao]); af = np.concatenate([af, af])
            p["hol"] = 1
        p["nv"] = int(len(q)); p["ni"] = int(F.size); p["big"] = len(q) > 65535
        pad(); p["vo"] = len(out); out += np.ascontiguousarray(q).astype("<u2").tobytes()
        pad(); p["io"] = len(out); out += F.astype("<u4" if p["big"] else "<u2").tobytes()
        if ao is not None:
            pad(); p["ao"] = len(out); out += np.ascontiguousarray(ao).tobytes()
            pad(); p["af"] = len(out); out += np.ascontiguousarray(af).tobytes()
        parts.append(p)
    m = dict(m); m["parts"] = parts
    return m, bytes(out)
# compression: triangles sorted along a Morton curve, vertices renumbered by first use, then per part
# delta-coded positions and indices with their bytes split into planes, the whole buffer gzipped (browser DecompressionStream)
import gzip
def _morton(P):
    P = ((P - P.min(0)) / max(1e-9, float((P.max(0) - P.min(0)).max())) * 1023).astype(np.int64)
    code = np.zeros(len(P), np.int64)
    for b in range(10):
        for a in range(3):
            code |= ((P[:, a] >> b) & 1) << (3 * b + a)
    return code
def _planes(q, F, w):
    d = (np.diff(np.concatenate([np.zeros((1, 3), np.int64), q.astype(np.int64)]), axis=0) & 0xFFFF).astype("<u2")
    vb = d.view(np.uint8).reshape(-1, 6).T.copy().tobytes()
    I = F.ravel()
    di = (np.diff(np.concatenate([[0], I])) & (0xFFFFFFFF if w == 4 else 0xFFFF)).astype("<u4" if w == 4 else "<u2")
    ib = di.view(np.uint8).reshape(-1, w).T.copy().tobytes()
    return vb, ib
def pack_chunk(m, buf):
    import zlib
    out = bytearray(); parts = []
    step = 1
    while step * 2 * m["ext"] / 65535 <= 0.12: step *= 2          # keep about 0.06-0.12 mm precision (far below what the eye can see)
    def pad():
        while len(out) % 4: out.append(0)
    for p in m["parts"]:
        p = dict(p)
        q = np.frombuffer(buf, dtype="<u2", count=p["nv"] * 3, offset=p["vo"]).reshape(-1, 3)
        if step > 1: q = np.minimum((q.astype(np.int64) + step // 2) // step * step, 65535).astype("<u2")
        F = np.frombuffer(buf, dtype="<u4" if p["big"] else "<u2", count=p["ni"], offset=p["io"]).reshape(-1, 3).astype(np.int64)
        ex = {k_: np.frombuffer(buf, dtype="u1", count=p["nv"], offset=p[k_]) for k_ in ("ao", "af") if k_ in p}
        w = 4 if p["big"] else 2
        best = _planes(q, F, w); best_ex = ex
        if len(F) > 64:
            F2 = F[np.argsort(_morton(q[F].mean(1).astype(float)), kind="stable")]
            first = np.unique(F2.ravel(), return_index=True)
            order = first[0][np.argsort(first[1])]
            rest = np.setdiff1d(np.arange(len(q)), order)
            perm = np.concatenate([order, rest]); inv = np.empty_like(perm); inv[perm] = np.arange(len(perm))
            alt = _planes(q[perm], inv[F2], w)
            if len(zlib.compress(alt[0] + alt[1], 6)) < len(zlib.compress(best[0] + best[1], 6)):
                best = alt; best_ex = {k_: v[perm] for k_, v in ex.items()}
        pad(); p["vo"] = len(out); out += best[0]
        pad(); p["io"] = len(out); out += best[1]
        for k_, v in best_ex.items():
            pad(); p[k_] = len(out); out += np.ascontiguousarray(v).tobytes()
        parts.append(p)
    pad()
    m = dict(m); m["parts"] = parts; m["gz"] = 1
    return m, gzip.compress(bytes(out), 9, mtime=0)
# packing takes most of the build time (~40 s), so packed chunks are cached by the hash of their input and of the packing code
import hashlib, inspect
_PACK_SRC = "".join(inspect.getsource(f) for f in (_morton, _planes, pack_chunk)).encode()
os.makedirs(PACK_CACHE, exist_ok=True)
_packed_n = 0
for k in KEYS + HIB:
    m = json.load(open(D + k + ".manifest.json")); buf = open(D + k + ".bin", "rb").read()
    m, buf = hollow_chunk(m, buf)
    m["parts"] = [p for p in m["parts"] if p["id"] not in body_meta.DROP]
    open_flags(m, buf)
    if k in LMB:
        m["pins"] = m.get("pins", []) + LMB[k]
    h = hashlib.sha1(json.dumps(m, sort_keys=True).encode() + buf + _PACK_SRC).hexdigest()[:16]
    cm, cb = PACK_CACHE + f"{k}.{h}.m.json", PACK_CACHE + f"{k}.{h}.gz"
    if os.path.exists(cm) and os.path.exists(cb):
        m = json.load(open(cm)); buf = open(cb, "rb").read()
    else:
        m, buf = pack_chunk(m, buf); _packed_n += 1
        for f in os.listdir(PACK_CACHE):
            if f.startswith(k + ".") and f.split(".")[1] != h: os.remove(PACK_CACHE + f)
        json.dump(m, open(cm, "w"), separators=(",", ":")); open(cb, "wb").write(buf)
    json.dump(m, open(S + f"data/{k}.m.json", "w"), separators=(",", ":"))
    open(S + f"data/{k}.wasm", "wb").write(buf)   # gzip of the filtered mesh buffer (not WebAssembly); the host only serves known extensions
    for ext in (".bin", ".glb"):
        if os.path.exists(S + f"data/{k}{ext}"): os.remove(S + f"data/{k}{ext}")
for k in CHUNKS:
    CHUNKS[k]["mb"] = round(os.path.getsize(S + f"data/{k}.wasm") / 1e6, 1)
assert out.count("__CHUNKS__") == 1
out = out.replace("__CHUNKS__", js(CHUNKS))
open(S + "index.html", "w", encoding="utf-8").write(out)
# offline copy for a local folder: three.js bundled, data as script files (opens with a double click, no server)
import base64, shutil
L = OUT_LOCAL
os.makedirs(L + "data", exist_ok=True); os.makedirs(L + "vendor", exist_ok=True)
shutil.copy(THREE, L + "vendor/three.min.js")
shutil.copy(ORBIT, L + "vendor/OrbitControls.js")
loc = out.replace("https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js", "vendor/three.min.js").replace("https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js", "vendor/OrbitControls.js")
assert "vendor/three.min.js" in loc and "vendor/OrbitControls.js" in loc
loc = loc.replace("<head>", "<head>\n<script>window.OFFLINE = true; window.__D = {};</script>", 1)
loc = _no_cdn_fonts(loc)
open(L + "index.html", "w", encoding="utf-8").write(loc)
for f in os.listdir(S + "data"):
    if f.endswith(".m.json"):
        k = f[:-7]
        mm = open(S + "data/" + f, encoding="utf-8").read()
        bb = base64.b64encode(open(S + "data/" + k + ".wasm", "rb").read()).decode()
        open(L + "data/" + k + ".js", "w", encoding="utf-8").write('window.__D["' + k + '"]={"m":' + mm + ',"b":"' + bb + '"};')
# server copy: binary data (no base64), three.js bundled so it does not depend on a CDN
V = OUT_SERVER
os.makedirs(V + "data", exist_ok=True); os.makedirs(V + "vendor", exist_ok=True)
shutil.copy(L + "vendor/three.min.js", V + "vendor/"); shutil.copy(L + "vendor/OrbitControls.js", V + "vendor/")
srv = out.replace("https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js", "vendor/three.min.js").replace("https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js", "vendor/OrbitControls.js")
srv = _no_cdn_fonts(srv)
open(V + "index.html", "w", encoding="utf-8").write(srv)
for f in os.listdir(S + "data"):
    if f.endswith(".m.json") or f.endswith(".wasm"): shutil.copy(S + "data/" + f, V + "data/" + f)
open(V + "serve.py", "w", encoding="utf-8").write(SERVE_PY)
open(V + "README.md", "w", encoding="utf-8").write("# 人体逐层解剖：服务器版\n\n这个文件夹由 `src/build.py` 生成，不要手改。运行 `python3 serve.py 8080` 即可提供网页，部署步骤见仓库里的 `docs/deployment.md`。\n")
os.chmod(V + "serve.py", 0o755)
os.makedirs(S + "vendor", exist_ok=True); shutil.copy(THREE, S + "vendor/"); shutil.copy(ORBIT, S + "vendor/")
# Keep attribution and license files with each independently distributed copy.
for target in (S, L, V):
    for name in ("LICENSE", "NOTICE.md"):
        shutil.copyfile(ROOT + name, target + name)
    shutil.copyfile(WEB + "vendor/LICENSE", target + "vendor/LICENSE")
test = out.replace("https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js", "vendor/three.min.js").replace("https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js", "vendor/OrbitControls.js")
LOOP = "(function loop(now) { Render.frame(now || performance.now()); requestAnimationFrame(loop); })();"
assert test.count(LOOP) == 1 and test.endswith(TAIL)
test = test.replace(LOOP, "window.__ready = true;\n      (function loop(now) { if (!window.__pause) Render.frame(now || performance.now()); requestAnimationFrame(loop); })();")
test = test[:-len(TAIL)] + _hooks + TAIL
test = _no_cdn_fonts(test).replace("<script src=\"vendor/three.min.js\"></script>", "<script>window.__pause = true;</script><script src=\"vendor/three.min.js\"></script>")
assert "window.__pause = true" in test
open(S + "test.html", "w", encoding="utf-8").write(test)
print("完成：%d 个步骤，%d 个结构；重新压缩了 %d 块网格（其余用缓存）" % (len(c["STEPS"]), len(c["META"]), _packed_n), flush=True)
