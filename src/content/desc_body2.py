# Descriptions, part 2: generated text for repetitive families, and hand-written text for bones, joints, viscera, sense organs, brain and nerves
import re

ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}


def family(en, group):
    n = en
    m = re.match(r"^(Distal|Middle|Proximal) phalanx of (first|second|third|fourth|fifth) finger of (hand|foot)$", n)
    if m:
        seg, k, where = m.group(1), ORD[m.group(2)], m.group(3)
        if where == "hand":
            t = {"Proximal": "近节指骨底与掌骨头构成掌指关节，头（滑车）与中节指骨构成近侧指骨间关节。",
                 "Middle": "中节指骨位于近节与远节之间，两端分别参与近侧和远侧指骨间关节。拇指没有中节指骨。",
                 "Distal": "远节指骨末端掌面粗糙，叫远节指骨粗隆，是指腹的支架；指深屈肌腱止于其底。"}[seg]
            return f"第 {k} 指的{ {'Proximal': '近节', 'Middle': '中节', 'Distal': '远节'}[seg] }指骨。" + t + ("拇指只有近节和远节两节指骨，活动灵活，可作对掌运动。" if k == 1 else "")
        t = {"Proximal": "近节趾骨底与跖骨头构成跖趾关节。", "Middle": "中节趾骨短小，第 5 趾的中节常与远节融合。", "Distal": "远节趾骨末端有远节趾骨粗隆。"}[seg]
        return f"第 {k} 趾的{ {'Proximal': '近节', 'Middle': '中节', 'Distal': '远节'}[seg] }趾骨。" + t + ("拇趾只有两节趾骨，粗大，承受较多体重。" if k == 1 else "")
    m = re.match(r"^(First|Second|Third|Fourth|Fifth) metacarpal bone$", n)
    if m:
        k = ORD[m.group(1).lower()]
        extra = {1: "第 1 掌骨最短最粗，底与大多角骨构成鞍状关节（拇指腕掌关节），使拇指能对掌。", 2: "第 2 掌骨最长，底与小多角骨相关节，桡侧腕长伸肌止于其底。",
                 3: "第 3 掌骨底的桡背侧有茎突，桡侧腕短伸肌止于其底。", 4: "第 4 掌骨较细。", 5: "第 5 掌骨底有尺侧腕伸肌附着，颈部骨折（拳击手骨折）较常见。"}[k]
        return f"掌骨共 5 块，由桡侧向尺侧依次为第 1–5 掌骨，每块分底、体和头。{extra}"
    m = re.match(r"^(First|Second|Third|Fourth|Fifth) metatarsal bone$", n)
    if m:
        k = ORD[m.group(1).lower()]
        extra = {1: "第 1 跖骨最短最粗，头下方有两块籽骨，是足内侧纵弓的前支点。", 2: "第 2 跖骨最长，底嵌在三块楔骨之间，最稳固，行军骨折（疲劳骨折）好发于此。",
                 3: "第 3 跖骨底与外侧楔骨相关节。", 4: "第 4 跖骨底与骰骨相关节。", 5: "第 5 跖骨底外侧有第 5 跖骨粗隆，体表可摸到，腓骨短肌止于此，是足外侧缘的标志。"}[k]
        return f"跖骨共 5 块，由内侧向外侧依次为第 1–5 跖骨，每块分底、体和头。{extra}"
    m = re.match(r"^(Upper|Lower) (medial incisor|lateral incisor|canine|first premolar|second premolar|first molar tooth|second molar tooth)$", n)
    if m:
        jaw = "上颌" if m.group(1) == "Upper" else "下颌"
        t = {"medial incisor": "切牙牙冠呈凿形，切咬食物，单根。", "lateral incisor": "切牙牙冠呈凿形，切咬食物，单根。", "canine": "尖牙牙冠呈锥形，撕裂食物，单根且最长。",
             "first premolar": "前磨牙牙冠呈方圆形，有 2 个牙尖，多为单根（上颌第一前磨牙常为双根）。", "second premolar": "前磨牙牙冠呈方圆形，有 2 个牙尖，多为单根。",
             "first molar tooth": "磨牙牙冠最大，咬合面有 4–5 个牙尖，研磨食物；上颌磨牙 3 根，下颌磨牙 2 根。约 6 岁萌出，是最早萌出的恒牙。",
             "second molar tooth": "磨牙牙冠大，咬合面有 4 个牙尖，研磨食物；上颌磨牙 3 根，下颌磨牙 2 根。约 12 岁萌出。"}[m.group(2)]
        return f"{jaw}恒牙。{t}牙由牙冠、牙颈和牙根组成，由牙釉质、牙本质、牙骨质和牙髓构成。"
    m = re.match(r"^Intervertebral disc ([CL])(\d)-([CLS])(\d)$", n)
    if m:
        part = {"C": "颈段椎间盘较厚，颈椎活动度大，椎间盘突出多见于第 5、6 颈椎之间，可压迫神经根或脊髓。",
                "L": "腰段椎间盘最厚，承重最大，椎间盘突出最多见于第 4、5 腰椎和第 5 腰椎、第 1 骶椎之间，常压迫神经根引起坐骨神经痛。"}[m.group(1)]
        return "连于相邻两个椎体之间的纤维软骨盘，周围是同心环状的纤维环，中央是富有弹性的髓核。" + part
    m = re.match(r"^Nucleus pulposus ([CL])(\d)-([CLS])(\d)$", n)
    if m:
        return "椎间盘中央的胶状物质，富有弹性，承受压力时变形以缓冲震荡。纤维环后外侧较薄弱，髓核多由此突出压迫脊神经根。用切面或把椎间盘设为透明才看得见。"
    m = re.match(r"^Vertebra ([CL])(\d)$", n)
    if m:
        if m.group(1) == "C":
            return f"第 {m.group(2)} 颈椎。颈椎椎体小，横突有横突孔（第 1–6 颈椎内有椎动脉通过），棘突短而末端分叉；第 3–7 颈椎椎体上面两侧缘向上突起形成椎体钩，与上位椎体构成钩椎关节。"
        return f"第 {m.group(2)} 腰椎。腰椎椎体粗大，棘突宽而短、呈板状水平后伸，棘突间隙较宽，临床在第 3、4 或第 4、5 腰椎棘突间进行腰椎穿刺。"
    if group.startswith("lymph_"):
        return lymph(n)
    if group.startswith("fasc_"):
        if "bursa" in n.lower():
            return "滑膜囊：结缔组织形成的封闭小囊，壁薄，内含滑液，位于肌腱与骨面或皮肤与骨突之间，减少摩擦。外伤或劳损时可发生滑膜囊炎。"
        if "sheath" in n.lower():
            return "腱滑膜鞘：包在长腱外面的双层滑膜管，两层之间有少量滑液，使腱在骨面滑动时减少摩擦。劳损时可发生腱鞘炎。"
    if group.startswith("surf_"):
        return "体表分区或体表结构。体表的分区和标志用于描述深部结构的位置，以及临床检查和手术切口定位。"
    return None


def lymph(n):
    l = n.lower()
    for k, v in LYMPH.items():
        if k in l:
            return v
    return "淋巴结沿血管排列成群，收集相应区域的淋巴，是炎症和肿瘤转移时首先受累的部位。"


LYMPH = {
 "submandibular": "下颌下淋巴结位于下颌下腺附近，收集面部、鼻和口腔的淋巴，注入颈外侧深淋巴结。口腔、面部感染时常肿大。",
 "submental": "颏下淋巴结位于颏下三角内，收集下唇中部、口底和舌尖的淋巴。", "mastoid": "乳突淋巴结位于耳后、胸锁乳突肌止点表面，收集颅顶、颞区和耳廓后面的淋巴。",
 "occipital": "枕淋巴结位于枕部皮下、斜方肌起点表面，收集枕部和项部皮肤的淋巴。", "auricular": "耳前（腮腺浅）淋巴结和耳下淋巴结位于腮腺表面和耳周，收集额、颞区和耳廓的淋巴。",
 "parotid": "腮腺淋巴结位于腮腺表面或腺实质内，收集额、颞区、耳廓、外耳道和面部的淋巴。", "bucinator": "颊淋巴结位于颊肌表面，收集面部的淋巴，属面淋巴结。",
 "nasolabial": "鼻唇淋巴结位于鼻唇沟附近，属面淋巴结。", "mandibular node": "下颌淋巴结位于下颌骨表面面动脉附近，属面淋巴结。",
 "jugulodigastric": "颈内静脉二腹肌淋巴结位于二腹肌后腹下方、颈内静脉前方，收集舌后部和腭扁桃体的淋巴，扁桃体炎时常肿大，临床上叫“角淋巴结”。",
 "jugular": "颈外侧深淋巴结沿颈内静脉排列，直接或间接收集头颈部全部淋巴，其输出管汇合成颈干。",
 "superficial lateral cervical": "颈外侧浅淋巴结沿颈外静脉排列，收集枕部、耳后和腮腺淋巴结的输出淋巴。", "superficial anterior cervical": "颈前浅淋巴结沿颈前静脉排列，收集颈前部浅层的淋巴。",
 "retropharyngeal": "咽后淋巴结位于咽后壁与椎前筋膜之间，收集鼻腔后部、鼻咽和咽鼓管的淋巴；化脓时形成咽后脓肿。", "thyroid": "甲状腺淋巴结收集甲状腺的淋巴，注入颈深淋巴结。",
 "palatine tonsil": "腭扁桃体位于口咽侧壁的扁桃体窝内，属淋巴器官，是咽淋巴环的一部分，炎症时肿大。",
 "axillary": "腋淋巴结位于腋窝内，按位置分外侧、胸肌、肩胛下、中央和尖淋巴结五群，收集上肢、胸前外侧壁、乳房和肩部的淋巴；乳腺癌常首先转移到腋淋巴结。",
 "brachial": "外侧淋巴结（肱淋巴结）沿腋静脉远侧段排列，收集上肢大部分的淋巴。", "cubital": "肘淋巴结（滑车上淋巴结）位于肱骨内上髁上方、贵要静脉附近，收集手和前臂尺侧半的淋巴。",
 "supratrochlear": "滑车上淋巴结位于肱骨内上髁上方，收集手和前臂尺侧的浅淋巴。",
 "inguinal": "腹股沟淋巴结分浅、深两群。浅群位于腹股沟韧带下方和大隐静脉末段周围，收集腹前壁下部、臀部、会阴、外生殖器和下肢的浅淋巴；深群位于股静脉周围，收集下肢深淋巴和浅群输出管。",
 "lacunar": "腔隙淋巴结位于股环附近，属腹股沟深淋巴结或髂外淋巴结的末端群。", "popliteal": "腘淋巴结位于腘窝内，浅群沿小隐静脉末端，深群沿腘血管排列，收集足外侧缘和小腿后外侧的淋巴。",
 "tibial": "胫前（胫后）淋巴结是沿小腿深血管排列的小淋巴结，不恒定。", "fibular": "腓淋巴结沿腓血管排列，不恒定。",
 "gluteal": "臀上、臀下淋巴结沿同名血管排列，收集臀部深层结构的淋巴，注入髂内淋巴结。",
 "common iliac": "髂总淋巴结沿髂总血管排列，收集髂内、外淋巴结和骶淋巴结的输出淋巴，注入腰淋巴结。",
 "external iliac": "髂外淋巴结沿髂外血管排列，收集腹股沟淋巴结的输出淋巴和腹前壁下部、膀胱、前列腺等的淋巴。",
 "obturator": "闭孔淋巴结沿闭孔血管排列，属髂内淋巴结，收集膀胱、前列腺等盆腔脏器的淋巴。", "sacral": "骶淋巴结沿骶外侧和骶正中血管排列，收集盆后壁、直肠和前列腺的淋巴。",
 "vesical": "膀胱旁淋巴结（膀胱前、外侧、后淋巴结）收集膀胱的淋巴，注入髂内、髂外淋巴结。", "pararectal": "直肠旁淋巴结沿直肠上动脉排列，收集直肠的淋巴。",
 "epigastric": "腹壁下淋巴结沿腹壁下血管排列，收集腹前壁深层的淋巴。",
 "aortic": "腰淋巴结沿腹主动脉和下腔静脉排列（主动脉前、外侧、后淋巴结），收集下肢、盆部、腹后壁和成对腹腔脏器的淋巴，输出管合成腰干。",
 "caval": "腔静脉周围淋巴结（腔静脉前、外侧、后淋巴结）属腰淋巴结，收集下肢、盆部、腹后壁和右侧成对器官的淋巴。",
 "lumbar": "腰淋巴结沿腹主动脉和下腔静脉排列，输出管合成左、右腰干，注入乳糜池。", "coeliac": "腹腔淋巴结位于腹腔干周围，收集肝、胆、胰、脾、胃和十二指肠的淋巴，输出管参与合成肠干。",
 "gastric": "胃周围淋巴结沿胃的动脉排列，收集胃相应区域的淋巴，是胃癌淋巴结清扫的范围。", "gastro-omental": "胃网膜淋巴结沿胃大弯的胃网膜血管排列，收集胃大弯侧的淋巴。",
 "pyloric": "幽门淋巴结位于幽门周围（幽门上、下、后），收集幽门部和十二指肠上部的淋巴。", "pancrea": "胰周淋巴结沿胰的上、下缘和胰十二指肠血管排列，收集胰和十二指肠的淋巴。",
 "splenic": "脾淋巴结位于脾门，收集脾、胰尾和胃底的淋巴。", "cystic": "胆囊淋巴结位于胆囊颈附近，收集胆囊的淋巴。",
 "paracolic": "结肠旁淋巴结沿结肠边缘动脉排列，收集结肠壁的淋巴，输出管注入沿各结肠动脉排列的结肠淋巴结，再到肠系膜上、下淋巴结。",
 "mesenteric": "肠系膜淋巴结数量多，沿空、回肠血管排列（肠旁、中间群）并汇向肠系膜上动脉根部（中央群），收集小肠的淋巴。",
 "ileocolic": "回结肠淋巴结沿回结肠动脉排列，收集回肠末段、盲肠和阑尾的淋巴。", "appendicular": "阑尾淋巴结位于阑尾系膜内，收集阑尾的淋巴。",
 "caecal": "盲肠前、后淋巴结收集盲肠的淋巴。", "colic": "结肠淋巴结沿结肠动脉（右、中、左结肠动脉）排列，收集相应结肠的淋巴。",
 "sigmoid": "乙状结肠淋巴结沿乙状结肠动脉排列。", "diaphragmatic": "膈下淋巴结沿膈下动脉排列，收集膈和肝裸区的淋巴。",
}

D2 = {
 # ---- skull and neck bones
 "Anterior cells of ethmoid bone": "筛窦前群，开口于中鼻道。", "Middle cells of ethmoid bone": "筛窦中群，开口于中鼻道。", "Posterior cells of ethmoid bone": "筛窦后群，开口于上鼻道，与视神经管相邻，后群筛窦炎可引起视力障碍。",
 "Incus": "听小骨之一，位于锤骨和镫骨之间，分体、长脚和短脚，长脚末端的豆状突与镫骨头相关节。", "Malleus": "听小骨之一，锤骨柄附着于鼓膜内面，锤骨头与砧骨体相关节。",
 "Stapes": "最小的骨，镫骨底封闭前庭窗。镫骨底固定（耳硬化症）时出现传导性耳聋。", "Inferior nasal concha bone": "附于上颌骨鼻面和腭骨垂直板的独立骨片，下方是下鼻道，鼻泪管开口于下鼻道。",
 "Lacrimal bone": "构成眶内侧壁前部的薄骨片，与上颌骨额突共同围成泪囊窝。", "Nasal bone": "成对，构成鼻背的骨性支架，外伤时易骨折。",
 "Palatine bone": "成对，呈“L”形，水平板构成骨腭后 1/4，垂直板构成鼻腔外侧壁后部。", "Sinus of frontal bone": "位于眉弓深部的额骨内，左右各一，开口于中鼻道。",
 "Sinus of sphenoid bone": "位于蝶骨体内，开口于蝶筛隐窝，上方邻垂体，经鼻蝶入路垂体手术要经过此窦。", "Vomer": "斜方形骨片，构成鼻中隔后下部。",
 # ---- hand and foot bones
 "Capitate bone": "最大的腕骨，位于远侧列中央，与第 3 掌骨底相关节。", "Hamate bone": "远侧列最尺侧的腕骨，掌面有钩骨钩，构成腕管尺侧壁。",
 "Lunate bone": "近侧列第 2 块腕骨，形似半月；腕部过伸时易向掌侧脱位，压迫正中神经，也可发生缺血坏死（Kienböck 病）。", "Pisiform bone": "最小的腕骨，位于三角骨掌面，是尺侧腕屈肌腱内的籽骨，体表可摸到。",
 "Trapezium bone": "远侧列最桡侧的腕骨，与第 1 掌骨底构成拇指腕掌关节（鞍状关节）。", "Trapezoid bone": "远侧列第 2 块腕骨，与第 2 掌骨底相关节。",
 "Triquetrum bone": "近侧列第 3 块腕骨，掌面与豌豆骨相关节。", "Cuboid bone": "位于足外侧，跟骨前方、第 4–5 跖骨后方，下面有腓骨长肌腱沟。",
 "Medial cuneiform bone": "三块楔骨中最大的一块，与足舟骨和第 1 跖骨相关节，胫骨前肌和腓骨长肌止于此。", "Intermediate cuneiform bone": "最小的楔骨，与第 2 跖骨底相关节。",
 "Lateral cuneiform bone": "与足舟骨、骰骨和第 3 跖骨相关节。", "Sesamoid bones of foot": "位于第 1 跖骨头跖面的两块籽骨，包在拇短屈肌腱内，承受体重。",
 # ---- joints and ligaments
 "Annular ligament of radius": "环绕桡骨头的环形韧带，两端附于尺骨桡切迹前、后缘，与桡切迹共同构成容纳桡骨头的骨纤维环。幼儿桡骨头发育不全，牵拉前臂时易发生桡骨头半脱位。",
 "Articular capsule of elbow joint": "包裹肱尺、肱桡和桡尺近侧三个关节的共同关节囊，前、后壁薄弱，两侧有尺侧、桡侧副韧带加强，所以肘关节脱位多向后方。",
 "Articular capsule of radiocarpal joint": "桡腕关节（腕关节）囊松弛，周围有韧带加强。桡腕关节是椭圆关节，可作屈、伸、收、展和环转运动。",
 "Articular capsules of distal interphalangeal joints": "远侧指骨间关节的关节囊，属滑车关节，只能屈伸。", "Articular capsules of proximal interphalangeal joints": "近侧指骨间关节的关节囊，属滑车关节，只能屈伸。",
 "Articular capsules of metacarpophalangeal joints": "掌指关节的关节囊，属球窝关节（运动近似椭圆关节），可屈、伸、收、展。", "Collateral interphalangeal ligaments of hand": "加强指骨间关节两侧的侧副韧带。",
 "Collateral metacarpophalangeal ligaments": "加强掌指关节两侧的侧副韧带，屈指时紧张。", "Dorsal carpometacarpal ligaments": "加强腕掌关节背面的韧带。",
 "Dorsal intercarpal ligaments": "连结相邻腕骨背面的韧带。", "Glenoid labrum": "附着于肩胛骨关节盂周缘的纤维软骨环，加深关节窝。反复脱位可造成盂唇损伤（Bankart 损伤）。",
 "Palmar carpometacarpal ligaments": "加强腕掌关节掌面的韧带。", "Palmar interphalangeal ligaments": "指骨间关节掌侧的纤维软骨板（掌板），防止过伸。", "Radiate carpal ligament": "以头状骨为中心向周围腕骨辐射的掌侧韧带。",
 "Acetabular labrum": "附着于髋臼周缘的纤维软骨环，加深关节窝，使髋关节更稳定。", "Arcuate popliteal ligament": "加强膝关节囊后外侧部的韧带。",
 "Articular capsule of interphalangeal joint of great toe": "拇趾趾骨间关节的关节囊。", "Articular capsule of superior tibiofibular joint": "胫腓关节由胫骨外侧髁的腓关节面与腓骨头构成，活动度很小。",
 "Articular capsules of distal interphalangeal joints of foot": "远侧趾骨间关节的关节囊。", "Articular capsules of proximal interphalangeal joints of foot": "近侧趾骨间关节的关节囊。",
 "Articular capsules of metatarsophalangeal joints": "跖趾关节的关节囊，可作轻微屈、伸、收、展。", "Collateral interphalangeal ligaments of foot": "加强趾骨间关节两侧的侧副韧带。",
 "Collateral metatarsophalangeal ligaments": "加强跖趾关节两侧的侧副韧带。", "Descending part of iliofemoral ligament": "髂股韧带呈“人”字形，起自髂前下棘，下降部止于股骨转子间线下部，限制髋关节过伸，对维持直立姿势很重要。",
 "Transverse part of iliofemoral ligament": "髂股韧带的横部（上部），止于转子间线上部。", "Dorsal tarsometatarsal ligaments": "加强跗跖关节背面的韧带。",
 "Interosseous membrane of leg": "连于胫、腓骨骨间缘之间的坚韧纤维膜，有小腿肌附着，上部有胫前血管穿过。", "Ischiofemoral ligament": "位于髋关节囊后面，起自坐骨，限制髋关节内旋。",
 "Ligament of head of femur": "位于髋关节囊内，连于髋臼横韧带与股骨头凹之间，内有营养股骨头的小动脉。", "Long plantar ligament": "起自跟骨下面，止于骰骨和第 2–5 跖骨底，维持足外侧纵弓。",
 "Plantar interphalangeal ligaments": "趾骨间关节跖侧的韧带。", "Plantar metatarsophalangeal ligaments": "跖趾关节跖侧的纤维软骨板。", "Plantar tarsometatarsal ligaments": "加强跗跖关节跖面的韧带。",
 "Pubofemoral ligament": "起自耻骨上支，加强髋关节囊前下部，限制髋关节过度外展和外旋。", "Talocalcaneal interosseous ligament": "位于跗骨窦内，连结距骨和跟骨，是距下关节的重要稳定结构。",
 "Transverse acetabular ligament": "横跨髋臼切迹，与髋臼唇连续，下方有血管神经进入关节。", "Transverse ligament of knee": "连接内、外侧半月板前端的韧带。",
 "Zona orbicularis": "髋关节囊深层环绕股骨颈的环形纤维。", "Articular capsule of temporomandibular joint": "颞下颌关节囊上方附于下颌窝和关节结节周缘，下方附于下颌颈，松弛，前部较薄，张口过大时下颌头可滑到关节结节前方，形成脱位。",
 "Cricopharyngeal ligament": "连于环状软骨板与咽壁之间的韧带。", "Lateral thyrohyoid ligament": "甲状舌骨膜后缘增厚形成，连于甲状软骨上角与舌骨大角之间，内常有麦粒软骨。",
 "Median cricothyroid ligament": "环甲膜前部增厚形成，连于甲状软骨下缘与环状软骨弓上缘之间，位置表浅。急性喉阻塞时可在此紧急穿刺或切开（环甲膜切开术）。",
 "Median thyrohyoid ligament": "甲状舌骨膜中部增厚形成，连于甲状软骨上缘和舌骨之间。", "Nuchal ligament": "棘上韧带在颈部的延续，呈三角形板状，上附枕外隆凸，下续棘上韧带，是项部肌的附着处。",
 "Quadrangular membrane": "喉弹性膜的上部，连于会厌软骨侧缘和杓状软骨之间，下缘游离增厚为前庭韧带（室韧带）。", "Stylohyoid ligament": "连于颞骨茎突与舌骨小角之间的韧带，有时骨化。",
 "Anterior sacro-iliac ligament": "加强骶髂关节前面的韧带。骶髂关节是微动关节，传递躯干重量到下肢。", "Posterior sacro-iliac ligament": "加强骶髂关节后面的坚韧韧带。",
 "Frenula capsulae": "关节囊滑膜层的小皱襞。", "Interpubic disc": "连结两侧耻骨联合面的纤维软骨盘，中央常有一裂隙，女性较宽，分娩时略有分离。",
 "Obturator membrane": "封闭闭孔大部分的纤维膜，上部留有闭膜管，闭孔血管和神经由此通过；闭孔内、外肌起于其两面。",
 "Sacrococcygeal symphysis": "骶骨尖与尾骨底之间的连结。", "Sacrotuberous ligament": "连于骶、尾骨侧缘与坐骨结节之间，和骶棘韧带一起把坐骨大、小切迹围成坐骨大孔和坐骨小孔。",
 "Triradiate cartilage": "髋臼处髂骨、坐骨、耻骨三骨之间的 Y 形软骨，16 岁左右骨化融合。模型是成人，这里保留的是它的位置。",
 # ---- viscera
 "Accessory pancreatic duct": "引流胰头上部，开口于十二指肠小乳头。", "Pancreatic duct": "纵贯胰的全长，收集胰液，在胰头右缘与胆总管汇合成肝胰壶腹，开口于十二指肠大乳头。",
 "Anterior lateral segment of liver (VI)": "肝右后叶下段（Couinaud VI 段）。", "Anterior medial segment of liver (V)": "肝右前叶下段（Couinaud V 段），胆囊位于其下面。",
 "Left anterior lateral segment of liver (III)": "肝左外叶下段（Couinaud III 段）。", "Left medial segment of liver (IV)": "肝左内叶（Couinaud IV 段），相当于肝脏面的方叶。",
 "Left posterior lateral segment of liver (II)": "肝左外叶上段（Couinaud II 段）。", "Posterior lateral segment of liver (VII)": "肝右后叶上段（Couinaud VII 段）。",
 "Posterior medial segment of liver (VIII)": "肝右前叶上段（Couinaud VIII 段）。", "Posterior segment of liver (I)": "尾状叶（Couinaud I 段），位于下腔静脉前方，血供和胆汁引流较独立。",
 "Free taenia": "结肠带之一，位于横结肠下面，在升、降结肠位于前面。三条结肠带在阑尾根部会合。", "Mesocolic taenia": "结肠带之一，位于横结肠系膜附着处。", "Omental taenia": "结肠带之一，位于横结肠前面大网膜附着处。",
 "Meso-appendix": "连于阑尾和回肠末段之间的三角形腹膜皱襞，游离缘内有阑尾动脉。", "Mesocolon": "把横结肠、乙状结肠连于腹后壁的腹膜皱襞，内有结肠的血管、淋巴和神经。",
 "Renal pelvis": "由 2–3 个肾大盏汇合而成的漏斗状结构，出肾门后逐渐变细移行为输尿管。",
 "Arytenoid cartilage": "成对，呈三棱锥形，坐于环状软骨板上缘。底部向前的声带突附着声带，向外的肌突附着环杓后肌和环杓侧肌。",
 "Corniculate cartilage": "成对的小软骨，位于杓状软骨尖上方，在杓会厌襞内形成小角结节。", "Gingiva": "包绕牙颈和覆盖牙槽骨的口腔黏膜，血管丰富，坚韧而缺乏弹性。",
 "Laryngopharynx": "咽的最下部，位于喉的后方，上起会厌上缘，下至第 6 颈椎下缘续于食管。喉口两侧的梨状隐窝是异物易滞留的部位。",
 "Nasopharynx": "咽的上部，位于鼻腔后方，侧壁有咽鼓管咽口，后上壁有咽扁桃体（腺样体），咽隐窝是鼻咽癌的好发部位。", "Oropharynx": "咽的中部，介于软腭和会厌上缘之间，侧壁有腭扁桃体。",
 "Lateral process of nasal septal cartilage": "鼻外侧软骨，构成外鼻侧壁上部的支架。", "Major alar cartilage": "鼻翼大软骨，构成鼻尖和鼻翼的支架，分内侧脚和外侧脚。",
 "Mucosa of nasal cavity": "覆盖鼻腔的黏膜，分嗅区（上鼻甲及相对的鼻中隔上部）和呼吸区。鼻中隔前下部的易出血区（Little 区）血管丰富，是鼻出血的常见部位。",
 "Nasal septal cartilage": "构成鼻中隔前部的软骨，与筛骨垂直板和犁骨共同构成鼻中隔。", "Parotid duct": "自腮腺前缘发出，在颧弓下一横指处越过咬肌表面，穿颊肌开口于平对上颌第二磨牙的颊黏膜。",
 "Soft palate": "腭的后 1/3，由肌和黏膜构成，后缘中央向下突出为腭垂，两侧形成腭舌弓和腭咽弓。吞咽时上提，封闭鼻咽。", "Sublingual gland": "最小的唾液腺，位于口底舌下襞深面，导管开口于舌下襞和舌下阜。",
 "Submandibular duct": "自下颌下腺深部发出，沿口底前行，开口于舌下阜。导管结石较多见。", "Uvula of palate": "软腭后缘中央向下的突起。",
 "Corpus cavernosum of penis": "两条阴茎海绵体构成阴茎背侧的主体，勃起时充血变硬。", "Corpus spongiosum of penis": "位于阴茎海绵体腹侧，尿道贯穿其全长，前端膨大为阴茎头，后端膨大为尿道球。",
 "Ejaculatory duct": "由输精管壶腹末端与精囊排泄管汇合而成，斜穿前列腺实质，开口于尿道前列腺部的精阜。", "Glans penis": "尿道海绵体前端的膨大，尖端有尿道外口。",
 "Seminal gland": "精囊，位于膀胱底后方、输精管壶腹外侧的长椭圆形囊状器官，分泌液体参与组成精液。",
 "Urethra": "男性尿道起自膀胱的尿道内口，止于阴茎头的尿道外口，长 16–22 cm，分前列腺部、膜部和海绵体部，兼有排尿和排精功能。",
 # ---- sense organs
 "Ampulla of lacrimal canaliculus": "泪小管垂直部与水平部转折处的膨大。", "Anterior chamber of eyeball": "角膜与虹膜之间的腔隙，充满房水；其周缘的虹膜角膜角是房水回流的部位，阻塞时引起青光眼。",
 "Anterior segment of eyeball": "眼球前段，包括角膜、虹膜、睫状体、晶状体和前、后房。", "Ciliary body-curve": "睫状体位于虹膜和脉络膜之间，内有睫状肌，调节晶状体曲度，并产生房水。",
 "Iris": "位于角膜后方的圆盘形薄膜，中央是瞳孔；含瞳孔括约肌和开大肌，调节进入眼内的光线。颜色取决于色素多少。", "Lacrimal canaliculus": "起自上、下睑缘内侧端的泪点，向内侧注入泪囊。",
 "Lacrimal gland": "位于眶上壁外侧的泪腺窝内，分泌泪液，排泄管开口于结膜上穹外侧部。", "Lacrimal sac": "位于眶内侧壁前部的泪囊窝内，上端为盲端，下端移行为鼻泪管。",
 "Nasolacrimal duct": "由泪囊向下延续的膜性管道，开口于下鼻道前部，把泪液引流入鼻腔。", "Posterior segment of eyeball": "眼球后段，包括玻璃体、视网膜、脉络膜和巩膜的后部。",
 "Suspensory ligament of eyeball": "眼球下方由筋膜增厚形成的吊床样韧带，托住眼球。", "Vitreous body": "充满晶状体与视网膜之间的无色透明胶状物质，支撑视网膜，有屈光作用。",
 "Vestibule": "骨迷路的中部，内有椭圆囊和球囊，感受头部位置变化和直线变速运动；外侧壁有前庭窗（镫骨底封闭）和蜗窗。",
 # ---- brain: deep structures and brainstem
 "Adenohypophysis": "垂体前叶，分泌生长激素、催乳素、促甲状腺激素、促肾上腺皮质激素和促性腺激素等。", "Neurohypophysis": "垂体后叶，储存和释放下丘脑产生的抗利尿激素和催产素。",
 "Amygdaloid body": "位于海马旁回钩深面、侧脑室下角前端上方，属边缘系统，与情绪特别是恐惧反应有关。", "Anterior commissure": "横过终板上端的连合纤维，连接两侧嗅球和颞叶。",
 "Fornix": "由海马发出的弓形纤维束，绕背侧丘脑向前，终于乳头体，是边缘系统的重要通路（Papez 环路）。", "Globus pallidus": "豆状核内侧部，属旧纹状体，是基底核的主要输出核团。",
 "Habenula": "位于背侧丘脑后上方的小隆起，属上丘脑，是边缘系统与中脑之间的联系站。", "Hippocampal commissure": "连接两侧海马的穹窿连合。",
 "Lateral geniculate body": "后丘脑的一部分，是视觉传导通路的中继核，接受视束纤维，发出视辐射到距状沟皮质。", "Medial geniculate body": "后丘脑的一部分，是听觉传导通路的中继核，发出听辐射到颞横回。",
 "Mamillary body": "下丘脑底面的一对圆形隆起，接受穹窿纤维，参与记忆环路。", "Medial occipitotemporal gyrus (Parahippocampal*)": "海马旁回，位于侧副沟内侧，前端弯曲形成钩，属边缘叶。颅内压增高时钩可疝入小脑幕切迹。",
 "Optic chiasm": "两侧视神经在蝶鞍上方会合形成，来自鼻侧半视网膜的纤维在此交叉。垂体瘤压迫视交叉中部时出现双颞侧偏盲。", "Optic tract": "视交叉向后延续的纤维束，绕大脑脚止于外侧膝状体，一侧损伤出现双眼对侧同向偏盲。",
 "Pineal gland": "位于背侧丘脑后上方的小椭圆体，分泌褪黑素，参与调节昼夜节律；成年后常有钙化，可作为 X 线定位标志。", "Posterior commissure": "位于松果体下方、中脑水管上口背侧的连合纤维，与瞳孔对光反射通路有关。",
 "Putamen": "豆状核外侧部，与尾状核合称新纹状体，参与运动调节。", "Septal nuclei": "位于透明隔下部和胼胝体嘴下方的核团，属边缘系统。",
 "Stria medullaris thalami": "背侧丘脑内侧面与上面交界处的纤维束，终于缰三角。", "Stria terminalis": "沿尾状核内侧走行的细纤维束，连接杏仁体和下丘脑。",
 "White matter of telencephalon": "大脑半球的白质，由联络纤维、连合纤维和投射纤维（内囊）构成；在半球上部的横切面上呈半卵圆形，叫半卵圆中心。",
 "Aqueduct of midbrain": "中脑内连接第三脑室和第四脑室的细管，狭窄时引起梗阻性脑积水。", "Base of peduncle": "大脑脚腹侧部，由锥体束和皮质脑桥束等下行纤维构成。",
 "Inferior colliculus": "中脑背侧下方的一对隆起，是听觉反射中枢和听觉通路中继站。", "Superior colliculus": "中脑背侧上方的一对隆起，是视觉反射中枢。",
 "Interpeduncular fossa": "两侧大脑脚之间的凹陷，动眼神经从此出脑。", "Olive": "延髓锥体外侧的卵圆形隆起，内有下橄榄核，与小脑联系密切。",
 "Pyramid of medulla oblongata": "延髓腹侧前正中裂两侧的纵行隆起，由皮质脊髓束构成，其下端大部分纤维左右交叉形成锥体交叉。",
 "Red nucleus": "位于中脑被盖内的卵圆形核团，参与躯体运动调节，发出红核脊髓束。", "Vestibular nuclei": "位于菱形窝前庭区深面，接受前庭神经纤维，与平衡调节有关。",
 "Posterior cochlear nucleus": "蜗背侧核，接受蜗神经纤维，是听觉通路的第一级中继核。",
 # ---- cranial and limb nerves
 "Abducens nerve (VI)": "从延髓脑桥沟出脑，在颅底走行较长，经海绵窦、眶上裂入眶，支配外直肌。损伤后出现内斜视。",
 "Anterior division of mandibular nerve": "下颌神经前干，主要为运动纤维，支配咀嚼肌，另发出颊神经。", "Posterior division of mandibular nerve": "下颌神经后干，主要为感觉纤维，分为耳颞神经、舌神经和下牙槽神经。",
 "Buccal nerve": "下颌神经分支，分布于颊部皮肤和黏膜。", "Chorda tympani": "面神经分支，穿鼓室加入舌神经，传导舌前 2/3 的味觉，并含副交感纤维至下颌下腺和舌下腺。",
 "Cochlear nerve": "传导听觉，起自蜗螺旋神经节，终于蜗神经核。", "Glossopharyngeal nerve (IX)": "混合性脑神经，经颈静脉孔出颅，支配茎突咽肌，传导咽、舌后 1/3 的感觉和味觉，副交感纤维至腮腺。",
 "Inferior alveolar nerve": "下颌神经分支，经下颌孔入下颌管，分布于下颌牙和牙龈，终支经颏孔穿出为颏神经。拔下颌牙时在下颌孔附近阻滞麻醉。",
 "Lingual nerve": "下颌神经分支，分布于舌前 2/3 和口底黏膜，传导一般感觉；鼓索加入后还传导味觉。", "Maxillary nerve": "三叉神经第二支，经圆孔出颅，分布于上颌牙、鼻腔和口腔黏膜及睑裂与口裂之间的皮肤。",
 "Meningeal branch of maxillary nerve": "上颌神经在颅内发出的小支，分布于颅中窝硬脑膜。", "Mental nerve": "下牙槽神经的终支，经颏孔穿出，分布于颏部和下唇皮肤。",
 "Motor root of trigeminal nerve": "三叉神经运动根，随下颌神经出颅，支配咀嚼肌等。", "Sensory root of trigeminal nerve": "三叉神经感觉根，由三叉神经节细胞的中枢突组成，入脑桥。",
 "Nerve to mylohyoid muscle": "下牙槽神经入下颌孔前发出，支配下颌舌骨肌和二腹肌前腹。", "Nucleus of accessory nerve": "副神经核，位于上部颈髓前角外侧，发出副神经脊髓根。",
 "Olfactory nerve (I)": "由嗅黏膜嗅细胞的中枢突组成，穿筛孔入颅前窝止于嗅球。颅前窝骨折时可受损，出现嗅觉障碍和脑脊液鼻漏。",
 "Ophthalmic nerve": "三叉神经第一支，经海绵窦外侧壁、眶上裂入眶，分布于眼球、结膜、泪腺及额顶部和上睑、鼻背皮肤。",
 "Trochlear nerve (IV)": "唯一从脑干背侧出脑的脑神经，绕大脑脚外侧向前，经海绵窦外侧壁、眶上裂入眶，支配上斜肌。", "Vestibular nerve": "传导平衡觉，起自前庭神经节，终于前庭神经核。",
 "(Communicating branch of median nerve with ulnar nerve)": "正中神经与尺神经之间的交通支，在手掌或前臂可见，解释了部分人神经损伤后表现不典型的原因。",
 "Anterior branch of medial antebrachial cutaneous nerve": "前臂内侧皮神经前支，分布于前臂内侧前面的皮肤。", "Posterior branch of medial antebrachial cutaneous nerve": "前臂内侧皮神经后支，分布于前臂内侧后面的皮肤。",
 "Anterior interosseous nerve of forearm": "正中神经在前臂发出的分支，沿骨间膜前面下行，支配拇长屈肌、指深屈肌桡侧半和旋前方肌。",
 "Common palmar digital branches of median nerve": "正中神经在手掌发出的指掌侧总神经，再分为指掌侧固有神经，分布于桡侧 3 个半手指掌面的皮肤。",
 "Common palmar digital branches of ulnar nerve": "尺神经浅支发出的指掌侧总神经，分布于尺侧 1 个半手指掌面。", "Proper palmar digital branches of median nerve": "分布于拇指、示指、中指和环指桡侧半掌面及其中、远节背面的皮肤。",
 "Proper palmar digital branches of ulnar nerve": "分布于小指和环指尺侧半掌面的皮肤。", "Deep branch of radial nerve": "桡神经在肱骨外上髁前方分出，穿旋后肌至前臂背侧，改称骨间后神经，支配前臂伸肌。",
 "Deep branch of ulnar nerve": "尺神经在豌豆骨外下方分出，伴尺动脉深支穿入手掌深部，支配小鱼际肌、骨间肌、第 3、4 蚓状肌和拇收肌。",
 "Dorsal branch of ulnar nerve": "尺神经在腕上方发出，转到手背，分布于手背尺侧半和尺侧 2 个半手指背面的皮肤。", "Dorsal digital branches of radial nerve": "桡神经浅支的终末，分布于手背桡侧半和桡侧 2 个半手指近节背面的皮肤。",
 "Dorsal digital branches of ulnar nerve": "尺神经手背支的终末，分布于尺侧 2 个半手指背面。", "Inferior lateral brachial cutaneous nerve": "桡神经分支，分布于臂外侧下部的皮肤。",
 "Superior lateral brachial cutaneous nerve": "腋神经的皮支，分布于三角肌表面的皮肤；腋神经损伤时此区感觉减退。", "Lateral antebrachial cutaneous nerve": "肌皮神经的终支，在肘部穿出深筋膜，分布于前臂外侧的皮肤。",
 "Medial antebrachial cutaneous nerve": "发自臂丛内侧束，分布于前臂内侧的皮肤。", "Medial brachial cutaneous nerve": "发自臂丛内侧束，分布于臂内侧下部的皮肤。",
 "Posterior antebrachial cutaneous nerve": "桡神经在桡神经沟内发出，分布于前臂后面的皮肤。", "Muscular branches of axillary nerve": "腋神经的肌支，支配三角肌和小圆肌。",
 "Muscular branches of median nerve": "正中神经在前臂的肌支，支配前臂屈肌和旋前肌（尺侧腕屈肌和指深屈肌尺侧半除外）。", "Muscular branches of radial nerve": "桡神经的肌支，支配肱三头肌、肱桡肌和桡侧腕长伸肌等。",
 "Muscular branches of ulnar nerve": "尺神经在前臂的肌支，支配尺侧腕屈肌和指深屈肌尺侧半。", "Palmar branch of median nerve": "在腕上方发出，经屈肌支持带浅面分布于手掌中部和鱼际的皮肤；腕管综合征时此区感觉不受影响。",
 "Palmar branch of ulnar nerve": "分布于小鱼际的皮肤。", "Posterior interosseous nerve of forearm": "桡神经深支穿出旋后肌后的延续，支配前臂后群深、浅层肌。",
 "Superficial branch of radial nerve": "桡神经的皮支，沿肱桡肌深面下行，在前臂下 1/3 转到背侧，分布于手背桡侧半的皮肤。", "Superficial branch of ulnar nerve": "分布于小鱼际、小指和环指尺侧半掌面的皮肤，并支配掌短肌。",
 "Anterior branch of obturator nerve": "闭孔神经前支，行于短收肌前面，支配长收肌、短收肌和股薄肌，并分布于大腿内侧皮肤。", "Posterior branch of obturator nerve": "闭孔神经后支，行于短收肌后面，支配闭孔外肌和大收肌。",
 "Anterior cutaneous branches of femoral nerve": "分布于大腿前面和内侧的皮肤。", "Anterior root of posterior femoral cutaneous nerve": "股后皮神经的根（来自 S1–S3）。", "Posterior root of posterior femoral cutaneous nerve": "股后皮神经的根（来自 S1–S3）。",
 "Common plantar digital branches of lateral plantar nerve": "足底外侧神经浅支发出的趾足底总神经。", "Common plantar digital branches of medial plantar nerve": "足底内侧神经发出的趾足底总神经。",
 "Proper plantar digital branches of lateral plantar nerve": "分布于第 4 趾外侧半和第 5 趾的趾足底皮肤。", "Proper plantar digital branches of medial plantar nerve": "分布于拇趾到第 4 趾内侧半的趾足底皮肤。",
 "Deep fibular nerve": "腓总神经分支，伴胫前动脉下行，支配小腿前群肌和足背肌，皮支分布于第 1、2 趾相对缘的皮肤。损伤后出现足下垂。",
 "Superficial fibular nerve": "腓总神经分支，在腓骨长、短肌之间下行，支配小腿外侧群肌，在小腿中下 1/3 穿出深筋膜，分布于小腿外侧和足背大部分的皮肤。",
 "Dorsal digital branches of deep fibular nerve": "分布于第 1、2 趾相对缘背面的皮肤。", "Dorsal digital branches of superficial fibular nerve": "分布于足背和大部分趾背的皮肤。",
 "Genitofemoral nerve": "腰丛分支（L1、L2），穿腰大肌前面下行，分为生殖支（入腹股沟管，支配提睾肌）和股支（分布于股三角区皮肤）。提睾反射由此神经传导。",
 "Femoral branch of genitofemoral nerve": "分布于股三角区的皮肤。", "Genital branch of genitofemoral nerve": "经腹股沟管随精索下行，支配提睾肌，分布于阴囊皮肤。",
 "Infrapatellar branch of saphenous nerve": "分布于髌骨下方的皮肤。", "Medial crural cutaneous branches of saphenous nerve": "分布于小腿内侧的皮肤。",
 "Intermediate dorsal cutaneous nerve of foot": "腓浅神经的分支，分布于足背中间部和第 3–5 趾背面。", "Medial dorsal cutaneous nerve of foot": "腓浅神经的分支，分布于足背内侧部和拇趾内侧。",
 "Lateral femoral cutaneous nerve": "腰丛分支（L2、L3），经髂前上棘内侧、腹股沟韧带深面进入大腿，分布于大腿外侧皮肤；在此处受压时出现感觉异常性股痛。",
 "Lateral plantar nerve": "胫神经的终支之一，支配足底大部分小肌，分布于足底外侧 1/3 和外侧 1 个半趾的皮肤。", "Medial plantar nerve": "胫神经的终支之一，支配拇展肌、趾短屈肌等，分布于足底内侧 2/3 和内侧 3 个半趾的皮肤。",
 "Medial sural cutaneous nerve": "胫神经在腘窝发出，与腓神经交通支合成腓肠神经。", "Sural nerve": "由腓肠内侧皮神经和腓神经交通支合成，伴小隐静脉经外踝后方至足外侧缘，常被取作神经移植材料。",
 "Sural communicating branch of common fibular nerve": "腓总神经发出的交通支，与腓肠内侧皮神经合成腓肠神经。", "Muscular branches of deep fibular nerve": "腓深神经的肌支，支配小腿前群肌。",
 "Nerve to piriformis muscle": "骶丛的肌支，支配梨状肌。", "Nerve to quadratus femoris muscle": "骶丛的肌支，支配股方肌和下孖肌。",
 "Posterior femoral cutaneous nerve": "骶丛分支，经梨状肌下孔出盆，沿大腿后面下行，分布于臀下部、会阴和大腿后面的皮肤。",
 "Superior gluteal nerve": "骶丛分支，经梨状肌上孔出盆，支配臀中肌、臀小肌和阔筋膜张肌。损伤后髋关节外展无力，出现 Trendelenburg 征。",
 "Iliohypogastric nerve": "腰丛分支（T12、L1），穿腹横肌与腹内斜肌之间前行，支配腹壁下部肌，分布于臀外侧和耻骨上方皮肤。", "Ilio-inguinal nerve": "腰丛分支（L1），伴精索经腹股沟管，分布于腹股沟区和阴囊前部皮肤；疝修补术时应注意保护。",
}
