"""Second data chunk for specimen 1: chest wall, root of neck and posterior mediastinum structures.
Each entry: (id, [Z-Anatomy object names], group, opts, zh, en). '{s}' in a name expands to .r/.l and the id gets _r/_l."""

TOP, BOT = 1.50, 1.04          # crop planes (Blender z, metres): root of neck / upper abdomen
SIDE = {"r": "右", "l": "左"}
SIDE_EN = {"r": "right", "l": "left"}

C_ART = {"res": (3, 6)}
C_VEIN = {"res": (3, 6)}
C_NERVE = {"res": (2, 6)}

RAW = [
    # ---- bones of the shoulder girdle and the neighbouring vertebrae
    ("clav_{s}", ["Clavicle.{s}"], "chest", {"sub": 1, "dec": 0.7}, "锁骨", "Clavicle"),
    ("scap_{s}", ["Scapula.{s}"], "chest", {"sub": 0, "dec": 0.4}, "肩胛骨", "Scapula"),
    ("c7", ["Vertebra C7"], "chest", {"sub": 1, "dec": 0.55}, "第七颈椎（隆椎）", "Vertebra C7 (vertebra prominens)"),
    ("l1", ["Vertebra L1"], "chest", {"sub": 1, "dec": 0.55}, "第一腰椎", "Vertebra L1"),
    # ---- joints and ligaments of the thorax
    ("all", ["Anterior longitudinal ligament"], "lig", {"sub": 1, "ztop": TOP, "zbot": BOT}, "前纵韧带", "Anterior longitudinal ligament"),
    ("pll", ["Posterior longitudinal ligament"], "lig", {"sub": 1, "ztop": TOP, "zbot": BOT}, "后纵韧带", "Posterior longitudinal ligament"),
    ("flava", ["Ligamenta flava"], "lig", {"sub": 1, "ztop": TOP, "zbot": BOT}, "黄韧带", "Ligamenta flava"),
    ("intersp", ["Interspinous ligaments"], "lig", {"sub": 1, "ztop": TOP, "zbot": BOT}, "棘间韧带", "Interspinous ligaments"),
    ("supsp_lig", ["Supraspinous ligament"], "lig", {"sub": 1, "ztop": TOP, "zbot": BOT}, "棘上韧带", "Supraspinous ligament"),
    ("radiate_{s}", ["Radiate ligament of head of rib.{s}"], "lig", {"sub": 1}, "肋头辐状韧带", "Radiate ligament of head of rib"),
    ("intraart_{s}", ["Intra-articular ligament of head of rib.{s}"], "lig", {"sub": 1}, "肋头关节内韧带", "Intra-articular ligament of head of rib"),
    ("costotr_{s}", ["Costotransverse ligament.{s}"], "lig", {"sub": 1}, "肋横突韧带", "Costotransverse ligament"),
    ("eim_{s}", ["External intercostal membrane.{s}"], "lig", {"sub": 1}, "肋间外膜", "External intercostal membrane"),
    ("iim_{s}", ["Internal intercostal membrane.{s}"], "lig", {"sub": 1}, "肋间内膜", "Internal intercostal membrane"),
] + [
    (f"disc_{a.lower().replace('-', '')}", [f"Intervertebral disc {a}"], "lig", {"sub": 1, "dec": 0.6}, f"椎间盘 {a.replace('-', '–')}", f"Intervertebral disc {a}")
    for a in ["C7-T1"] + [f"T{i}-T{i + 1}" for i in range(1, 12)] + ["T12-L1"]
] + [
    # ---- intrinsic muscles of the thoracic wall
    ("eic_{s}", ["External intercostal muscles.{s}"], "mus_wall", {"sub": 0, "dec": 0.3}, "肋间外肌", "External intercostal muscles"),
    ("iic_{s}", ["Internal intercostal muscles.{s}"], "mus_wall", {"sub": 0, "dec": 0.3}, "肋间内肌", "Internal intercostal muscles"),
    ("inic_{s}", ["Innermost intercostal muscles.{s}"], "mus_wall", {"sub": 0, "dec": 0.3}, "肋间最内肌", "Innermost intercostal muscles"),
    ("tth_{s}", ["Transversus thoracis muscle.{s}"], "mus_wall", {"sub": 1, "dec": 0.6}, "胸横肌", "Transversus thoracis muscle"),
    ("levcb_{s}", ["Levatores breves costarum.{s}"], "mus_wall", {"sub": 0, "dec": 0.6}, "肋提肌（短）", "Levatores costarum breves"),
    ("levcl_{s}", ["Levatores longi costarum.{s}"], "mus_wall", {"sub": 0, "dec": 0.5}, "肋提肌（长）", "Levatores costarum longi"),
    ("sps_{s}", ["Serratus posterior superior muscle.{s}"], "mus_wall", {"sub": 0, "dec": 0.5}, "上后锯肌", "Serratus posterior superior muscle"),
    ("spi_{s}", ["Serratus posterior inferior muscle.{s}"], "mus_wall", {"sub": 0, "dec": 0.4}, "下后锯肌", "Serratus posterior inferior muscle"),
    # ---- superficial muscles of the chest and the shoulder girdle
    ("pmajc_{s}", ["Clavicular head of pectoralis major muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7}, "胸大肌锁骨部", "Pectoralis major, clavicular head"),
    ("pmajs_{s}", ["Sternocostal head of pectoralis major muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.6}, "胸大肌胸肋部", "Pectoralis major, sternocostal head"),
    ("pmaja_{s}", ["(Abdominal part of pectoralis major muscle).{s}"], "mus_sup", {"sub": 1, "dec": 0.7}, "胸大肌腹部", "Pectoralis major, abdominal part"),
    ("pmin_{s}", ["Pectoralis minor muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.6}, "胸小肌", "Pectoralis minor muscle"),
    ("subcl_{s}", ["Subclavius muscle.{s}"], "mus_sup", {"sub": 1}, "锁骨下肌", "Subclavius muscle"),
    ("serra_{s}", ["Serratus anterior muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.3}, "前锯肌", "Serratus anterior muscle"),
    ("trapd_{s}", ["Descending part of trapezius muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.45, "ztop": TOP + 0.04}, "斜方肌降部", "Trapezius, descending part"),
    ("trapt_{s}", ["Transverse part of trapezius muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.6}, "斜方肌横部", "Trapezius, transverse part"),
    ("trapa_{s}", ["Ascending part of trapezius muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.5}, "斜方肌升部", "Trapezius, ascending part"),
    ("lat_{s}", ["Latissimus dorsi muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.35, "zbot": BOT - 0.06}, "背阔肌", "Latissimus dorsi muscle"),
    ("rmaj_{s}", ["Rhomboid major muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.5}, "大菱形肌", "Rhomboid major muscle"),
    ("rmin_{s}", ["Rhomboid minor muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.6}, "小菱形肌", "Rhomboid minor muscle"),
    ("levsc_{s}", ["Levator scapulae.{s}"], "mus_sup", {"sub": 0, "dec": 0.6, "ztop": TOP + 0.04}, "肩胛提肌", "Levator scapulae"),
    ("scm_{s}", ["Sternocleidomastoid muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.6, "ztop": TOP + 0.04}, "胸锁乳突肌", "Sternocleidomastoid muscle"),
    ("scala_{s}", ["Scalenus anterior muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7, "ztop": TOP + 0.04}, "前斜角肌", "Scalenus anterior muscle"),
    ("scalm_{s}", ["Scalenus medius muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.6, "ztop": TOP + 0.04}, "中斜角肌", "Scalenus medius muscle"),
    ("scalp_{s}", ["Scalenus posterior muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7, "ztop": TOP + 0.04}, "后斜角肌", "Scalenus posterior muscle"),
    ("shy_{s}", ["Sternohyoid muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7, "ztop": TOP + 0.04}, "胸骨舌骨肌", "Sternohyoid muscle"),
    ("sthy_{s}", ["Sternothyroid muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7, "ztop": TOP + 0.04}, "胸骨甲状肌", "Sternothyroid muscle"),
    ("subsc_{s}", ["Subscapularis muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.6}, "肩胛下肌", "Subscapularis muscle"),
    ("supsp_{s}", ["Supraspinatus muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7}, "冈上肌", "Supraspinatus muscle"),
    ("infsp_{s}", ["Infraspinatus muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.6}, "冈下肌", "Infraspinatus muscle"),
    ("tmaj_{s}", ["Teres major muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7}, "大圆肌", "Teres major muscle"),
    ("recta_{s}", ["Rectus abdominis muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.35, "zbot": BOT - 0.04}, "腹直肌（上部）", "Rectus abdominis muscle (upper part)"),
    ("eao_{s}", ["External abdominal oblique muscle.{s}"], "mus_sup", {"sub": 0, "dec": 0.3, "zbot": BOT - 0.04}, "腹外斜肌（上部）", "External abdominal oblique (upper part)"),
    # ---- deep muscles of the back (thoracic part)
    ("iliot_{s}", ["Iliocostalis thoracis muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.5}, "胸髂肋肌", "Iliocostalis thoracis muscle"),
    ("iliol_{s}", ["Iliocostalis lumborum muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.4, "zbot": BOT - 0.04}, "腰髂肋肌（上部）", "Iliocostalis lumborum (upper part)"),
    ("longt_{s}", ["Longissimus thoracis muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.4, "zbot": BOT - 0.04}, "胸最长肌", "Longissimus thoracis muscle"),
    ("spint_{s}", ["Spinalis thoracis muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.5}, "胸棘肌", "Spinalis thoracis muscle"),
    ("semist_{s}", ["Semispinalis thoracis muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.5}, "胸半棘肌", "Semispinalis thoracis muscle"),
    ("multit_{s}", ["Multifidus thoracis muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.5}, "胸多裂肌", "Multifidus thoracis muscle"),
    ("rot_{s}", ["Rotatores.{s}"], "mus_back", {"sub": 0, "dec": 0.5, "ztop": TOP, "zbot": BOT}, "回旋肌", "Rotatores"),
    # ---- arteries of the chest wall and root of the neck
    ("rsa", ["Right subclavian artery"], "art2", {"res": (4, 8)}, "右锁骨下动脉", "Right subclavian artery"),
    ("rcca", ["Right common carotid artery"], "art2", {"res": (4, 8), "ztop": TOP}, "右颈总动脉", "Right common carotid artery"),
    ("verta_{s}", ["Vertebral artery.{s}"], "art2", dict(C_ART, ztop=TOP), "椎动脉", "Vertebral artery"),
    ("tct_{s}", ["Thyrocervical trunk.{s}"], "art2", C_ART, "甲状颈干", "Thyrocervical trunk"),
    ("ita_{s}", ["Inferior thyroid artery.{s}"], "art2", dict(C_ART, ztop=TOP), "甲状腺下动脉", "Inferior thyroid artery"),
    ("tca_{s}", ["Transverse cervical artery.{s}"], "art2", C_ART, "颈横动脉", "Transverse cervical artery"),
    ("tcas_{s}", ["(Superficial branch of transverse cervical artery).{s}"], "art2", dict(C_ART, ztop=TOP + 0.04), "颈横动脉浅支", "Superficial branch of transverse cervical artery"),
    ("tcad_{s}", ["(Deep branch of transverse cervical artery).{s}"], "art2", C_ART, "颈横动脉深支（肩胛背动脉）", "Deep branch of transverse cervical artery"),
    ("ssa_{s}", ["Suprascapular artery.{s}"], "art2", C_ART, "肩胛上动脉", "Suprascapular artery"),
    ("cct_{s}", ["Costocervical trunk.{s}"], "art2", C_ART, "肋颈干", "Costocervical trunk"),
    ("dca_{s}", ["Deep cervical artery.{s}"], "art2", dict(C_ART, ztop=TOP), "颈深动脉", "Deep cervical artery"),
    ("sia_{s}", ["Supreme intercostal artery.{s}"], "art2", C_ART, "最上肋间动脉", "Supreme intercostal artery"),
    ("pia1_{s}", ["First posterior intercostal artery.{s}"], "art2", C_ART, "第一肋间后动脉", "First posterior intercostal artery"),
    ("pia2_{s}", ["Second posterior intercostal artery.{s}"], "art2", C_ART, "第二肋间后动脉", "Second posterior intercostal artery"),
    ("pia_{s}", ["Posterior intercostal arteries.{s}"], "art2", C_ART, "第三至十一肋间后动脉", "Posterior intercostal arteries (3rd–11th)"),
    ("subca_{s}", ["Subcostal artery.{s}"], "art2", C_ART, "肋下动脉", "Subcostal artery"),
    ("itha_{s}", ["Internal thoracic artery.{s}"], "art2", C_ART, "胸廓内动脉", "Internal thoracic artery"),
    ("mpa_{s}", ["Musculophrenic artery.{s}"], "art2", C_ART, "肌膈动脉", "Musculophrenic artery"),
    ("sea_{s}", ["Superior epigastric artery.{s}"], "art2", dict(C_ART, zbot=BOT - 0.04), "腹壁上动脉", "Superior epigastric artery"),
    ("supha", ["Superior phrenic arteries"], "art2", C_ART, "膈上动脉", "Superior phrenic arteries"),
    ("infpha", ["Inferior phrenic artery"], "art2", dict(C_ART, zbot=BOT - 0.04), "膈下动脉", "Inferior phrenic artery"),
    ("axa_{s}", ["Axillary artery.{s}"], "art2", {"res": (4, 8)}, "腋动脉", "Axillary artery"),
    ("taa_{s}", ["Thoraco-acromial artery.{s}"], "art2", C_ART, "胸肩峰动脉", "Thoraco-acromial artery"),
    ("taap_{s}", ["Pectoral branches of thoraco-acromial artery.{s}"], "art2", C_ART, "胸肩峰动脉胸肌支", "Pectoral branches of thoraco-acromial artery"),
    ("lta_{s}", ["Lateral thoracic artery.{s}"], "art2", dict(C_ART, zbot=BOT - 0.04), "胸外侧动脉", "Lateral thoracic artery"),
    ("subsa_{s}", ["Subscapular artery.{s}"], "art2", C_ART, "肩胛下动脉", "Subscapular artery"),
    ("csa_{s}", ["Circumflex scapular artery.{s}"], "art2", C_ART, "旋肩胛动脉", "Circumflex scapular artery"),
    ("tda_{s}", ["Thoracodorsal artery.{s}"], "art2", C_ART, "胸背动脉", "Thoracodorsal artery"),
    # ---- veins
    ("rsv", ["Right subclavian vein"], "vein2", {"res": (4, 8)}, "右锁骨下静脉", "Right subclavian vein"),
    ("lsv", ["Left subclavian vein"], "vein2", {"res": (4, 8)}, "左锁骨下静脉", "Left subclavian vein"),
    ("ijv_{s}", ["Internal jugular vein.{s}"], "vein2", {"res": (4, 8), "ztop": TOP}, "颈内静脉", "Internal jugular vein"),
    ("ejv_{s}", ["External jugular vein.{s}"], "vein2", dict(C_VEIN, ztop=TOP), "颈外静脉", "External jugular vein"),
    ("ajv_{s}", ["Anterior jugular vein.{s}"], "vein2", dict(C_VEIN, ztop=TOP), "颈前静脉", "Anterior jugular vein"),
    ("vertv_{s}", ["Vertebral vein.{s}"], "vein2", dict(C_VEIN, ztop=TOP), "椎静脉", "Vertebral vein"),
    ("ithv_{s}", ["Internal thoracic veins.{s}"], "vein2", C_VEIN, "胸廓内静脉", "Internal thoracic veins"),
    ("mpv_{s}", ["Musculophrenic veins.{s}"], "vein2", C_VEIN, "肌膈静脉", "Musculophrenic veins"),
    ("sev_{s}", ["Superior epigastric veins.{s}"], "vein2", dict(C_VEIN, zbot=BOT - 0.04), "腹壁上静脉", "Superior epigastric veins"),
    ("hazy", ["Hemi-azygos vein"], "vein2", {"res": (3, 8), "zbot": BOT - 0.04}, "半奇静脉", "Hemi-azygos vein"),
    ("ahazy", ["Accessory hemi-azygos vein"], "vein2", {"res": (3, 8)}, "副半奇静脉", "Accessory hemi-azygos vein"),
    ("lsiv", ["Left superior intercostal vein"], "vein2", C_VEIN, "左肋间上静脉", "Left superior intercostal vein"),
    ("rsiv", ["Right superior intercostal vein"], "vein2", C_VEIN, "右肋间上静脉", "Right superior intercostal vein"),
    ("lscv", ["Left subcostal vein"], "vein2", C_VEIN, "左肋下静脉", "Left subcostal vein"),
    ("rscv", ["Right subcostal vein"], "vein2", C_VEIN, "右肋下静脉", "Right subcostal vein"),
    ("lalv", ["Left ascending lumbar vein"], "vein2", dict(C_VEIN, zbot=BOT - 0.04), "左腰升静脉（上部）", "Left ascending lumbar vein (upper part)"),
    ("ralv", ["Right ascending lumbar vein"], "vein2", dict(C_VEIN, zbot=BOT - 0.04), "右腰升静脉（上部）", "Right ascending lumbar vein (upper part)"),
    ("rsphv", ["Right superior phrenic vein"], "vein2", C_VEIN, "右膈上静脉", "Right superior phrenic vein"),
    ("axv_{s}", ["Axillary vein.{s}"], "vein2", {"res": (4, 8)}, "腋静脉", "Axillary vein"),
    ("ltv_{s}", ["Lateral thoracic vein.{s}"], "vein2", dict(C_VEIN, zbot=BOT - 0.04), "胸外侧静脉", "Lateral thoracic vein"),
    ("subsv_{s}", ["Subscapular vein.{s}"], "vein2", C_VEIN, "肩胛下静脉", "Subscapular vein"),
    ("csv_{s}", ["Circumflex scapular vein.{s}"], "vein2", C_VEIN, "旋肩胛静脉", "Circumflex scapular vein"),
    ("tdv_{s}", ["Thoracodorsal vein.{s}"], "vein2", C_VEIN, "胸背静脉", "Thoracodorsal vein"),
    ("ssv_{s}", ["Suprascapular vein.{s}"], "vein2", C_VEIN, "肩胛上静脉", "Suprascapular vein"),
    # ---- nerves and spinal cord
    ("icn_{s}", ["Intercostal nerves.{s}"], "nerve", C_NERVE, "肋间神经", "Intercostal nerves"),
    ("symt_{s}", ["Sympathetic trunk.{s}"], "nerve", dict(C_NERVE, ztop=TOP, zbot=BOT - 0.04), "交感干", "Sympathetic trunk"),
    ("symg_{s}", ["Ganglia of sympathetic trunk.{s}"], "nerve", {"sub": 1, "ztop": TOP, "zbot": BOT - 0.04}, "交感干神经节", "Ganglia of sympathetic trunk"),
    ("symn_{s}", ["Sympathetic nerves.{s}"], "nerve", dict(C_NERVE, zbot=BOT - 0.04), "交感干的分支（内脏神经）", "Sympathetic nerves"),
    ("aroot_{s}", ["Anterior root of spinal nerve.{s}"], "nerve", dict(C_NERVE, ztop=TOP, zbot=BOT - 0.02), "脊神经前根", "Anterior root of spinal nerve"),
    ("proot_{s}", ["Posterior root of spinal nerve.{s}"], "nerve", dict(C_NERVE, ztop=TOP, zbot=BOT - 0.02), "脊神经后根", "Posterior root of spinal nerve"),
    ("sgang_{s}", ["Spinal ganglion.{s}"], "nerve", {"sub": 1, "ztop": TOP, "zbot": BOT - 0.02}, "脊神经节", "Spinal ganglion"),
    ("cord", ["White matter of spinal cord"], "nerve", {"sub": 1, "ztop": TOP, "zbot": BOT - 0.02}, "脊髓", "Spinal cord"),
    ("dura", ["Spinal dura"], "nerve", {"sub": 0, "dec": 0.25, "ztop": TOP, "zbot": BOT - 0.02}, "硬脊膜", "Spinal dura mater"),
    ("bpr_{s}", ["Roots of brachial plexus.{s}"], "nerve", dict(C_NERVE, ztop=TOP + 0.04), "臂丛的根", "Roots of brachial plexus"),
    ("bpts_{s}", ["Superior trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛上干", "Superior trunk of brachial plexus"),
    ("bptm_{s}", ["Middle trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛中干", "Middle trunk of brachial plexus"),
    ("bpti_{s}", ["Inferior trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛下干", "Inferior trunk of brachial plexus"),
    ("bpdsa_{s}", ["Anterior division of superior trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛上干前股", "Anterior division of superior trunk"),
    ("bpdma_{s}", ["Anterior division of middle trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛中干前股", "Anterior division of middle trunk"),
    ("bpdia_{s}", ["Anterior division of inferior trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛下干前股", "Anterior division of inferior trunk"),
    ("bpdsp_{s}", ["Posterior division of superior trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛上干后股", "Posterior division of superior trunk"),
    ("bpdmp_{s}", ["Posterior division of middle trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛中干后股", "Posterior division of middle trunk"),
    ("bpdip_{s}", ["Posterior division of inferior trunk of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛下干后股", "Posterior division of inferior trunk"),
    ("bpcp_{s}", ["Posterior cord of brachial plexus.{s}"], "nerve", C_NERVE, "臂丛后束", "Posterior cord of brachial plexus"),
    ("ltn_{s}", ["Long thoracic nerve.{s}"], "nerve", C_NERVE, "胸长神经", "Long thoracic nerve"),
    ("mpn_{s}", ["Medial pectoral nerve.{s}"], "nerve", C_NERVE, "胸内侧神经", "Medial pectoral nerve"),
    ("lpn_{s}", ["Lateral pectoral nerve.{s}"], "nerve", C_NERVE, "胸外侧神经", "Lateral pectoral nerve"),
    ("tdn_{s}", ["Thoracodorsal nerve.{s}"], "nerve", C_NERVE, "胸背神经", "Thoracodorsal nerve"),
    ("subcn_{s}", ["Subclavian nerve.{s}"], "nerve", C_NERVE, "锁骨下肌神经", "Nerve to subclavius"),
    ("dsn_{s}", ["Dorsal scapular nerve.{s}"], "nerve", C_NERVE, "肩胛背神经", "Dorsal scapular nerve"),
    ("ssn_{s}", ["Suprascapular nerve.{s}"], "nerve", C_NERVE, "肩胛上神经", "Suprascapular nerve"),
    ("usn_{s}", ["Superior subscapular nerve.{s}"], "nerve", C_NERVE, "肩胛下神经（上支）", "Upper subscapular nerve"),
    ("lsn_{s}", ["Inferior subscapular nerve.{s}"], "nerve", C_NERVE, "肩胛下神经（下支）", "Lower subscapular nerve"),
    # ---- lymph nodes
    ("ln_bc", ["Brachiocephalic nodes"], "lymph", {"sub": 1}, "头臂淋巴结", "Brachiocephalic nodes"),
    ("ln_tbs", ["Superior tracheobronchial nodes"], "lymph", {"sub": 1}, "气管支气管上淋巴结", "Superior tracheobronchial nodes"),
    ("ln_tbi", ["Inferior tracheobronchial nodes"], "lymph", {"sub": 1}, "气管支气管下淋巴结（隆嵴下淋巴结）", "Inferior tracheobronchial (subcarinal) nodes"),
    ("ln_pt", ["Paratracheal thoracic nodes"], "lymph", {"sub": 1}, "气管旁淋巴结", "Paratracheal nodes"),
    ("ln_ip", ["Intrapulmonary nodes"], "lymph", {"sub": 1}, "肺淋巴结", "Intrapulmonary nodes"),
    ("ln_jo", ["Juxta-oesophageal nodes"], "lymph", {"sub": 1}, "食管旁淋巴结", "Juxta-oesophageal nodes"),
    ("ln_pv", ["Prevertebral nodes"], "lymph", {"sub": 1}, "椎前淋巴结", "Prevertebral nodes"),
    ("ln_lpc", ["Lateral pericardial nodes"], "lymph", {"sub": 1}, "心包外侧淋巴结", "Lateral pericardial nodes"),
    ("ln_ppc", ["Prepericardial nodes"], "lymph", {"sub": 1}, "心包前淋巴结", "Prepericardial nodes"),
    ("ln_ps_{s}", ["Parasternal nodes.{s}"], "lymph", {"sub": 1}, "胸骨旁淋巴结", "Parasternal nodes"),
    ("ln_ic_{s}", ["Intercostal nodes.{s}"], "lymph", {"sub": 1}, "肋间淋巴结", "Intercostal nodes"),
    ("ln_sd", ["Superior diaphragmatic nodes"], "lymph", {"sub": 1}, "膈上淋巴结", "Superior diaphragmatic nodes"),
    ("ln_az", ["Node of arch of azygos vein"], "lymph", {"sub": 1}, "奇静脉弓淋巴结", "Node of arch of azygos vein"),
    ("ln_la", ["Node of ligamentum arteriosum"], "lymph", {"sub": 1}, "动脉韧带淋巴结", "Node of ligamentum arteriosum"),
    ("ln_scl_{s}", ["Supraclavicular nodes.{s}"], "lymph", {"sub": 1}, "锁骨上淋巴结", "Supraclavicular nodes"),
    ("ln_dlc_{s}", ["Inferior deep lateral cervical nodes.{s}"], "lymph", {"sub": 1}, "颈外侧下深淋巴结", "Inferior deep lateral cervical nodes"),
    ("ln_icl_{s}", ["Infraclavicular nodes.{s}"], "lymph", {"sub": 1}, "锁骨下淋巴结", "Infraclavicular nodes"),
    ("ln_ipc_{s}", ["Interpectoral nodes.{s}"], "lymph", {"sub": 1}, "胸肌间淋巴结", "Interpectoral nodes"),
    ("ln_axa_{s}", ["Apical axillary nodes.{s}"], "lymph", {"sub": 1}, "腋尖淋巴结", "Apical axillary nodes"),
    ("ln_axc_{s}", ["Central axillary nodes.{s}"], "lymph", {"sub": 1}, "中央淋巴结（腋淋巴结）", "Central axillary nodes"),
    ("ln_axp_{s}", ["Anterior axillary nodes.{s}"], "lymph", {"sub": 1}, "胸肌淋巴结（腋淋巴结前群）", "Anterior (pectoral) axillary nodes"),
    # ---- visceral
    ("thyroid", ["Thyroid gland"], "medi", {"sub": 1}, "甲状腺", "Thyroid gland"),
]


def expand():
    S, NAMES = [], {}
    for pid, names, grp, opt, zh, en in RAW:
        if "{s}" in pid:
            for s in ("r", "l"):
                i = pid.format(s=s)
                S.append((i, [n.format(s=s) for n in names], grp, dict(opt)))
                NAMES[i] = (f"{zh}（{SIDE[s]}）", f"{en}, {SIDE_EN[s]}")
        else:
            S.append((pid, list(names), grp, dict(opt)))
            NAMES[pid] = (zh, en)
    return S, NAMES


EXT_GROUPS = {"lig", "mus_wall", "mus_sup", "mus_back", "art2", "vein2", "nerve", "lymph"}


# ---------------------------------------------------------------- round 3: surface, fasciae, attachments and the rest
C_LINE = {"lines": True}
RAW3 = [
    # neck-root muscles and nerves
    ("platy_{s}", ["Platysma.{s}"], "mus_sup", {"sub": 0, "dec": 0.6, "ztop": TOP + 0.04}, "颈阔肌", "Platysma"),
    ("omohy_{s}", ["Omohyoid muscle.{s}"], "mus_sup", {"sub": 1, "dec": 0.7, "ztop": TOP + 0.04}, "肩胛舌骨肌", "Omohyoid muscle"),
    ("lcolli_{s}", ["Longus colli muscle.{s}"], "mus_back", {"sub": 0, "dec": 0.6, "ztop": TOP + 0.02}, "颈长肌", "Longus colli muscle"),
    ("accn_{s}", ["Accessory nerve (XI).{s}"], "nerve", dict(C_NERVE, ztop=TOP + 0.04), "副神经", "Accessory nerve (XI)"),
    ("axn_{s}", ["Axillary nerve.{s}"], "nerve", C_NERVE, "腋神经", "Axillary nerve"),
    ("hornA", ["Anterior horn of spinal cord"], "nerve", {"sub": 1, "ztop": TOP, "zbot": BOT - 0.02}, "脊髓灰质前角", "Anterior horn of spinal cord"),
    ("hornP", ["Posterior horn of spinal cord"], "nerve", {"sub": 1, "ztop": TOP, "zbot": BOT - 0.02}, "脊髓灰质后角", "Posterior horn of spinal cord"),
    # larynx and neck vertebra at the thoracic inlet
    ("thycart", ["Thyroid cartilage"], "air", {"sub": 1, "dec": 0.6}, "甲状软骨", "Thyroid cartilage"),
    ("cricoid", ["Cricoid cartilage"], "air", {"sub": 1}, "环状软骨", "Cricoid cartilage"),
    ("c6", ["Vertebra C6"], "chest", {"sub": 1, "dec": 0.55}, "第六颈椎", "Vertebra C6"),
    # cervical lymph nodes near the inlet
    ("ln_ptc", ["Paratracheal cervical nodes"], "lymph", {"sub": 1}, "颈部气管旁淋巴结", "Paratracheal cervical nodes"),
    ("ln_pre_{s}", ["Pretracheal nodes.{s}"], "lymph", {"sub": 1}, "气管前淋巴结", "Pretracheal nodes"),
    ("ln_aij_{s}", ["Anterior inferior jugular nodes.{s}"], "lymph", {"sub": 1}, "颈前下深淋巴结", "Anterior inferior jugular nodes"),
    # fasciae
    ("fas_pec_{s}", ["Pectoral fascia.{s}"], "fascia", {"sub": 1}, "胸肌筋膜", "Pectoral fascia"),
    ("fas_cp_{s}", ["Clavipectoral fascia.{s}"], "fascia", {"sub": 1}, "锁胸筋膜", "Clavipectoral fascia"),
    ("fas_dia", ["Diaphragmatic fascia"], "fascia", {"sub": 1}, "膈筋膜", "Diaphragmatic fascia"),
    ("fas_tlp_{s}", ["Posterior layer of thoracolumbar fascia.{s}"], "fascia", {"sub": 1, "zbot": BOT - 0.06}, "胸腰筋膜后层", "Posterior layer of thoracolumbar fascia"),
    ("fas_tlm_{s}", ["Middle layer of thoracolumbar fascia.{s}"], "fascia", {"sub": 1, "zbot": BOT - 0.06}, "胸腰筋膜中层", "Middle layer of thoracolumbar fascia"),
    ("fas_cerv_{s}", ["Superficial investing cervical fascia.{s}"], "fascia", {"sub": 1, "ztop": TOP + 0.04}, "颈筋膜浅层（封套筋膜）", "Investing layer of cervical fascia"),
    # nucleus pulposus
] + [
    (f"np_{a.lower().replace('-', '')}", [f"Nucleus pulposus {a}"], "lig", {"sub": 1}, f"髓核 {a.replace('-', '–')}", f"Nucleus pulposus {a}")
    for a in ["C7-T1"] + [f"T{i}-T{i + 1}" for i in range(1, 12)] + ["T12-L1"]
] + [
    # surface regions and reference lines
    ("reg_pec_{s}", ["Pectoral region.{s}"], "surface", {"sub": 1}, "胸肌区", "Pectoral region"),
    ("reg_mam_{s}", ["Mammary region.{s}"], "surface", {"sub": 1}, "乳房区", "Mammary region"),
    ("reg_pst_{s}", ["Presternal region.{s}"], "surface", {"sub": 1}, "胸骨前区", "Presternal region"),
    ("reg_icf_{s}", ["Infraclavicular fossa.{s}"], "surface", {"sub": 1}, "锁骨下窝", "Infraclavicular fossa"),
    ("reg_lat_{s}", ["Lateral region of thorax.{s}"], "surface", {"sub": 1}, "胸外侧区", "Lateral region of thorax"),
    ("reg_scp_{s}", ["Scapular region.{s}"], "surface", {"sub": 1}, "肩胛区", "Scapular region"),
    ("reg_isc_{s}", ["Infrascapular region.{s}"], "surface", {"sub": 1}, "肩胛下区", "Infrascapular region"),
    ("reg_vert_{s}", ["Vertebral region.{s}"], "surface", {"sub": 1, "ztop": TOP + 0.04, "zbot": BOT - 0.06}, "脊柱区（胸段）", "Vertebral region"),
    ("reg_gsf_{s}", ["Greater supraclavicular fossa.{s}"], "surface", {"sub": 1}, "锁骨上大窝", "Greater supraclavicular fossa"),
    ("reg_scm_{s}", ["Sternocleidomastoid region.{s}"], "surface", {"sub": 1, "ztop": TOP + 0.04}, "胸锁乳突肌区", "Sternocleidomastoid region"),
    ("reg_hyp_{s}", ["Hypochondriac region.{s}"], "surface", {"sub": 1, "zbot": BOT - 0.06}, "季肋区", "Hypochondriac region"),
    ("line_am", ["Anterior median line"], "surface", dict(C_LINE, ztop=TOP + 0.06, zbot=BOT - 0.08), "前正中线", "Anterior median line"),
    ("line_pm", ["Posterior median line"], "surface", dict(C_LINE, ztop=TOP + 0.06, zbot=BOT - 0.08), "后正中线", "Posterior median line"),
    ("line_st_{s}", ["Sternal line.{s}"], "surface", C_LINE, "胸骨线", "Sternal line"),
    ("line_ps_{s}", ["Parasternal line.{s}"], "surface", C_LINE, "胸骨旁线", "Parasternal line"),
    ("line_mc_{s}", ["Midclavicular line.{s}"], "surface", dict(C_LINE, zbot=BOT - 0.08), "锁骨中线", "Midclavicular line"),
    ("line_mam_{s}", ["Mamillary line.{s}"], "surface", C_LINE, "乳头线", "Mamillary line"),
    # organs below the diaphragm (context)
    ("liver", ["Liver"], "abd", {"sub": 1, "dec": 0.5}, "肝", "Liver"),
    ("stomach", ["Stomach"], "abd", {"sub": 1, "dec": 0.5}, "胃", "Stomach"),
    ("spleen", ["Spleen"], "abd", {"sub": 1}, "脾", "Spleen"),
]
RAW += RAW3

# muscle attachment areas: 'Muscle name.<o|e><n><l|r>' objects in the Muscular insertions collection
ATT_ZH = {
    "(Abdominal part of pectoralis major muscle)": "胸大肌腹部", "Ascending part of trapezius muscle": "斜方肌升部",
    "Clavicular part of deltoid muscle": "三角肌锁骨部", "Coracobrachialis muscle": "喙肱肌", "Descending part of trapezius muscle": "斜方肌降部",
    "Diaphragm": "膈", "External abdominal oblique muscle": "腹外斜肌", "Infraspinatus muscle": "冈下肌",
    "Internal abdominal oblique muscle": "腹内斜肌", "Latissimus dorsi muscle": "背阔肌", "Levator scapulae": "肩胛提肌",
    "Levatores longi costarum": "肋提肌（长）", "Long head of biceps brachii": "肱二头肌长头", "Longissimus thoracis muscle": "胸最长肌",
    "Omohyoid muscle": "肩胛舌骨肌", "Pectoralis major muscle": "胸大肌", "Pectoralis minor muscle": "胸小肌",
    "Rectus abdominis muscle": "腹直肌", "Rhomboid major muscle": "大菱形肌", "Rhomboid minor muscle": "小菱形肌",
    "Scalenus anterior muscle": "前斜角肌", "Scalenus medius muscle": "中斜角肌", "Scalenus posterior muscle": "后斜角肌",
    "Scapular spinal part of deltoid muscle": "三角肌肩胛冈部", "Serratus anterior muscle": "前锯肌",
    "Serratus posterior inferior muscle": "下后锯肌", "Serratus posterior superior muscle": "上后锯肌",
    "Short head of biceps brachii": "肱二头肌短头", "Sternocleidomastoid muscle": "胸锁乳突肌",
    "Sternocostal head of pectoralis major muscle": "胸大肌胸肋部", "Sternohyoid muscle": "胸骨舌骨肌",
    "Subclavius muscle": "锁骨下肌", "Subscapularis muscle": "肩胛下肌", "Supraspinatus muscle": "冈上肌",
    "Teres major muscle": "大圆肌", "Teres minor muscle": "小圆肌", "Transversus thoracis muscle": "胸横肌",
}


def slug(s):
    import re
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("muscle", "").replace("part of", "").replace("of", ""))[:18]


def attachments(objnames):
    """group attachment objects by muscle, origin/insertion and side"""
    import re
    groups = {}
    for n in objnames:
        m = re.match(r"^(.*)\.([oe])(\d*)([lr])$", n)
        if not m or m.group(1) not in ATT_ZH:
            continue
        mus, kind, _, side = m.groups()
        pid = f"att_{slug(mus)}_{kind}_{side}"
        groups.setdefault(pid, (mus, kind, side, []))[3].append(n)
    S, NAMES = [], {}
    for pid, (mus, kind, side, names) in sorted(groups.items()):
        S.append((pid, sorted(names), "attach", {"sub": 0}))
        zh = ATT_ZH[mus] + ("起点" if kind == "o" else "止点")
        NAMES[pid] = (f"{zh}（{SIDE[side]}）", f"{'Origin' if kind == 'o' else 'Insertion'} of {mus.strip('()').lower()}, {SIDE_EN[side]}")
    return S, NAMES


EXT_GROUPS |= {"fascia", "surface", "abd", "attach"}
