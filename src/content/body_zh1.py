# Chinese names: bones, joints, muscles, fasciae (whole-body round)
import re

ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
ORDZ = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五"}


def pattern(n):
    m = re.match(r"^(Distal|Middle|Proximal) phalanx of (first|second|third|fourth|fifth) finger of (hand|foot)$", n)
    if m:
        seg = {"Distal": "远节", "Middle": "中节", "Proximal": "近节"}[m.group(1)]
        k = ORD[m.group(2)]
        return (f"第 {k} 指{seg}指骨" if m.group(3) == "hand" else f"第 {k} 趾{seg}趾骨")
    m = re.match(r"^(First|Second|Third|Fourth|Fifth) (metacarpal|metatarsal) bone$", n)
    if m:
        return f"第 {ORD[m.group(1).lower()]} {'掌' if m.group(2) == 'metacarpal' else '跖'}骨"
    m = re.match(r"^Vertebra ([CTL])(\d+)$", n)
    if m:
        return f"第 {m.group(2)} { {'C': '颈', 'T': '胸', 'L': '腰'}[m.group(1)] }椎"
    m = re.match(r"^Intervertebral disc ([CTL]\d)-([CTLS]\d)$", n)
    if m:
        return f"椎间盘 {m.group(1)}–{m.group(2)}"
    m = re.match(r"^Nucleus pulposus ([CTL]\d)-([CTLS]\d)$", n)
    if m:
        return f"髓核 {m.group(1)}–{m.group(2)}"
    m = re.match(r"^(Upper|Lower) (medial incisor|lateral incisor|canine|first premolar|second premolar|first molar tooth|second molar tooth)$", n)
    if m:
        t = {"medial incisor": "中切牙", "lateral incisor": "侧切牙", "canine": "尖牙", "first premolar": "第一前磨牙", "second premolar": "第二前磨牙",
             "first molar tooth": "第一磨牙", "second molar tooth": "第二磨牙"}[m.group(2)]
        return ("上颌" if m.group(1) == "Upper" else "下颌") + t
    return None


ZH1 = {
 # ---- bones
 "Anterior cells of ethmoid bone": "筛窦前群小房", "Middle cells of ethmoid bone": "筛窦中群小房", "Posterior cells of ethmoid bone": "筛窦后群小房",
 "Arytenoid cartilage": "杓状软骨", "Corniculate cartilage": "小角软骨", "Atlas (C1)": "寰椎（第 1 颈椎）", "Axis (C2)": "枢椎（第 2 颈椎）",
 "Calcaneus": "跟骨", "Capitate bone": "头状骨", "Coccyx": "尾骨", "Cuboid bone": "骰骨", "Ethmoid bone": "筛骨", "Femur": "股骨", "Fibula": "腓骨",
 "Frontal bone": "额骨", "Hamate bone": "钩骨", "Hip bone": "髋骨", "Humerus": "肱骨", "Hyoid bone": "舌骨", "Incus": "砧骨",
 "Inferior nasal concha bone": "下鼻甲", "Intermediate cuneiform bone": "中间楔骨", "Lacrimal bone": "泪骨", "Lateral cuneiform bone": "外侧楔骨",
 "Lateral process of nasal septal cartilage": "鼻外侧软骨", "Lunate bone": "月骨", "Major alar cartilage": "鼻翼大软骨", "Malleus": "锤骨",
 "Mandible": "下颌骨", "Maxilla": "上颌骨", "Medial cuneiform bone": "内侧楔骨", "Nasal bone": "鼻骨", "Nasal septal cartilage": "鼻中隔软骨",
 "Navicular bone": "足舟骨", "Occipital bone": "枕骨", "Palatine bone": "腭骨", "Parietal bone": "顶骨", "Patella": "髌骨", "Pisiform bone": "豌豆骨",
 "Radius": "桡骨", "Sacrum": "骶骨", "Scaphoid bone": "手舟骨", "Sesamoid bones of foot": "足籽骨", "Sinus of frontal bone": "额窦",
 "Sinus of sphenoid bone": "蝶窦", "Sphenoid bone": "蝶骨", "Stapes": "镫骨", "Talus": "距骨", "Temporal bone": "颞骨", "Tibia": "胫骨",
 "Trapezium bone": "大多角骨", "Trapezoid bone": "小多角骨", "Triquetrum bone": "三角骨", "Ulna": "尺骨", "Vomer": "犁骨", "Zygomatic bone": "颧骨",
 # ---- joints and ligaments
 "Acetabular labrum": "髋臼唇", "Annular ligament of radius": "桡骨环状韧带", "Anterior cruciate ligament": "前交叉韧带",
 "Anterior sacro-iliac ligament": "骶髂前韧带", "Arcuate popliteal ligament": "腘弓状韧带", "Articular capsule of elbow joint": "肘关节囊",
 "Articular capsule of glenohumeral joint": "肩关节囊", "Articular capsule of hip joint": "髋关节囊",
 "Articular capsule of interphalangeal joint of great toe": "拇趾趾骨间关节囊", "Articular capsule of knee joint": "膝关节囊",
 "Articular capsule of radiocarpal joint": "桡腕关节囊", "Articular capsule of superior tibiofibular joint": "胫腓关节囊",
 "Articular capsule of temporomandibular joint": "颞下颌关节囊", "Articular capsules of distal interphalangeal joints": "远侧指骨间关节囊",
 "Articular capsules of distal interphalangeal joints of foot": "远侧趾骨间关节囊", "Articular capsules of metacarpophalangeal joints": "掌指关节囊",
 "Articular capsules of metatarsophalangeal joints": "跖趾关节囊", "Articular capsules of proximal interphalangeal joints": "近侧指骨间关节囊",
 "Articular capsules of proximal interphalangeal joints of foot": "近侧趾骨间关节囊", "Articular disc of temporomandibular joint": "颞下颌关节盘",
 "Collateral interphalangeal ligaments of foot": "趾骨间关节侧副韧带", "Collateral interphalangeal ligaments of hand": "指骨间关节侧副韧带",
 "Collateral metacarpophalangeal ligaments": "掌指关节侧副韧带", "Collateral metatarsophalangeal ligaments": "跖趾关节侧副韧带",
 "Cricopharyngeal ligament": "环咽韧带", "Descending part of iliofemoral ligament": "髂股韧带降部", "Dorsal carpometacarpal ligaments": "腕掌背侧韧带",
 "Dorsal intercarpal ligaments": "腕骨间背侧韧带", "Dorsal tarsometatarsal ligaments": "跗跖背侧韧带", "Frenula capsulae": "关节囊系带",
 "Glenoid labrum": "盂唇", "Interosseous membrane of forearm": "前臂骨间膜", "Interosseous membrane of leg": "小腿骨间膜", "Interpubic disc": "耻骨间盘",
 "Intra-articular ligament of head of rib": "肋头关节内韧带", "Ischiofemoral ligament": "坐股韧带", "Lateral meniscus": "外侧半月板",
 "Lateral thyrohyoid ligament": "甲状舌骨外侧韧带", "Ligament of head of femur": "股骨头韧带", "Long plantar ligament": "足底长韧带",
 "Medial meniscus": "内侧半月板", "Median cricothyroid ligament": "环甲正中韧带", "Median thyrohyoid ligament": "甲状舌骨正中韧带",
 "Nuchal ligament": "项韧带", "Obturator membrane": "闭孔膜", "Palmar carpometacarpal ligaments": "腕掌掌侧韧带",
 "Palmar interphalangeal ligaments": "指骨间掌侧韧带", "Plantar interphalangeal ligaments": "趾骨间跖侧韧带",
 "Plantar metatarsophalangeal ligaments": "跖趾跖侧韧带", "Plantar tarsometatarsal ligaments": "跗跖跖侧韧带", "Posterior cruciate ligament": "后交叉韧带",
 "Posterior sacro-iliac ligament": "骶髂后韧带", "Pubic symphysis": "耻骨联合", "Pubofemoral ligament": "耻股韧带", "Quadrangular membrane": "方形膜",
 "Radiate carpal ligament": "腕辐状韧带", "Sacrococcygeal symphysis": "骶尾联合", "Sacrotuberous ligament": "骶结节韧带", "Stylohyoid ligament": "茎突舌骨韧带",
 "Talocalcaneal interosseous ligament": "距跟骨间韧带", "Transverse acetabular ligament": "髋臼横韧带", "Transverse ligament of knee": "膝横韧带",
 "Transverse part of iliofemoral ligament": "髂股韧带横部", "Triradiate cartilage": "Y 形软骨（髋臼三辐软骨）", "Zona orbicularis": "轮匝带",
 # ---- muscles, upper limb
 "Acromial part of deltoid muscle": "三角肌肩峰部", "Clavicular part of deltoid muscle": "三角肌锁骨部", "Scapular spinal part of deltoid muscle": "三角肌肩胛冈部",
 "Teres minor muscle": "小圆肌", "Long head of biceps brachii": "肱二头肌长头", "Short head of biceps brachii": "肱二头肌短头",
 "Coracobrachialis muscle": "喙肱肌", "Brachialis muscle": "肱肌", "Long head of triceps brachii": "肱三头肌长头", "Lateral head of triceps brachii": "肱三头肌外侧头",
 "Medial head of triceps brachii": "肱三头肌内侧头", "Anconeus muscle": "肘肌", "Brachioradialis muscle": "肱桡肌",
 "Superficial head of pronator teres": "旋前圆肌肱头（浅头）", "Deep head of pronator teres": "旋前圆肌尺头（深头）", "Flexor carpi radialis": "桡侧腕屈肌",
 "Palmaris longus muscle": "掌长肌", "Humeral head of flexor carpi ulnaris": "尺侧腕屈肌肱头", "Ulnar head of flexor carpi ulnaris": "尺侧腕屈肌尺头",
 "Humero-ulnar head of flexor digitorum superficialis": "指浅屈肌肱尺头", "Radial head of flexor digitorum superficialis": "指浅屈肌桡头",
 "Flexor digitorum profundus": "指深屈肌", "Flexor pollicis longus": "拇长屈肌", "Pronator quadratus": "旋前方肌",
 "Extensor carpi radialis longus": "桡侧腕长伸肌", "Extensor carpi radialis brevis": "桡侧腕短伸肌", "Extensor digitorum": "指伸肌",
 "Extensor digiti minimi": "小指伸肌", "Humeral head of extensor carpi ulnaris": "尺侧腕伸肌肱头", "Ulnar head of extensor carpi ulnaris": "尺侧腕伸肌尺头",
 "Supinator": "旋后肌", "Abductor pollicis longus": "拇长展肌", "Extensor pollicis brevis": "拇短伸肌", "Extensor pollicis longus": "拇长伸肌",
 "Extensor indicis": "示指伸肌", "Abductor pollicis brevis": "拇短展肌", "Superficial head of flexor pollicis brevis": "拇短屈肌浅头",
 "Deep head of flexor pollicis brevis": "拇短屈肌深头", "Opponens pollicis muscle": "拇对掌肌", "Oblique head of adductor pollicis": "拇收肌斜头",
 "Transverse head of adductor pollicis": "拇收肌横头", "Abductor digiti minimi of hand": "小指展肌", "Flexor digiti minimi of hand": "小指短屈肌",
 "Opponens digiti minimi muscle of hand": "小指对掌肌", "Lumbrical muscles of hand": "蚓状肌（手）", "Palmar interossei muscles": "骨间掌侧肌",
 "Dorsal interossei muscles of hand": "骨间背侧肌（手）",
 # ---- fasciae, sheaths and bursae, upper limb
 "Brachial fascia": "臂筋膜", "Antebrachial fascia": "前臂筋膜", "Deltoid fascia": "三角肌筋膜", "Medial intermuscular septum of arm": "臂内侧肌间隔",
 "Lateral intermuscular septum of arm": "臂外侧肌间隔", "Extensor retinaculum of wrist": "伸肌支持带（腕）", "Flexor retinaculum of wrist": "屈肌支持带（腕横韧带）",
 "Palmar aponeurosis": "掌腱膜", "Dorsal fascia of hand": "手背筋膜", "Superficial transverse metacarpal ligament": "掌浅横韧带",
 "Cruciform part of fibrous sheath of digit of hand": "指纤维鞘交叉部", "Synovial sheaths of digits of hand": "指滑膜鞘", "Common flexor tendon sheath": "屈肌总腱鞘",
 "Tendon sheath - abd. pollicis longus - ext. pollicis brevis": "拇长展肌和拇短伸肌腱鞘", "Tendon sheath of extensor digitorum and extensor indicis": "指伸肌和示指伸肌腱鞘",
 "Tendon sheath of extensors carpi radialis": "桡侧腕伸肌腱鞘", "Bicipitoradial bursa": "肱二头肌桡骨囊", "Coracobrachial bursa": "喙肱肌囊",
 "Subacromial bursa": "肩峰下囊", "Subcutaneous acromial bursa": "肩峰皮下囊", "Subdeltoid bursa": "三角肌下囊",
 "Subtendinous bursa of infraspinatus muscle": "冈下肌腱下囊", "Subtendinous bursa of teres major muscle": "大圆肌腱下囊",
 "Subtendinous bursa of trapezius muscle": "斜方肌腱下囊", "Subtendinous bursa of triceps brachii muscle": "肱三头肌腱下囊",
 # ---- muscles, lower limb
 "Iliacus muscle": "髂肌", "Psoas major": "腰大肌", "Tensor fasciae latae": "阔筋膜张肌", "Gluteus maximus muscle": "臀大肌", "Gluteus medius muscle": "臀中肌",
 "Gluteus minimus muscle": "臀小肌", "Piriformis muscle": "梨状肌", "Obturator internus": "闭孔内肌", "Obturator externus": "闭孔外肌",
 "Superior gemellus muscle": "上孖肌", "Inferior gemellus muscle": "下孖肌", "Quadratus femoris muscle": "股方肌", "Sartorius muscle": "缝匠肌",
 "Rectus femoris muscle": "股直肌", "Vastus lateralis muscle": "股外侧肌", "Vastus medialis muscle": "股内侧肌", "Vastus intermedius muscle": "股中间肌",
 "Pectineus muscle": "耻骨肌", "Adductor longus": "长收肌", "Adductor brevis": "短收肌", "Adductor magnus": "大收肌", "(Adductor minimus)": "小收肌（大收肌上部）",
 "Gracilis muscle": "股薄肌", "Long head of biceps femoris": "股二头肌长头", "Short head of biceps femoris": "股二头肌短头", "Semitendinosus muscle": "半腱肌",
 "Semimembranosus muscle": "半膜肌", "Tibialis anterior muscle": "胫骨前肌", "Extensor hallucis longus": "拇长伸肌（足）", "Extensor digitorum longus": "趾长伸肌",
 "Fibularis tertius muscle": "第三腓骨肌", "Fibularis longus muscle": "腓骨长肌", "Fibularis brevis muscle": "腓骨短肌",
 "Lateral head of gastrocnemius": "腓肠肌外侧头", "Medial head of gastrocnemius": "腓肠肌内侧头", "Soleus muscle": "比目鱼肌", "Plantaris muscle": "跖肌",
 "Calcaneal tendon": "跟腱", "Popliteus muscle": "腘肌", "Flexor digitorum longus": "趾长屈肌", "Flexor hallucis longus": "拇长屈肌（足）",
 "Tibialis posterior muscle": "胫骨后肌", "Extensor digitorum brevis": "趾短伸肌", "Extensor hallucis brevis": "拇短伸肌（足）", "Abductor hallucis": "拇展肌",
 "Medial head of flexor hallucis brevis": "拇短屈肌内侧头（足）", "Lateral head of flexor hallucis brevis": "拇短屈肌外侧头（足）",
 "Oblique head of adductor hallucis": "拇收肌斜头（足）", "Transverse head of adductor hallucis": "拇收肌横头（足）", "Abductor digiti minimi of foot": "小趾展肌",
 "Flexor digiti minimi of foot": "小趾短屈肌", "(Opponens digiti minimi muscle of foot)": "小趾对跖肌", "Flexor digitorum brevis": "趾短屈肌",
 "Quadratus plantae": "足底方肌", "Quadratus plantae muscle": "足底方肌", "Lumbrical muscles of foot": "蚓状肌（足）", "Plantar interossei muscles": "骨间足底肌", "Dorsal interossei muscles of foot": "骨间背侧肌（足）",
 # ---- fasciae, sheaths and bursae, lower limb
 "Fascia lata": "阔筋膜", "Iliotibial tract": "髂胫束", "Lateral femoral intermuscular septum": "股外侧肌间隔", "Medial femoral intermuscular septum": "股内侧肌间隔",
 "Crural fascia": "小腿筋膜", "Popliteal fascia": "腘筋膜", "Anterior intermuscular septum of leg": "小腿前肌间隔", "Posterior intermuscular septum of leg": "小腿后肌间隔",
 "Transverse intermuscular septum of leg": "小腿横肌间隔", "Superior extensor retinaculum of ankle": "伸肌上支持带", "Inferior extensor retinaculum of ankle": "伸肌下支持带",
 "Flexor retinaculum of ankle": "屈肌支持带（踝）", "Superior fibular retinaculum": "腓骨肌上支持带", "Inferior fibular retinaculum": "腓骨肌下支持带",
 "Plantar aponeurosis": "足底腱膜", "Superficial transverse metatarsal ligament": "跖浅横韧带", "Tendon of extensor digitorum longus": "趾长伸肌腱",
 "Common tendon sheath of fibularis muscles": "腓骨肌总腱鞘", "Plantar tendon sheath of fibularis longus muscle": "腓骨长肌足底腱鞘",
 "Tendon sheath of extensor digitorum longus": "趾长伸肌腱鞘", "Tendon sheath of flexor digitorum longus": "趾长屈肌腱鞘",
 "Tendon sheath of flexor hallucis longus": "拇长屈肌腱鞘（足）", "Tendon sheath of tibialis anterior": "胫骨前肌腱鞘",
 "Tendon sheath of tibialis posterior muscle": "胫骨后肌腱鞘", "(Iliopectineal bursa)": "髂耻囊", "Anserine bursa": "鹅足囊", "Bursa of piriformis muscle": "梨状肌囊",
 "Deep infrapatellar bursa": "髌下深囊", "Inferior subtendinous bursa of biceps femoris muscle": "股二头肌下腱下囊", "Intermuscular gluteal bursae": "臀肌肌间囊",
 "Lateral subtendinous bursa of gastrocnemius muscle": "腓肠肌外侧腱下囊", "Medial subtendinous bursa of gastrocnemius muscle": "腓肠肌内侧腱下囊",
 "Sciatic bursa of gluteus maximus muscle": "臀大肌坐骨囊", "Sciatic bursa of obturator internus": "闭孔内肌坐骨囊", "Semimembranosus bursa": "半膜肌囊",
 "Subcutaneous bursa of lateral malleolus": "外踝皮下囊", "Subcutaneous bursa of medial malleolus": "内踝皮下囊",
 "Subcutaneous bursa of tuberosity of tibia": "胫骨粗隆皮下囊", "Subcutaneous calcaneal bursa": "跟皮下囊", "Subcutaneous infrapatellar bursa": "髌下皮下囊",
 "Subcutaneous prepatellar bursa": "髌前皮下囊", "Subcutaneous trochanteric bursa": "转子皮下囊", "Subfacial prepatellar bursa": "髌前筋膜下囊",
 "Subtendinous bursa of iliacus muscle": "髂肌腱下囊", "Subtendinous bursa of obturator internus": "闭孔内肌腱下囊",
 "Subtendinous bursa of sartorius muscle": "缝匠肌腱下囊", "Subtendinous bursa of tibialis anterior": "胫骨前肌腱下囊", "Subtendinous calcaneal bursa": "跟腱囊",
 "Subtendinous prepatellar bursa": "髌前腱下囊", "Superior bursa of biceps femoris muscle": "股二头肌上囊", "Suprapatellar bursa": "髌上囊",
 "Trochanteric bursa of gluteus maximus muscle": "臀大肌转子囊", "Trochanteric bursa of gluteus medius muscle": "臀中肌转子囊",
 "Trochanteric bursa of gluteus minimus muscle": "臀小肌转子囊", "Iliopsoas fascia": "髂腰筋膜", "Piriformis fascia": "梨状肌筋膜",
 # ---- head and neck muscles
 "Frontalis muscle": "额肌", "Occipitalis muscle": "枕肌", "Temporoparietalis muscle": "颞顶肌", "Epicranial aponeurosis": "帽状腱膜",
 "Orbital part of orbicularis oculi": "眼轮匝肌眶部", "Palpebral part of orbicularis oculi": "眼轮匝肌睑部", "Corrugator supercilii": "皱眉肌", "Procerus muscle": "降眉间肌",
 "Nasalis muscle": "鼻肌", "Depressor septi nasi": "降鼻中隔肌", "Levator labii superioris": "提上唇肌", "Levator nasolabialis": "提上唇鼻翼肌",
 "Zygomaticus major muscle": "颧大肌", "Zygomaticus minor muscle": "颧小肌", "Risorius muscle": "笑肌", "Levator anguli oris": "提口角肌", "Depressor anguli oris": "降口角肌",
 "Depressor labii inferioris": "降下唇肌", "Mentalis muscle": "颏肌", "Orbicularis oris muscle": "口轮匝肌", "Bucinator": "颊肌",
 "Superficial part of masseter": "咬肌浅部", "Deep part of masseter": "咬肌深部", "Temporalis muscle": "颞肌", "Medial pterygoid muscle": "翼内肌",
 "Superior head of lateral pterygoid muscle": "翼外肌上头", "Inferior head of lateral pterygoid muscle": "翼外肌下头", "Masseteric fascia": "咬肌筋膜",
 "Superficial layer of temporal fascia": "颞筋膜浅层", "Superior rectus muscle": "上直肌", "Inferior rectus muscle": "下直肌", "Medial rectus muscle": "内直肌",
 "Lateral rectus muscle": "外直肌", "Superior oblique muscle": "上斜肌", "Inferior oblique muscle": "下斜肌", "Levator palpebrae superioris": "上睑提肌",
 "Common tendinous ring": "总腱环", "Trochlea of superior oblique muscle": "上斜肌滑车", "Superior tarsus": "上睑板", "Inferior tarsus": "下睑板",
 "Anterior belly of digastric muscle": "二腹肌前腹", "Posterior belly of digastric muscle": "二腹肌后腹", "Intermediate tendon of digastric muscle": "二腹肌中间腱",
 "Stylohyoid muscle": "茎突舌骨肌", "Mylohyoid muscle": "下颌舌骨肌", "Geniohyoid muscle": "颏舌骨肌", "Thyrohyoid muscle": "甲状舌骨肌",
 "Longus capitis muscle": "头长肌", "Rectus anterior capitis muscle": "头前直肌", "Rectus lateralis capitis muscle": "头外侧直肌",
 "Genioglossus muscle": "颏舌肌", "Hyoglossus muscle": "舌骨舌肌", "Superior pharyngeal constrictor": "咽上缩肌", "Middle pharyngeal constrictor": "咽中缩肌",
 "Inferior pharyngeal constrictor": "咽下缩肌", "Stylopharyngeus muscle": "茎突咽肌", "Palatopharyngeus muscle": "腭咽肌",
 "Straight part of cricothyroid muscle": "环甲肌直部", "Oblique part of cricothyroid muscle": "环甲肌斜部", "Posterior crico-arytenoid muscle": "环杓后肌",
 "Lateral crico-arytenoid muscle": "环杓侧肌", "Transverse arytenoid muscle": "杓横肌", "Ary-epiglottic part of oblique arytenoid muscle": "杓斜肌杓会厌部",
 "External part of thyro-arytenoid muscle": "甲杓肌外部", "Thyro-epiglottic part of thyro-arytenoid muscle": "甲杓肌甲会厌部",
 # ---- back
 "Rectus posterior major capitis muscle": "头后大直肌", "Rectus posterior minor capitis muscle": "头后小直肌", "Obliquus inferior capitis muscle": "头下斜肌",
 "Obliquus superior capitis muscle": "头上斜肌", "Splenius capitis muscle": "头夹肌", "Splenius colli muscle": "颈夹肌", "Longissimus capitis muscle": "头最长肌",
 "Longissimus colli muscle": "颈最长肌", "Iliocostalis colli muscle": "颈髂肋肌", "Semispinalis colli muscle": "颈半棘肌", "Spinalis capitis muscle": "头棘肌",
 "Spinalis colli muscle": "颈棘肌", "Multifidus colli muscle": "颈多裂肌", "Interspinales colli muscles": "颈棘间肌", "Multifidus lumborum muscle": "腰多裂肌",
 "Interspinales lumborum muscles": "腰棘间肌", "Interspinales thoracis muscles": "胸棘间肌",
 "Dorsal parts of lateral intertransversarii lumborum muscles": "腰外侧横突间肌背侧部", "Ventral parts of lateral intertransversarii lumborum muscles": "腰外侧横突间肌腹侧部",
 "Anterior layer of thoracolumbar fascia": "胸腰筋膜前层",
 # ---- abdomen and pelvis
 "Internal abdominal oblique muscle": "腹内斜肌", "Transversus abdominis muscle": "腹横肌", "Pyramidalis muscle": "锥状肌", "Linea alba": "白线",
 "Inguinal ligament": "腹股沟韧带", "Investing abdominal fascia": "腹部深筋膜（腹外斜肌表面）", "Transversalis fascia": "腹横筋膜", "Quadratus lumborum muscle": "腰方肌",
 "Coccygeus muscle": "尾骨肌", "Iliococcygeus muscle": "髂尾肌", "Pubococcygeus muscle": "耻尾肌", "Pubo-analis muscle": "耻骨直肠肌（耻肛肌）",
 "Tendinous arch of levator ani": "肛提肌腱弓", "External anal sphincter": "肛门外括约肌",
 # attachment-only names
 "Common extensor tendon": "伸肌总腱", "Common flexor tendon": "屈肌总腱", "Erector spinae": "竖脊肌", "Biceps femoris muscle": "股二头肌",
 "Triceps brachii muscle": "肱三头肌", "Biceps brachii muscle": "肱二头肌", "Gastrocnemius muscle": "腓肠肌", "Triceps surae": "小腿三头肌",
 "Deltoid muscle": "三角肌", "Masseter": "咬肌", "Pronator teres": "旋前圆肌", "Flexor carpi ulnaris": "尺侧腕屈肌", "Extensor carpi ulnaris": "尺侧腕伸肌",
 "Flexor digitorum superficialis": "指浅屈肌", "Flexor pollicis brevis": "拇短屈肌", "Adductor pollicis": "拇收肌", "Flexor hallucis brevis": "拇短屈肌（足）",
 "Adductor hallucis": "拇收肌（足）", "Quadriceps femoris": "股四头肌", "Lateral pterygoid muscle": "翼外肌", "Digastric muscle": "二腹肌",
 "Cricothyroid muscle": "环甲肌", "Orbicularis oculi": "眼轮匝肌", "Opponens digiti minimi muscle of foot": "小趾对跖肌", "Adductor minimus": "小收肌",
 "Rectus capitis posterior major": "头后大直肌", "Iliopsoas": "髂腰肌", "Iliopsoas muscle": "髂腰肌", "Levator ani": "肛提肌", "Patellar ligament": "髌韧带", "Quadriceps femoris muscle": "股四头肌", "Transverse part of trapezius muscle": "斜方肌横部", "Triceps surae muscle": "小腿三头肌",
}
