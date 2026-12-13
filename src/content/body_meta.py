"""Whole-body content for src/build.py: META entries, tree groups, chunk table, regions and processed steps."""
import json, os, sys, re, pickle, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # body_zh1-3 live next to this file
import body_zh1, body_zh2, body_zh3
import body_steps

ZH = {**body_zh1.ZH1, **body_zh2.ZH2, **body_zh3.ZH3}
SIDE = {"r": "右", "l": "左"}
SIDE_EN = {"r": "right", "l": "left"}

# coarse groups shown in the tree, in order
GNAME = [
    ("bone_head", "颅骨和颈椎", "#dcd0b4"), ("teeth", "牙", "#f1ece0"), ("bone_abd", "腰椎", "#dcd0b4"), ("bone_pel", "骨盆和骶尾骨", "#dcd0b4"),
    ("bone_ul", "上肢骨", "#dcd0b4"), ("bone_ll", "下肢骨", "#dcd0b4"),
    ("joint_head", "头颈部的连结", "#d9d2bf"), ("joint_abd", "腰部的连结", "#d9d2bf"), ("joint_pel", "骨盆的连结", "#d9d2bf"), ("joint_ul", "上肢的关节和韧带", "#d9d2bf"),
    ("joint_ll", "下肢的关节和韧带", "#d9d2bf"), ("joint_thx", "胸部的连结（补充）", "#d9d2bf"),
    ("mus_head", "头颈肌", "#b0473d"), ("mus_abd", "腹壁肌和腹后壁肌", "#b0473d"), ("mus_pel", "盆底肌", "#b0473d"), ("mus_ul", "上肢肌", "#b0473d"), ("mus_ll", "下肢肌", "#b0473d"),
    ("fasc_head", "头颈部的筋膜", "#e2dac4"), ("fasc_back", "背部的筋膜和滑膜囊", "#e2dac4"), ("fasc_ul", "上肢的筋膜、腱鞘和滑膜囊", "#e2dac4"),
    ("fasc_ll", "下肢的筋膜、腱鞘和滑膜囊", "#e2dac4"), ("fasc_thx", "胸背部的滑膜囊", "#e2dac4"), ("fasc_abd", "腹部的筋膜", "#e2dac4"), ("fasc_pel", "盆部的筋膜", "#e2dac4"),
    ("att_head", "头颈肌的附着点", "#d2453a"), ("att_back", "背肌的附着点", "#d2453a"), ("att_abd", "腹肌的附着点", "#d2453a"), ("att_pel", "盆部肌的附着点", "#d2453a"),
    ("att_ul", "上肢肌的附着点", "#d2453a"), ("att_ll", "下肢肌的附着点", "#d2453a"),
    ("art_head", "头颈部和脑的动脉", "#c8473d"), ("art_abd", "腹部的动脉", "#c8473d"), ("art_pel", "盆部的动脉", "#c8473d"), ("art_ul", "上肢的动脉", "#c8473d"), ("art_ll", "下肢的动脉", "#c8473d"),
    ("vein_head", "头颈部的静脉和硬脑膜窦", "#3f69b0"), ("vein_abd", "腹部的静脉", "#3f69b0"), ("vein_pel", "盆部的静脉", "#3f69b0"), ("vein_ul", "上肢的静脉", "#3f69b0"),
    ("vein_ll", "下肢的静脉", "#3f69b0"),
    ("cns", "脑和脊髓", "#dcb4a3"), ("nerve_head", "脑神经和头颈部的神经", "#e2c04a"), ("nerve_abd", "腰丛的神经", "#e2c04a"), ("nerve_pel", "盆部的神经", "#e2c04a"),
    ("nerve_ul", "上肢的神经", "#e2c04a"), ("nerve_ll", "下肢的神经", "#e2c04a"), ("sense", "视器和前庭蜗器", "#f2efe8"),
    ("visc_head", "口、鼻、咽、喉和唾液腺", "#d49a8d"), ("visc_abd", "腹腔脏器", "#c9907e"), ("visc_pel", "盆腔脏器和男性生殖器", "#c78f7c"),
    ("surf_head", "头颈部的体表分区", "#e8c2a8"), ("surf_abd", "腹部的体表分区", "#e8c2a8"), ("surf_pel", "会阴和骶部的体表分区", "#e8c2a8"), ("surf_ul", "上肢的体表分区", "#e8c2a8"),
    ("surf_ll", "下肢的体表分区", "#e8c2a8"), ("surf_back", "背部的体表分区", "#e8c2a8"), ("surf_thx", "胸背部的体表分区（补充）", "#e8c2a8"), ("surf_hair", "毛发", "#4a3527"), ("derm", "皮节", "#c98f8f"), ("perit", "腹膜和腹膜形成的结构", "#e6d6a8"), ("space", "局部解剖的间隙、管和三角", "#7fb2e0"), ("cutan", "皮神经分布区", "#8fb6c9"),
]

DG = {
 "bone_head": "颅骨和上部颈椎。", "teeth": "恒牙。模型每侧上、下颌各有 7 颗（不含第三磨牙）。", "bone_abd": "腰椎：椎体大而肥厚，棘突宽短呈板状、水平后伸。",
 "bone_pel": "参与构成骨盆。", "bone_ul": "上肢骨。", "bone_ll": "下肢骨。",
 "joint_head": "头颈部的连结。", "joint_abd": "腰部的椎间连结。", "joint_pel": "骨盆的连结。", "joint_ul": "上肢的关节和韧带。", "joint_ll": "下肢的关节和韧带。",
 "mus_ul_sh": "肩肌，起自上肢带骨，止于肱骨，运动肩关节。", "mus_ul_arm_a": "臂肌前群，由肌皮神经支配，主要屈肘关节。", "mus_ul_arm_p": "臂肌后群，由桡神经支配，伸肘关节。",
 "mus_ul_fa_a1": "前臂肌前群浅层，多以屈肌总腱起自肱骨内上髁，屈腕、屈肘，部分使前臂旋前。", "mus_ul_fa_a2": "前臂肌前群中层（指浅屈肌），屈近侧指间关节、掌指关节和腕关节，由正中神经支配。",
 "mus_ul_fa_a3": "前臂肌前群深层。", "mus_ul_fa_p1": "前臂肌后群浅层，以伸肌总腱起自肱骨外上髁，伸腕、伸指，由桡神经深支支配。",
 "mus_ul_fa_p2": "前臂肌后群深层，由桡神经深支（骨间后神经）支配。", "mus_ul_hand": "手肌，司手指的精细运动。",
 "mus_ll_hip_a": "髋肌前群（髂腰肌），屈髋关节并使其外旋。", "mus_ll_hip_p": "髋肌后群（臀部的肌），伸、外展或外旋髋关节。", "mus_ll_th_a": "大腿肌前群，由股神经支配。",
 "mus_ll_th_m": "大腿肌内侧群，主要使髋关节内收，由闭孔神经支配。", "mus_ll_th_p": "大腿肌后群（腘绳肌），伸髋、屈膝，由坐骨神经支配。",
 "mus_ll_leg_a": "小腿肌前群，使足背屈，由腓深神经支配。", "mus_ll_leg_l": "小腿肌外侧群，使足跖屈和外翻，由腓浅神经支配。",
 "mus_ll_leg_p1": "小腿肌后群浅层（小腿三头肌），使足跖屈，由胫神经支配。", "mus_ll_leg_p2": "小腿肌后群深层，由胫神经支配。", "mus_ll_foot": "足肌，主要维持足弓。",
 "mus_hd_face": "面肌（表情肌），止于皮肤，由面神经支配。", "mus_hd_mast": "咀嚼肌，运动颞下颌关节，由三叉神经的下颌神经支配。",
 "mus_hd_eye": "眼球外肌及其附属结构。", "mus_hd_hyoid": "舌骨上、下肌群，参与吞咽、张口和固定舌骨。", "mus_hd_deep": "颈深肌（椎前肌），使头和颈前屈。",
 "mus_hd_visc": "舌、咽或喉的肌。", "mus_bk_sub": "枕下肌，位于项部最深层，由枕下神经支配，运动寰枕和寰枢关节。", "mus_bk_neck": "项部的背深肌。",
 "mus_bk_lumb": "腰部的背深肌。", "mus_ab_wall": "腹前外侧壁的结构。", "mus_ab_post": "腹后壁的结构。", "mus_pl_floor": "盆底和会阴的肌。",
 "fasc_ul": "上肢的筋膜、腱鞘或滑膜囊。", "fasc_ll": "下肢的筋膜、腱鞘或滑膜囊。", "fasc_head": "头颈部的筋膜。", "fasc_back": "背部的滑膜囊或筋膜。",
 "art_head": "头颈部或脑的动脉。", "art_abd": "腹部的动脉。", "art_pel": "盆部的动脉。", "art_ul": "上肢的动脉。", "art_ll": "下肢的动脉。",
 "vein_head": "头颈部的静脉或硬脑膜窦。", "vein_abd": "腹部的静脉。", "vein_pel": "盆部的静脉。", "vein_ul": "上肢的静脉。", "vein_ll": "下肢的静脉。",
 "nerve_head": "脑神经或其分支。", "nerve_abd": "腰丛的分支。", "nerve_pel": "骶丛的分支。", "nerve_ul": "臂丛发出的上肢神经或其分支。", "nerve_ll": "腰丛或骶丛发出的下肢神经或其分支。",
 "cns_cortex": "大脑皮质的脑回或脑沟。", "cns_deep": "端脑深部或间脑的结构。", "cns_stem": "脑干的结构。", "cns_cbl": "小脑的结构。", "cns_vent": "脑室系统，充满脑脊液。",
 "cns_mening": "硬脑膜形成的隔幕。", "cns_cord": "脊髓的结构。传导束的形态是按教科书位置做的示意。",
 "sense_eye": "视器（眼球及其附属器）。", "sense_ear": "前庭蜗器。", "visc_head": "头颈部的内脏结构。", "visc_abd": "腹腔脏器。", "visc_pel": "盆腔脏器或男性生殖器。",
 "lymph_head": "头颈部的淋巴结。", "lymph_abd": "腹部的淋巴结。", "lymph_pel": "盆部或腹股沟的淋巴结。", "lymph_ul": "上肢或腋窝的淋巴结。", "lymph_ll": "下肢的淋巴结。",
 "surf_head": "头颈部的体表分区或外耳结构。", "surf_abd": "腹部的体表分区。", "surf_pel": "会阴或骶部的体表分区。", "surf_ul": "上肢的体表分区。", "surf_ll": "下肢的体表分区。",
 "surf_hair": "毛发。", "surf_thx": "胸背部的体表分区。", "surf_back": "背部的体表分区。",
}


def zh_of(en):
    return ZH.get(en) or ZH.get(en.strip()) or body_zh1.pattern(en) or ZH.get("(" + en + ")")


SEGMENT = re.compile(r"\((M\d)(?:[- ]segment)?\)")


def unwrap(s):
    return s[1:-1].strip() if s[:1] == "(" and s[-1:] == ")" and "(" not in s[1:-1] and ")" not in s[1:-1] else s


def coarse(g):
    m = re.match(r"^mus_(ul|ll|hd|bk|ab|pl)_", g)
    if m:
        return "mus_" + {"ul": "ul", "ll": "ll", "hd": "head", "bk": "back", "ab": "abd", "pl": "pel"}[m.group(1)]
    if g.startswith("cns_"):
        return "cns"
    if g.startswith("sense_"):
        return "sense"
    if g.startswith("lymph_"):
        return "lymph"
    return g


def mus_text(m):
    o, i, a, n = m[:4]
    ins = i if i.startswith(("经", "借", "随", "腱", "中间腱", "绕", "环绕")) else "止于" + i     # "经跟腱止于跟骨结节" already says where it ends
    t = f"起自{o}，{ins}。作用：{a}。"
    return t + ("" if n == "—" else f"由{n}支配。")


def build_meta(D, desc_extra, keys=None):
    import desc_body2, desc_body3, body_muscles
    bp = pickle.load(open(D + "body_parts.pkl", "rb"))
    MUS = body_muscles.MUS
    att, stat = verify_attachments(D, keys, bp, MUS) if keys else ({}, {})
    print("  attachments checked against the textbook:", stat)
    meta, miss, nodesc = {}, [], []
    for p in bp:
        if p["sys"] == "att":
            if p["id"] not in att:
                continue
            kind, changed, tok, m = att[p["id"]]
            mz = zh_of(p["en"]) or zh_of(p["en"] + " muscle")
            if not mz:
                miss.append(p["en"]); mz = p["en"]
            zh = mz + ("起点" if kind == "o" else "止点")
            en = ("Origin" if kind == "o" else "Insertion") + " of " + p["en"].lower()
            if m:
                d = f"{mz}的{'起点' if kind == 'o' else '止点'}：{m[0] if kind == 'o' else m[1]}。"
            else:
                d = "肌的起点：多数情况下是肌收缩时相对固定的一端。" if kind == "o" else "肌的止点：多数情况下是肌收缩时移动的一端。"
            if changed:
                d += f"原始数据把它标为{'止点' if kind == 'o' else '起点'}，这里按它所在的骨和教科书的起止改了过来。"
            d += "红色为起点，蓝色为止点。"
            meta[p["id"]] = dict(zh=f"{zh}（{SIDE[p['side']]}）", en=f"{en}, {SIDE_EN[p['side']]}", d=d, att=kind)
            continue
        z = zh_of(p["en"])
        if not z:
            miss.append(p["en"]); z = p["en"]
        zh = z + (f"（{SIDE[p['side']]}）" if p["side"] else "")
        en = SEGMENT.sub(r"(\1 segment)", unwrap(p["en"].strip())).rstrip(".").replace("*", "").replace("'", "") + (f", {SIDE_EN[p['side']]}" if p["side"] else "")
        e = p["en"]
        d = (desc_extra.get(e) or (mus_text(MUS[e]) if e in MUS and p["group"].startswith("mus_") else None) or desc_body2.D2.get(e) or desc_body3.D3.get(e)
             or desc_body2.family(e, p["group"]) or EXTRA.get(e))
        if not d:
            nodesc.append(e); d = DG.get(p["group"], "")
        meta[p["id"]] = dict(zh=zh, en=en, d=d)
    if nodesc:
        print("  without own description:", len(set(nodesc)), sorted(set(nodesc))[:80])
    return meta, miss, bp


EXTRA = {
 "Choroid plexus": "由软脑膜血管丛和室管膜上皮突入脑室形成，产生脑脊液，主要位于侧脑室中央部、下角和第三、四脑室顶。",
 "Septum pellucidum": "位于胼胝体与穹窿之间的薄板，分隔左、右侧脑室前角。", "Third ventricle": "位于两侧背侧丘脑和下丘脑之间的窄隙，经室间孔通侧脑室，向后下经中脑水管通第四脑室。",
 "Hairs of head": "头发。", "Hairs of eyebrow": "眉毛。", "Eyelashes": "睫毛，睫毛根部的皮脂腺发炎即麦粒肿。", "Pubic hairs": "阴毛。",
 "Nail plate": "指甲，由角化的上皮构成，甲床血管丰富，甲根部的甲母质是指甲的生长点。", "Nail plate (foot)": "趾甲。拇趾甲两侧缘嵌入甲沟时形成嵌甲。",
 "Cubital fossa": "肘前区的三角形凹陷，上界为肱骨内、外上髁连线，内侧界为旋前圆肌，外侧界为肱桡肌。内有肱二头肌腱、肱动脉及其分支和正中神经（由外向内）；浅面有肘正中静脉。",
 "Femoral triangle": "由腹股沟韧带、缝匠肌内侧缘和长收肌内侧缘围成，内有股神经、股动脉、股静脉和股管（由外向内），是股动脉触诊和股静脉穿刺的部位。",
 "Popliteal fossa": "膝后区的菱形凹陷，上外侧界为股二头肌，上内侧界为半腱肌、半膜肌，下界为腓肠肌两头。内有胫神经、腘静脉、腘动脉（由浅入深）和腓总神经。",
 "Submandibular triangle": "由二腹肌前、后腹和下颌骨下缘围成，内有下颌下腺、面动脉、面静脉和舌下神经。", "Submental triangle": "由两侧二腹肌前腹和舌骨体围成，内有颏下淋巴结。",
 "Muscular triangle": "由颈前正中线、胸锁乳突肌前缘和肩胛舌骨肌上腹围成，内有舌骨下肌群、甲状腺和气管颈部。", "Inguinal region": "腹前外侧壁下部的三角形区域，内有腹股沟管，是疝的好发部位。",
 "Epigastric region": "腹部九分区的上中区，深部有肝左叶、胃和胰。", "Umbilical region": "腹部九分区的正中区，深部有横结肠、小肠和腹主动脉。", "Hypogastric region": "腹部九分区的下中区（耻区），深部有膀胱（充盈时）和小肠。",
 "Lateral region of abdomen": "腹部九分区两侧中部的腰区，深部有升结肠或降结肠和肾的下部。", "Lumbar region": "腰部后面的区域，深部有竖脊肌、腰方肌和肾。",
 "Gluteal region": "髂嵴与臀沟之间的区域，臀部肌内注射在外上 1/4 进行。", "Deltoid region": "三角肌所在的区域，是上臂肌内注射的部位（肩峰下 2–3 横指）。",
 "Anatomical snuffbox": "鼻烟窝。", "Palm": "手掌，中央凹陷为掌心，桡侧隆起为鱼际，尺侧隆起为小鱼际。", "Sole": "足底，皮肤厚，有致密的皮下脂肪垫。", "Dorsum of foot": "足背，皮肤薄，浅静脉和足背动脉位置表浅。",
 "Dorsum of hand": "手背，皮肤薄而松弛，浅静脉网明显，是静脉输液的常用部位。", "Helix": "耳廓的游离缘。", "Antihelix": "耳轮前方与其平行的弧形隆起。", "Tragus": "外耳门前方的小突起。", "Lobule of auricle": "耳廓下部无软骨的部分（耳垂），是采血的部位。",
 "Concha of auricle": "对耳轮前方的深凹，分为上部的耳甲艇和下部的耳甲腔。", "Cavity of concha": "耳甲的下部，通外耳门。", "Cymba conchae": "耳甲的上部。", "Scapha": "耳轮与对耳轮之间的狭长凹陷。",
 "Triangular fossa": "对耳轮上、下脚之间的三角形凹陷。", "Crura of antihelix": "对耳轮上端分出的上、下两脚。", "Intertragic incisure": "耳屏与对耳屏之间的切迹。", "Anterior notch of auricle": "耳屏上方与耳轮脚之间的切迹。",
 "Posterior auricular groove": "耳廓后面与颅侧壁之间的沟。", "Labial commissure": "上、下唇在口裂两端的结合处（口角）。", "Medial malleolus": "内踝。", "Lateral malleolus": "外踝。",
}


SUBG = {}


# source parts left out of the page: drawn along the wrong course (checked against neighbouring structures)
DROP = {"b_lesser_omentum", "b_mesocolon", 
    # labelled "anterior inferior pancreaticoduodenal artery" but it runs with the right gastro-omental vein along the greater
    # curvature and never reaches the head of the pancreas; replaced by schematic arcades and gastro-omental arteries
    "b_anterior_inferior_pancreaticoduodenal_artery",
    # ligament attachment area that reaches the first metatarsal and medial cuneiform, where the long plantar ligament does not attach
    "a_long_plantar_ligament_o_r", "a_long_plantar_ligament_o_l",
}


def load_manifests(D, keys):
    BOX, GRP, CH = {}, {}, {}
    for key in keys:
        m = json.load(open(D + key + ".manifest.json"))
        buf = open(D + key + ".bin", "rb").read()
        for p in m["parts"]:
            if p["id"] in DROP:
                continue
            q = np.frombuffer(buf, dtype="<u2", count=p["nv"] * 3, offset=p["vo"]).reshape(-1, 3).astype(float)
            V = q / 65535 * m["ext"] + np.array(m["min"])
            BOX[p["id"]] = (V.min(0), V.max(0))
            CH[p["id"]] = key
            SUBG[p["id"]] = p["group"]
            GRP.setdefault(p["group"], []).append(p["id"])
            cg = coarse(p["group"])
            if cg != p["group"]:
                GRP.setdefault(cg, []).append(p["id"])
        for q in m.get("pins", []):
            CH[q["id"]] = key
    SUB = {"aorta": "great", "pa": "great", "pvein": "great", "cava": "great", "pa2": "pvs", "pv2": "pvs", "cart": "air"}
    for g, ids in list(GRP.items()):
        if g in SUB:
            GRP.setdefault(SUB[g], []).extend(ids)
    return BOX, GRP, CH


def expand(key, GRP, BOX):
    """key -> list of part ids (a group, a group restricted to one side with @r/@l, or one id)"""
    side = None
    if "@" in key:
        key, side = key.split("@")
    ids = GRP.get(key) or ([key] if key in BOX else [])
    if side:
        ids = [i for i in ids if i.endswith("_" + side)]
    return ids


def frame(keys, GRP, BOX, cam=None, k=1.0):
    ids = []
    for kk in keys:
        ids += expand(kk, GRP, BOX)
    if not ids:
        return None, None
    lo = np.min([BOX[i][0] for i in ids], 0)
    hi = np.max([BOX[i][1] for i in ids], 0)
    ctr = (lo + hi) / 2
    if cam is None:      # chest steps: the formula they were tuned with
        r = float(np.linalg.norm(hi - lo) / 2)
        return [round(float(x), 1) for x in ctr], round(r / math.sin(math.radians(16)) * 0.82 * k)
    # fit the box's projection: vertical fov 32 degrees, stage aspect about 0.95
    d = np.array(cam, float); d /= np.linalg.norm(d)
    up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([0, 0, -1.0])
    right = np.cross(up, d); right /= np.linalg.norm(right); up2 = np.cross(d, right)
    C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - ctr
    hr, hu, hd = np.abs(C @ right).max(), np.abs(C @ up2).max(), np.abs(C @ d).max()
    t = math.tan(math.radians(16))
    dist = max(hu / t, hr / (t * 0.95)) * 1.08 + hd
    return [round(float(x), 1) for x in ctr], round(dist * max(1.0, k))


def process_steps(steps, GRP, BOX, CH, META, PINIDS):
    out, warn = [], []
    for s in steps:
        s = dict(s)
        st = {}
        for k, v in s.get("states", {}).items():
            if "@" in k:
                for i in expand(k, GRP, BOX):
                    st[i] = v
            elif k in GRP or k in BOX:
                st[k] = v
            else:
                warn.append((s["id"], "state", k))
        s["states"] = st
        labs = []
        for l in s.get("labels", []):
            if (l in BOX or l in PINIDS) and l in META:
                labs.append(l)
            else:
                warn.append((s["id"], "label", l))
        s["labels"] = labs
        chunks = set()
        for k, v in st.items():
            if v == "h":
                continue
            for i in expand(k, GRP, BOX):
                chunks.add(CH[i])
        for l in labs:
            if l in CH:
                chunks.add(CH[l])
        s["chunks"] = sorted(chunks, key=lambda c: (c != "b0", c))
        if s.get("region") != "thorax":
            skel = lambda g: g.startswith(("bone_", "joint_")) or g in ("chest", "teeth", "lig")
            shown = [k for k, v in st.items() if v == "s"]
            def gof(k):
                if k in GRP: return k
                return coarse(SUBG.get(k, "")) if k in SUBG else ""
            if any(not skel(gof(k)) for k in shown):
                s["quiet"] = ["bone_head", "bone_abd", "bone_pel", "bone_ul", "bone_ll", "chest", "teeth", "joint_head", "joint_abd", "joint_pel", "joint_ul", "joint_ll", "lig"]
            if s["id"] != "body_lymph":
                s["quiet"] = s.get("quiet", []) + ["lymph"]
        cl = s.get("clip")
        if cl and cl.get("of"):
            lo, hi = BOX[cl["of"]]
            ax = {"x": 0, "y": 1, "z": 2}[cl["axis"]]
            s["clip"] = {"axis": cl["axis"], "at": round(float(lo[ax] + cl["frac"] * (hi[ax] - lo[ax])), 1), "flip": cl.get("flip", False)}
        if s.get("frame"):
            if s.get("region") == "thorax":
                t, d = frame(s["frame"], GRP, BOX, None, s.get("frame_k", 1.0))
            else:
                t, d = frame(s["frame"], GRP, BOX, s.get("cam", [0, 0, 1]), s.get("frame_k", 1.0))
            if t:
                s["target"], s["dist"] = t, d
            s.pop("frame", None); s.pop("frame_k", None)
        out.append(s)
    return out, warn


# ---------------------------------------------------------------- muscle attachments checked against the textbook
def bone_token(pid):
    s = pid.lower()
    rules = [("humerus", "humerus"), ("radius", "radius"), ("ulna", "ulna"), ("femur", "femur"), ("tibia", "tibia"), ("fibula", "fibula"), ("hip_bone", "hip"),
             ("sacrum", "sacrum"), ("coccyx", "coccyx"), ("calcaneus", "calcaneus"), ("talus", "talus"), ("navicular", "navicular"), ("cuboid", "cuboid"),
             ("cuneiform", "cuneiform"), ("metatarsal", "metatarsal"), ("of_foot", "toe"), ("sesamoid", "toe"), ("metacarpal", "metacarpal"), ("of_hand", "finger"),
             ("capitate", "carpal"), ("hamate", "carpal"), ("lunate", "carpal"), ("pisiform", "carpal"), ("scaphoid", "carpal"), ("trapezi", "carpal"), ("triquetrum", "carpal"),
             ("mandible", "mandible"), ("maxilla", "maxilla"), ("temporal_bone", "temporal"), ("occipital_bone", "occipital"), ("sphenoid", "sphenoid"), ("zygomatic", "zygomatic"),
             ("frontal_bone", "frontal"), ("nasal_bone", "nasal"), ("hyoid", "hyoid"), ("parietal", "parietal"), ("palatine", "palatine"), ("atlas", "cervical"), ("axis_c2", "cervical"),
             ("vertebra_c", "cervical"), ("vertebra_l", "lumbar"), ("patella", "patella")]
    for k, v in rules:
        if k in s:
            return v
    if re.match(r"^scap_", pid): return "scapula"
    if re.match(r"^clav_", pid): return "clavicle"
    if re.match(r"^t\d+$", pid): return "thoracic"
    if pid == "c7": return "cervical"
    if pid == "l1": return "lumbar"
    if re.match(r"^(rib|cc)\d+_", pid): return "rib"
    if pid in ("sternum", "manub", "xiph"): return "sternum"
    return None


def load_vertices(D, keys, want):
    out = {}
    for key in keys:
        m = json.load(open(D + key + ".manifest.json"))
        buf = open(D + key + ".bin", "rb").read()
        for p in m["parts"]:
            if want(p):
                q = np.frombuffer(buf, dtype="<u2", count=p["nv"] * 3, offset=p["vo"]).reshape(-1, 3).astype(float)
                out[p["id"]] = q / 65535 * m["ext"] + np.array(m["min"])
    return out


ADJ = {frozenset(x) for x in [("metatarsal", "toe"), ("metacarpal", "finger"), ("femur", "fibula"), ("femur", "tibia"), ("femur", "patella"), ("humerus", "ulna"),
                               ("humerus", "radius"), ("carpal", "metacarpal"), ("cuneiform", "metatarsal"), ("radius", "ulna"), ("tibia", "fibula"), ("calcaneus", "cuboid")]}


def verify_attachments(D, keys, bp, MUS):
    from scipy.spatial import cKDTree
    bones = load_vertices(D, keys, lambda p: p["group"] in ("chest", "teeth") or p["group"].startswith("bone_"))
    atts = load_vertices(D, keys, lambda p: p["group"].startswith("att_"))
    ids, pts = [], []
    for k, V in bones.items():
        V = V[:: max(1, len(V) // 1500)]
        ids += [k] * len(V); pts.append(V)
    kd = cKDTree(np.vstack(pts)); ids = np.array(ids)
    res, stat = {}, {"checked": 0, "changed": 0, "unknown": 0}
    for p in bp:
        if p["sys"] != "att" or p["id"] not in atts:
            continue
        V = atts[p["id"]]
        d, j = kd.query(V[:: max(1, len(V) // 60)])
        near = [bone_token(x) for x in ids[j]]
        near = [x for x in near if x]
        tok = max(set(near), key=near.count) if near else None
        src = "o" if p.get("kind", "o") == "o" else "i"
        m = MUS.get(p["en"]) or MUS.get("(" + p["en"] + ")") or MUS.get(p["en"] + " muscle")
        kind, changed = src, False
        share = near.count(tok) / len(near) if near else 0
        if m and tok and share >= 0.75:
            ob, ib = set(m[4]), set(m[5])
            if tok in ob and tok not in ib: kind = "o"
            elif tok in ib and tok not in ob: kind = "i"
            # a piece next to a joint can lie closer to the neighbouring bone: then keep the source tag
            other = ib if src == "i" else ob
            if kind != src and any(frozenset((tok, x)) in ADJ for x in other):
                kind = src
            changed = kind != src
            stat["checked"] += 1; stat["changed"] += changed
        else:
            stat["unknown"] += 1
        res[p["id"]] = (kind, changed, tok, m)
    return res, stat
