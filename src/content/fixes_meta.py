# -*- coding: utf-8 -*-
"""Corrections and additions to names/descriptions found in the whole-model audit (applied last in src/build.py)."""
_ATT_TAIL = "肌附着点图中红色是起点，蓝色是止点。"
# chest-model attachment areas: (zh, en, role, text) keyed by id without the side suffix
ATT = {
    # the source names the two trapezius areas the other way round; placed by where they are on the bone
    "att_ascendingtrapezius_o": ("斜方肌降部止点", "Insertion of descending part of trapezius muscle", "i",
        "斜方肌降部（上部纤维）在锁骨外侧 1/3 后缘的止点附着区。" + _ATT_TAIL + "斜方肌起自枕骨上项线、枕外隆凸、项韧带和全部胸椎棘突：降部止于锁骨外侧 1/3，横部止于肩峰和肩胛冈，升部止于肩胛冈内侧端。原始数据把这一区域标为“升部”，但它位于锁骨上，这里按位置改正。"),
    "att_descendingtrapeziu_o": ("斜方肌横部和升部止点", "Insertion of transverse and ascending parts of trapezius muscle", "i",
        "斜方肌横部和升部在肩峰内侧缘和肩胛冈上缘的止点附着区。" + _ATT_TAIL + "斜方肌起自枕骨上项线、枕外隆凸、项韧带和全部胸椎棘突：降部止于锁骨外侧 1/3，横部止于肩峰和肩胛冈，升部止于肩胛冈内侧端。原始数据把这一区域标为“降部”，但它位于肩胛冈上，这里按位置改正。"),
    "att_infraspinatus_e": ("冈下肌止点", "Insertion of infraspinatus muscle", "i",
        "冈下肌在肱骨大结节中部（中面）的止点附着区。" + _ATT_TAIL + "冈下肌起自冈下窝，使肩关节旋外，是肩袖的组成之一。"),
    "att_supraspinatus_e": ("冈上肌止点", "Insertion of supraspinatus muscle", "i",
        "冈上肌在肱骨大结节上部（上面）的止点附着区。" + _ATT_TAIL + "冈上肌腱经肩峰下方，是肩袖中最易损伤和发生钙化的部分。"),
    "att_teresminor_e": ("小圆肌止点", "Insertion of teres minor muscle", "i",
        "小圆肌在肱骨大结节下部（下面）的止点附着区。" + _ATT_TAIL),
    "att_subscapularis_e": ("肩胛下肌止点", "Insertion of subscapularis muscle", "i",
        "肩胛下肌在肱骨小结节的止点附着区。" + _ATT_TAIL + "肩胛下肌使肩关节旋内，是肩袖中唯一位于前方的肌。"),
    "att_pectoralismajor_e": ("胸大肌止点", "Insertion of pectoralis major muscle", "i",
        "胸大肌在肱骨大结节嵴的止点附着区。" + _ATT_TAIL + "胸大肌使肩关节内收、旋内和前屈。"),
    "att_latissimusdorsi_o": ("背阔肌起点（髂嵴部）", "Origin of latissimus dorsi muscle, iliac crest part", "o",
        "背阔肌在髂嵴后部的起点附着区。" + _ATT_TAIL + "背阔肌还起自下 6 个胸椎和全部腰椎棘突、骶正中嵴和下 3–4 肋，止于肱骨小结节嵴。"),
    "att_levatorscapulae_o": ("肩胛提肌起点", "Origin of levator scapulae muscle", "o",
        "肩胛提肌在上 4 个颈椎横突后结节的起点附着区。" + _ATT_TAIL + "肩胛提肌止于肩胛骨上角和内侧缘上部。"),
    "att_omohyoid_e": ("肩胛舌骨肌止点", "Insertion of omohyoid muscle", "i",
        "肩胛舌骨肌上腹在舌骨体下缘的止点附着区。" + _ATT_TAIL),
    "att_sternohyoid_e": ("胸骨舌骨肌止点", "Insertion of sternohyoid muscle", "i",
        "胸骨舌骨肌在舌骨体内侧部下缘的止点附着区。" + _ATT_TAIL),
    "att_scalenusanterior_e": ("前斜角肌起点", "Origin of scalenus anterior muscle", "o",
        "前斜角肌在第 3–6 颈椎横突前结节的起点附着区。" + _ATT_TAIL + "前斜角肌止于第 1 肋的前斜角肌结节，锁骨下静脉在它前方、锁骨下动脉和臂丛在它后方经过。"),
    "att_scalenusposterior_e": ("后斜角肌起点", "Origin of scalenus posterior muscle", "o",
        "后斜角肌在下位颈椎横突后结节的起点附着区。" + _ATT_TAIL + "后斜角肌止于第 2 肋外面。"),
    "att_sternocleidomastoi_e": ("胸锁乳突肌止点", "Insertion of sternocleidomastoid muscle", "i",
        "胸锁乳突肌在颞骨乳突外面和枕骨上项线外侧部的止点附着区。" + _ATT_TAIL + "一侧收缩使头向同侧倾斜、面转向对侧，两侧同时收缩使头后仰。"),
}
# better descriptions where the old text only repeated the name
D = {
 "diaph": "分隔胸腔和腹腔的穹窿形扁肌。周围为肌性部，按起点分为胸骨部（剑突后面）、肋部（下 6 对肋和肋软骨内面）和腰部（左、右膈脚起自上 2–3 个腰椎体，另有内、外侧弓状韧带），肌纤维向中央集中于中心腱。有三个裂孔：腔静脉孔在中心腱上，约平第 8 胸椎，通过下腔静脉；食管裂孔约平第 10 胸椎，通过食管和迷走神经前、后干；主动脉裂孔约平第 12 胸椎，通过主动脉和胸导管。膈是最主要的吸气肌，收缩时穹窿下降、胸腔容积增大。由膈神经（C3–C5）支配，周边部的感觉来自下位肋间神经。血供：心包膈动脉、肌膈动脉、膈上动脉和膈下动脉。心隔着心包坐落在中心腱上，所以心的下面又叫膈面。",
    "b_posterior_interosseous_nerve_of_forearm": "桡神经深支穿出旋后肌后的延续，沿前臂骨间膜背面下行，支配指伸肌、小指伸肌、尺侧腕伸肌和深层的拇长展肌、拇短伸肌、拇长伸肌、示指伸肌（桡侧腕长伸肌和肱桡肌由桡神经本干、桡侧腕短伸肌和旋后肌由深支在穿旋后肌前支配）。",
    "b_intra_articular_ligament_of_head_of_rib": "连于肋头嵴与椎间盘之间的短韧带，把肋头关节腔分为上、下两部分。第 1、11、12 肋头（第 10 肋头也常如此）只与一个椎体相关节，没有这条韧带。",
    "intraart": "连于肋头嵴与椎间盘之间的短韧带，把肋头关节腔分为上、下两部分。第 1、11、12 肋头（第 10 肋头也常如此）只与一个椎体相关节，没有这条韧带。",
    "b_cuneus": "距状沟与顶枕沟之间的楔形区域，属视区的一部分，接受对侧下部视野的信息（对侧上部视野投射到距状沟下方的舌回）。",
    "scalp": "起自下位颈椎横突后结节，止于第 2 肋外面。斜角肌在肋固定时屈颈，颈固定时上提第 1、2 肋助深吸气。",
    "symn": "交感干发出的分支，包括交通支以及由第 5–9 胸交感节穿出的节前纤维组成的内脏大神经、由第 10–12 胸交感节穿出的内脏小神经。它们穿膈脚入腹腔，内脏大神经主要到腹腔神经节，内脏小神经主要到主动脉肾节。",
    "cord": "位于椎管内，上端在枕骨大孔处续于延髓，成人下端约平第 1 腰椎下缘，向下以终丝附于尾骨。脊髓有 31 个节段；由于脊髓比脊柱短，节段与椎骨不在同一平面：上颈髓（C1–C4）大致平对同序数椎骨，下颈髓和上胸髓（C5–T4）约高 1 个椎骨，中胸髓（T5–T8）约高 2 个，下胸髓（T9–T12）约高 3 个，腰髓平对第 10–12 胸椎，骶髓和尾髓平对第 1 腰椎。",
    "ln_ppc": "位于心包前面、胸骨后方的少数淋巴结，收纳心包前部、膈前部和肝上面的部分淋巴，输出管注入胸骨旁淋巴结或纵隔前淋巴结。",
    "b_folium_of_vermis": "小脑蚓上部后段的一个小叶，位于原裂之后的蚓部，两侧连于小脑半球的上半月小叶。属于新小脑，参与协调肢体的精细运动。",
    "b_temporal_pole": "颞叶最前端，位于颅中窝前部、蝶骨大翼后方。与边缘系统联系密切，参与情绪、社会认知和语义记忆；颞叶前部外伤（对冲伤）常累及此处。",
    "b_dorsal_fascia_of_hand": "手背的深筋膜，与伸肌支持带相续，覆盖指伸肌腱，并与腱一起构成手背腱膜。浅面的手背皮下间隙和深面的腱膜下间隙是手背感染扩散的途径。",
    "b_palmar_digital_veins": "手指掌侧的细小静脉，在指蹼处经交通支汇入指背静脉和手背静脉网。手的静脉血主要经手背浅静脉回流，所以手掌受压时不影响回流。",
    "b_dorsal_digital_arteries_of_foot": "来自足背动脉的弓状动脉和第 1 跖背动脉，每支跖背动脉在趾蹼处分为两支趾背动脉，分布于相邻两趾背面的相对缘。",
    "b_dorsal_digital_veins_of_foot": "沿趾背面两侧走行，在趾蹼处合成跖背静脉，汇入足背静脉弓，再经内侧的大隐静脉和外侧的小隐静脉回流。",
    "b_lateral_femoral_intermuscular_septum": "从阔筋膜（髂胫束深面）伸入股骨粗线外侧唇的筋膜隔，分隔股前群的股外侧肌和股后群的股二头肌。股外侧入路显露股骨时沿此隔前缘进入。",
    "b_medial_femoral_intermuscular_septum": "从阔筋膜伸入股骨粗线内侧唇的筋膜隔，分隔股前群的股内侧肌和股内侧群（收肌群），参与围成收肌管。",
    "b_plantar_digital_veins": "足趾跖侧的细小静脉，在趾蹼处汇成跖足底静脉，并有交通支连到趾背静脉。",
    "b_plantar_metatarsal_veins": "位于跖骨间隙跖侧，由趾足底静脉汇成，向后注入足底静脉弓，再经足底内、外侧静脉回流到胫后静脉。",
    "b_tendon_of_extensor_digitorum_longus": "趾长伸肌在足背分成的 4 条肌腱，经伸肌上、下支持带深面到第 2–5 趾背面，形成趾背腱膜止于中节和远节趾骨底。足背触诊时可在拇长伸肌（足）腱的外侧摸到。",
}

# chest-model parts are full length in the whole-body build: drop the old "only part shown" notes
PARTIAL_NOTE = r"(这里只显示[^。]*。|本标本只保留[^。]*。|数据的下部做了裁剪。)"
KEEP_PARTIAL = set()
ZH = {
    "b_anterior_lateral_segment_of_liver_vi": ("肝右后下段（VI 段）", "Right posterior inferior segment of liver (segment VI)",
        "肝右后叶的下段（Couinaud VI 段），位于肝右叶外下部、肝右静脉的后外侧，由肝门静脉右后支的下支供血。"),
    "b_anterior_medial_segment_of_liver_v": ("肝右前下段（V 段）", "Right anterior inferior segment of liver (segment V)",
        "肝右前叶的下段（Couinaud V 段），位于胆囊窝右侧、肝中静脉与肝右静脉之间，胆囊位于其下面。"),
    "b_left_medial_segment_of_liver_iv": ("肝左内侧段（IV 段）", "Left medial segment of liver (segment IV)",
        "肝左内叶（Couinaud IV 段），位于肝中静脉与肝圆韧带裂（镰状韧带）之间，其下部（IVb）相当于肝脏面的方叶。"),"infpha": ("膈下动脉（右）", "Inferior phrenic artery, right",
                 "在膈的主动脉裂孔稍下方起自腹主动脉（或腹腔干），沿右膈脚向外上，经下腔静脉后方到膈下面，分为前、后支分布于膈；沿途发出数支肾上腺上动脉。左膈下动脉在原始数据里没有，用示意结构补出。")}

# attachment areas of the body model: exact ids (side added by the build) -> (zh, en, role, text)
ATT_BODY = {
    "a_transverse_part_of_trapezius_muscle_o": ("斜方肌横部止点（肩峰）", "Insertion of transverse part of trapezius muscle, acromion", "i",
        "斜方肌横部在肩峰内侧缘的止点附着区。肌附着点图中红色是起点，蓝色是止点。原始数据把它标为起点，但它位于肩峰上，按教科书应是止点（横部起自第 7 颈椎和上部胸椎棘突）。"),
    "a_common_extensor_tendon_o": ("伸肌总腱起点", "Origin of common extensor tendon", "o",
        "前臂后群浅层肌（桡侧腕短伸肌、指伸肌、小指伸肌、尺侧腕伸肌）以伸肌总腱起自肱骨外上髁前面。肌附着点图中红色是起点，蓝色是止点。此处反复劳损引起肱骨外上髁炎（网球肘）。"),
    "a_common_flexor_tendon_o": ("屈肌总腱起点", "Origin of common flexor tendon", "o",
        "前臂前群浅层肌（旋前圆肌、桡侧腕屈肌、掌长肌、指浅屈肌、尺侧腕屈肌）以屈肌总腱起自肱骨内上髁前面。肌附着点图中红色是起点，蓝色是止点。此处劳损引起肱骨内上髁炎（高尔夫球肘）。"),
}

# left/right counterparts that the source names differently
ZHN = {
    "b_insular_branches_of_middle_cerebral_artery_m2_segment_l": "大脑中动脉岛叶支（M2 段）（左）",
    "b_middle_cerebral_artery_m3_segment_r": "大脑中动脉（M3 段）（右）",
}
