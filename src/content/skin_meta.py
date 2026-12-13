# Names, descriptions and colours of the dermatome and cutaneous-territory overlays (b_skin chunk).
import colorsys

DERM_NOTE = ("皮节是一个脊髓节段的后根纤维分布的皮肤带。相邻皮节有相当大的重叠，单根后根损伤时感觉减退区比图上的范围小；"
             "各家图谱（Foerster、Keegan–Garrett）的边界也不完全一致。这里按 Keegan–Garrett 图和 ASIA 关键感觉点，从骨性标志推算画出，是示意范围。")
KEY = {
    "C2": "枕骨粗隆外侧至少 1 cm（或耳下 3 cm）", "C3": "锁骨上窝，锁骨中线上", "C4": "肩锁关节顶部", "C5": "肘前窝外侧，肘横纹稍上方",
    "C6": "拇指近节背面", "C7": "中指近节背面", "C8": "小指近节背面", "T1": "肘前窝内侧，肱骨内上髁稍上方", "T2": "腋窝顶部",
    "T3": "锁骨中线第 3 肋间", "T4": "锁骨中线第 4 肋间（乳头平面）", "T5": "锁骨中线第 5 肋间", "T6": "锁骨中线剑突平面", "T7": "T6 与 T8 之间",
    "T8": "T6 与 T10 之间", "T9": "T8 与 T10 之间", "T10": "锁骨中线脐平面", "T11": "T10 与 T12 之间", "T12": "腹股沟韧带中点",
    "L1": "T12 与 L2 关键点之间", "L2": "大腿前面中部", "L3": "股骨内侧髁", "L4": "内踝", "L5": "足背第 3 跖趾关节", "S1": "足跟外侧",
    "S2": "腘窝中点", "S3": "坐骨结节或臀沟", "S45": "肛门周围 1 cm 以内",
}
AREA = {
    "V1": "额部、头顶前部、上睑、鼻背和鼻尖的皮肤", "V2": "下睑、颊上部、颧部、上唇、鼻翼和鼻侧的皮肤", "V3": "下唇、颏部、颊下部、颞部和耳廓前上部的皮肤（下颌角除外）",
    "C2": "枕部头皮、耳廓后下部和下颌角附近的皮肤", "C3": "颈部上部（前面和后面）", "C4": "颈部下部、肩上部和锁骨下方到第 2 肋的胸前上部",
    "C5": "肩外侧（三角肌区）和臂外侧", "C6": "前臂外侧（桡侧）、拇指和示指", "C7": "中指，以及前臂背面和手背中间的窄带", "C8": "环指、小指、手尺侧和前臂下部内侧",
    "T1": "前臂上部内侧和肘内侧", "T2": "臂内侧上部和腋窝，胸前从第 2 肋向下", "T3": "第 3 肋间平面的胸壁", "T4": "乳头平面的胸壁", "T5": "乳头与剑突之间",
    "T6": "剑突平面", "T7": "上腹部（剑突下方）", "T8": "上腹部（肋弓平面）", "T9": "脐上方", "T10": "脐平面", "T11": "脐与腹股沟之间", "T12": "腹股沟韧带上方和髂嵴附近",
    "L1": "腹股沟区、阴囊前部、大腿上部前内侧和臀部最上部", "L2": "大腿前面中上部（自外上斜向内下）和臀上部", "L3": "大腿前面下部、膝前内侧和臀外侧",
    "L4": "小腿内侧、内踝、足内侧缘和拇趾内侧", "L5": "小腿外侧、足背、第 1–4 趾背面和足底内侧", "S1": "足外侧缘、小趾、足底外侧、足跟和小腿后面下部外侧",
    "S2": "大腿后面中间带和小腿后面上部（腘窝）、阴茎", "S3": "臀部内下部、阴囊后部和会阴", "S45": "肛门周围的同心环形区",
}
CLIN = {
    "V1": "带状疱疹好发于眼神经分布区，鼻尖出现疱疹（Hutchinson 征）提示可能累及眼。", "C5": "C4–C5 椎间盘突出压迫 C5 神经根时肩外侧感觉减退、三角肌无力。",
    "C6": "C5–C6 椎间盘突出（颈椎最常见）压迫 C6 神经根：拇指和前臂外侧麻木，肱二头肌反射减弱。",
    "C7": "C6–C7 椎间盘突出压迫 C7 神经根：中指麻木，肱三头肌反射减弱。", "C8": "C8 神经根受压：环、小指麻木，手内在肌无力。",
    "T4": "乳头平面是判断胸段脊髓损伤平面的常用标志。", "T10": "脐平面；牵涉痛：阑尾炎早期脐周痛即 T10 牵涉。",
    "L4": "L3–L4 椎间盘突出压迫 L4 神经根：小腿内侧麻木，膝反射减弱。", "L5": "L4–L5 椎间盘突出压迫 L5 神经根：足背和拇趾背麻木，伸拇无力。",
    "S1": "L5–S1 椎间盘突出压迫 S1 神经根：足外侧和足底麻木，踝反射减弱。", "S45": "马尾综合征时出现鞍区（S3–S5）感觉丧失。",
    "T1": "肺尖肿瘤（Pancoast 瘤）侵犯 T1 时出现前臂内侧疼痛。",
}
ORDER = ["V1", "V2", "V3", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12",
         "L1", "L2", "L3", "L4", "L5", "S1", "S2", "S3", "S45"]


def golden(i, light=(0.46, 0.56), sat=0.72, h0=0.02):
    h = (h0 + i * 0.618034) % 1
    r, g, b = colorsys.hls_to_rgb(h, light[i % 2], sat)
    return int(r * 255) << 16 | int(g * 255) << 8 | int(b * 255)


def derm_col(code):
    return golden(ORDER.index(code))


def derm_name(code):
    if code.startswith("V"): return {"V1": "三叉神经眼神经（V1）分布区", "V2": "三叉神经上颌神经（V2）分布区", "V3": "三叉神经下颌神经（V3）分布区"}[code]
    return ("S4–S5" if code == "S45" else code) + " 皮节"


def derm_text(code):
    if code.startswith("V"):
        return (f"{AREA[code]}。面部和头前部的感觉由三叉神经三支分布，不属于脊神经皮节；它和 C2 皮节在头顶以两耳连线为界。"
                + (CLIN.get(code, "")) + "这里按骨性和体表标志推算画出，边界是示意的。")
    t = f"{AREA[code]}。" + (f"ASIA 关键感觉点：{KEY[code]}。" if code in KEY else "") + CLIN.get(code, "")
    return t + DERM_NOTE


# cutaneous territories: code -> (name, english, text, colour)
CUT = {
    "oph": ("眼神经分支分布区", "Ophthalmic nerve territory", "眶上神经和滑车上神经分布于额部和头顶前部，睑支到上睑，鼻睫神经的分支（筛前神经鼻外支）到鼻背和鼻尖。", 0xd36f8f),
    "max": ("上颌神经分支分布区", "Maxillary nerve territory", "眶下神经分布于下睑、鼻侧、颊上部和上唇；颧面神经和颧颞神经分布于颧部和颞前部的小块皮肤。", 0xe0a35a),
    "atemp": ("耳颞神经分布区", "Auriculotemporal nerve territory", "下颌神经后干的分支，伴颞浅动脉上行，分布于耳廓前上部、外耳道、鼓膜外面和颞区皮肤；其中的副交感纤维（来自耳神经节）到腮腺。", 0x8fb85a),
    "buc": ("颊神经分布区", "Buccal nerve territory", "下颌神经前干唯一的感觉支，分布于颊部皮肤和颊黏膜。不要和支配颊肌的面神经颊支混淆。", 0x5aa6a0),
    "ment": ("颏神经分布区", "Mental nerve territory", "下牙槽神经出颏孔后的终支，分布于颏部和下唇的皮肤及黏膜。", 0x6f87d1),
    "gocc": ("枕大神经分布区", "Greater occipital nerve territory", "第 2 颈神经后支的内侧支，穿斜方肌腱后伴枕动脉上行，分布于枕部至头顶的头皮。枕大神经痛的压痛点在枕外隆凸外侧约 2.5 cm。", 0xa77fd1),
    "locc": ("枕小神经分布区", "Lesser occipital nerve territory", "颈丛皮支（C2），沿胸锁乳突肌后缘上行，分布于耳后和枕部外侧的皮肤。", 0xc38fc9),
    "gaur": ("耳大神经分布区", "Great auricular nerve territory", "颈丛最大的皮支（C2、C3），在胸锁乳突肌表面上行，分布于耳廓后面和下部、腮腺表面和下颌角附近的皮肤。", 0xd88f7a),
    "tcerv": ("颈横神经分布区", "Transverse cervical nerve territory", "颈丛皮支（C2、C3），绕胸锁乳突肌后缘中点向前，分布于颈前区皮肤。", 0x7fc0b5),
    "supcl": ("锁骨上神经分布区", "Supraclavicular nerves territory", "颈丛皮支（C3、C4），分内侧、中间、外侧三组越过锁骨，分布于颈下部、胸上部（到第 2 肋）和肩部的皮肤。", 0x9fc96a),
    "cdors": ("颈神经后支分布区", "Dorsal rami of cervical nerves territory", "第 3–5 颈神经后支的皮支分布于项部皮肤。", 0xb7a8d9),
    "thor_post": ("胸神经后支分布区", "Dorsal rami of thoracic nerves territory", "胸神经后支的皮支分布于背部脊柱两侧的皮肤，呈节段性。", 0xc9b07a),
    "ic_lat": ("肋间神经外侧皮支分布区", "Lateral cutaneous branches of intercostal nerves territory", "肋间神经在腋中线附近发出外侧皮支，分布于胸、腹侧壁的皮肤（第 2 肋间神经的外侧皮支即肋间臂神经，到臂内侧）。", 0xe2b48a),
    "ic_ant": ("肋间神经前皮支分布区", "Anterior cutaneous branches of intercostal nerves territory", "肋间神经的终支，在胸骨旁或腹直肌鞘前面穿出，分布于胸、腹前壁中间部的皮肤。", 0xe8c99a),
    "ilhy": ("髂腹下神经和髂腹股沟神经前皮支分布区", "Iliohypogastric and ilioinguinal nerves territory", "髂腹下神经前皮支（T12、L1）在腹股沟管浅环上方穿出，分布于耻骨上方皮肤；髂腹股沟神经（L1）出浅环，分布于腹股沟区和阴囊前部。", 0xd9a2b5),
    "ilhy_lat": ("髂腹下神经外侧皮支分布区", "Lateral cutaneous branch of iliohypogastric nerve territory", "越过髂嵴，分布于臀外侧上部的皮肤。", 0xc58fa8),
    "lumb_post": ("腰神经后支分布区", "Dorsal rami of lumbar nerves territory", "腰神经后支的皮支分布于腰部皮肤，第 1–3 腰神经后支外侧支越过髂嵴下行即臀上皮神经。", 0xb59f6a),
    "sclun": ("臀上皮神经分布区", "Superior clunial nerves territory", "第 1–3 腰神经后支的外侧支，越过髂嵴到臀上部。在髂嵴处受卡压可引起腰臀部疼痛（臀上皮神经卡压综合征）。", 0x9c8ed0),
    "mclun": ("臀中皮神经分布区", "Middle clunial nerves territory", "第 1–3 骶神经后支，分布于骶部和臀内侧的皮肤。", 0x7fa3d6),
    "iclun": ("臀下皮神经分布区", "Inferior clunial nerves territory", "股后皮神经的分支，绕臀大肌下缘上行，分布于臀下部的皮肤。", 0x6fb6c9),
    "anal": ("肛神经分布区", "Inferior anal nerve territory", "阴部神经的分支，分布于肛门周围的皮肤（并支配肛门外括约肌）。", 0xd17a7a),
    "perin": ("会阴神经分布区", "Perineal nerve territory", "阴部神经的分支，其浅支（阴囊后神经）分布于会阴和阴囊后部的皮肤。", 0xd9a07a),
    "dpen": ("阴茎背神经分布区", "Dorsal nerve of penis territory", "阴部神经的终支，沿阴茎背面走行，分布于阴茎的皮肤和龟头。", 0xc98f6a),
    "ilin": ("髂腹股沟神经分布区", "Ilioinguinal nerve territory", "髂腹股沟神经（L1）出腹股沟管浅环，分布于股上部内侧、阴茎根部和阴囊前部的皮肤。疝修补术中可能损伤。", 0xdb9fc0),
    "axil": ("臂外侧上皮神经（腋神经）分布区", "Superior lateral cutaneous nerve of arm territory (axillary nerve)", "腋神经的皮支，绕三角肌后缘浅出，分布于三角肌下半部表面的皮肤（“徽章区”）。肱骨外科颈骨折或肩关节脱位损伤腋神经时，此区感觉减退。", 0x6aa7d9),
    "lbc_low": ("臂外侧下皮神经（桡神经）分布区", "Inferior lateral cutaneous nerve of arm territory (radial nerve)", "桡神经在臂部发出的皮支，分布于臂外侧下部的皮肤。", 0x8fc06a),
    "pbc": ("臂后皮神经（桡神经）分布区", "Posterior cutaneous nerve of arm territory (radial nerve)", "桡神经在腋窝发出的皮支，分布于臂后面的皮肤。", 0x7fb38a),
    "mbc": ("臂内侧皮神经分布区", "Medial cutaneous nerve of arm territory", "臂丛内侧束的分支（C8、T1），分布于臂内侧下部的皮肤。", 0xd0a6c9),
    "icb": ("肋间臂神经分布区", "Intercostobrachial nerve territory", "第 2 肋间神经的外侧皮支，横过腋窝到臂内侧上部。腋窝淋巴结清扫时可能损伤，引起臂内侧麻木。", 0xe2b6a0),
    "lfc": ("前臂外侧皮神经（肌皮神经）分布区", "Lateral cutaneous nerve of forearm territory", "肌皮神经穿出深筋膜后的终支，在肘窝外侧浅出，分布于前臂外侧（桡侧）的皮肤。", 0x5fb3a8),
    "mfc": ("前臂内侧皮神经分布区", "Medial cutaneous nerve of forearm territory", "臂丛内侧束的分支（C8、T1），伴贵要静脉，分布于前臂内侧（尺侧）的皮肤。", 0xc7a0d8),
    "pfc": ("前臂后皮神经（桡神经）分布区", "Posterior cutaneous nerve of forearm territory", "桡神经在臂部发出的皮支，分布于前臂后面中间部的皮肤。", 0x9fca7a),
    "sradial": ("桡神经浅支分布区", "Superficial branch of radial nerve territory", "分布于手背桡侧半和桡侧两个半手指近节背面的皮肤；虎口背面是桡神经的单一分布区，检查桡神经感觉就在这里。", 0x7fca5f),
    "median": ("正中神经分布区（手）", "Median nerve territory (hand)", "掌心桡侧 2/3、桡侧三个半手指的掌面，以及这几指中、远节的背面。示指远节掌面是正中神经的单一分布区。腕管综合征时此区麻木。", 0xe0b84f),
    "ulnar": ("尺神经分布区（手）", "Ulnar nerve territory (hand)", "手掌和手背的尺侧部分及尺侧一个半手指。小指远节掌面是尺神经的单一分布区。", 0x5f9fe0),
    "lfcn": ("股外侧皮神经分布区", "Lateral femoral cutaneous nerve territory", "腰丛分支（L2、L3），在髂前上棘内侧经腹股沟韧带深面入股部，分布于大腿外侧的皮肤。在此受卡压引起股外侧皮神经炎（感觉异常性股痛）。", 0x8fa8d9),
    "gfem": ("生殖股神经股支分布区", "Femoral branch of genitofemoral nerve territory", "随股动脉经腹股沟韧带深面，分布于股三角上部的皮肤；提睾反射的传入支即来自此神经。", 0xd9b48a),
    "femac": ("股神经前皮支分布区", "Anterior cutaneous branches of femoral nerve territory", "股神经的皮支，分布于大腿前面和内侧的皮肤直到膝。", 0xa9d17a),
    "obt": ("闭孔神经皮支分布区", "Cutaneous branch of obturator nerve territory", "闭孔神经前支的皮支，分布于大腿内侧中部的皮肤，范围个体差异大。", 0xd9a9c9),
    "pfcn": ("股后皮神经分布区", "Posterior femoral cutaneous nerve territory", "骶丛分支（S1–S3），在臀大肌深面下行，分布于大腿后面和腘窝的皮肤，并发出臀下皮神经和会阴支。", 0x8fd0c0),
    "saph_ip": ("隐神经髌下支分布区", "Infrapatellar branch of saphenous nerve territory", "隐神经在膝内侧发出，分布于髌骨下方的皮肤。膝关节内侧切口和关节镜入口可能损伤，引起膝前下方麻木。", 0xe0c070),
    "saph": ("隐神经分布区", "Saphenous nerve territory", "股神经最长的皮支，伴大隐静脉下行，分布于小腿内侧和足内侧缘的皮肤。大隐静脉手术时可能损伤。", 0xd9d05a),
    "lscn": ("腓肠外侧皮神经分布区", "Lateral sural cutaneous nerve territory", "腓总神经的皮支，分布于小腿外侧上部的皮肤。", 0x9fb0e0),
    "sfib": ("腓浅神经分布区", "Superficial fibular nerve territory", "在小腿外侧下 1/3 穿出深筋膜，分布于小腿外侧下部和足背大部分（第 1 趾蹼除外）的皮肤。", 0x6fc08f),
    "dfib": ("腓深神经分布区", "Deep fibular nerve territory", "只分布于第 1、2 趾相对缘（第 1 趾蹼背面）的一小块皮肤；这是检查腓深神经感觉的位置。", 0xe08f5f),
    "sural": ("腓肠神经分布区", "Sural nerve territory", "由腓肠内侧皮神经和腓神经交通支合成，伴小隐静脉经外踝后方，分布于小腿后外侧下部、足外侧缘和小趾外侧的皮肤。常作为神经移植的供体和神经活检的部位。", 0xb08fe0),
    "calc": ("跟内侧支（胫神经）分布区", "Medial calcaneal branches of tibial nerve territory", "胫神经在踝管附近发出，分布于足跟内侧和跟底的皮肤。", 0xd9bfa0),
    "mplant": ("足底内侧神经分布区", "Medial plantar nerve territory", "胫神经终支之一，分布于足底内侧 2/3 和内侧三个半趾跖面的皮肤（相当于手的正中神经）。", 0xe8a86a),
    "lplant": ("足底外侧神经分布区", "Lateral plantar nerve territory", "胫神经终支之一，分布于足底外侧 1/3 和外侧一个半趾跖面的皮肤（相当于手的尺神经）。", 0x6f9fd0),
}
CUT_NOTE = "分布区之间有重叠，个体差异也较大；这里按教科书的皮神经分布图，从骨性和体表标志推算画出，是示意范围。"


def meta_for(pid):
    import re
    m = re.match(r"(derm|cutan)_(.+)_([rl])$", pid)
    if not m: return None
    kind, code, s = m.groups()
    sz, se = ("（右）", ", right") if s == "r" else ("（左）", ", left")
    if kind == "derm":
        code = code.upper()
        en = ("Dermatome " + ("S4–S5" if code == "S45" else code)) if not code.startswith("V") else f"Trigeminal {code} territory"
        return {"zh": derm_name(code) + sz, "en": en + se, "d": derm_text(code), "col": derm_col(code)}
    zh, en, d, col = CUT[code]
    return {"zh": zh + sz, "en": en + se, "d": d + CUT_NOTE, "col": golden(list(CUT).index(code), h0=0.11)}
