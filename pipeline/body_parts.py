"""Whole-body parts: every Z-Anatomy structure that the chest export does not already use.

classify(inv, used) -> list of dict(id, names, group, region, chunk, opts, en, side)
  inv  : inventory from dump_names.py (name, type, path, nv, bbox)
  used : set of object names already exported by the chest pipeline
Groups are fine-grained (manifest "group"); COARSE maps them to the tree/visibility group.
"""
import re

SYS = {"1": "bone", "2": "att", "3": "joint", "4": "mus", "5": "vessel", "6": "lymph", "7": "neuro", "8": "visc", "9": "surf"}
SKIP_NAMES = {"Skeletal system", "Muscular system", "Joints", "Visceral systems", "Lymphoid organs", "Nervous system & Sense organs",
              "Cardiovascular system", "Muscular insertions", "Regions of human body", "?x", "Equator of eyeball", "Meridians of eyeball",
              "Lymph node"}

# ---------------------------------------------------------------- regions
def region_of(o, base, sysk):
    mn, mx = o["mn"], o["mx"]
    cx, cy, cz = [(a + b) / 2 for a, b in zip(mn, mx)]
    ax = abs(cx)
    n = base.lower()
    if sysk == "neuro" and is_cns(base):
        return "cns"
    if re.search(r"antihelix|auricle|\bhelix|tragus|concha", n):      # "crura of antihelix" must not fall into the leg (crus) rule
        return "head"
    if re.search(r"(superior|inferior) tarsus|tarsal gland|palpebr", n):  # eyelid tarsal plates are not foot bones
        return "head"
    if re.search(r"glute|piriformis|gemellus|obturator internus|obturator externus|quadratus femoris|tensor fasciae|iliacus|psoas|iliopsoas|"
                 r"iliopectineal|trochanteric|sciatic bursa|bursa of piriformis|intermuscular gluteal", n):
        return "ll"
    if re.search(r"femur|femor|patell|tibi|fibul|popl|crur|calcan|talus|tars|metatars|of foot|hallu|plantar|sural|saphenous|genicul|knee|"
                 r"menisc|cruciate|ankle|malleol|thigh|leg\b|of leg|sartorius|gracilis|adductor (longus|brevis|magnus|minimus)|vastus|rectus femoris|"
                 r"semimembr|semitend|biceps femoris|pectineus|soleus|gastrocn|plantaris|sciatic nerve|fascia lata|iliotibial|cuneiform|cuboid|navicular|"
                 r"heel|sole|dorsum of foot|anserine|hip joint|acetabul|ischiofemoral|pubofemoral|iliofemoral|zona orbicularis|head of femur|dorsalis pedis", n):
        return "ll"
    if re.search(r"humer|radi(us|al)|uln|carp|metacarp|of hand|pollic|digiti minimi of hand|palm|cubit|brachi|antebrach|elbow|wrist|forearm|"
                 r"\barm\b|of arm|deltoid|biceps brachii|triceps|anconeus|coracobrach|supinator|pronator|axillary nerve|musculocutaneous|median nerve|"
                 r"cephalic|basilic|glenohumeral|glenoid|subacromial|acromial bursa|teres minor|indicis|subdeltoid|scaphoid|lunate|triquetrum|pisiform|"
                 r"trapezi(um|oid)|capitate|hamate|interosse.*hand|lumbrical.*hand|retinaculum of wrist|synovial sheaths of digits|cruciform part", n):
        if "teres minor" in n or ax > 0.13:
            return "ul"
    if ax > 0.165 and cz > 0.6:
        return "ul"
    if cz < 0.80 and ax > 0.03:
        return "ll"
    if cz > 1.52:
        return "head"
    if cz > 1.40:
        if sysk == "mus" and re.search(r"splenius|longissimus|iliocostalis|semispinalis|spinalis|multifidus|interspinales|rectus posterior|obliquus", n):
            return "back"
        return "head"
    if sysk == "mus" and re.search(r"multifidus|interspinales|intertransversarii|thoracolumbar|spinalis|longissimus|iliocostalis|splenius|semispinalis", n):
        return "back"
    if cz > 1.17:
        return "thx"
    if cz > 0.965:
        return "abd"
    return "pel"


CNS_RX = re.compile(r"gyr|sulc|lobule|\bpole\b|ventricle|nucleus|nuclei|amygdal|mamillary|geniculate|commissure|tract|fasciculus|collicul|peduncle|"
                    r"vermis|culmen|declive|flocculus|tonsil of cerebellum|lingula of cerebellum|central lobule|\bpons\b|medulla|midbrain|thalam|hippocamp|"
                    r"fornix|corpus callosum|septum pellucidum|choroid plexus|falx|tentorium|aqueduct|central canal|insula|cuneus|putamen|globus pallidus|"
                    r"caudate|lentiform|habenula|stria |olive|pyramid of medulla|white matter|cauda equina|temporal plane|interpeduncular|reticular process|"
                    r"intermediate substance|lat_fis|operc|triangular part|orbital part of|base of peduncle|hypophysis|pineal|optic chiasm|optic tract|"
                    r"wing of central|biventral|gracile lobule|semilunar|quadrangular lobule", re.I)


def is_cns(base):
    return bool(CNS_RX.search(base)) and not re.search(r"nerve|branch", base, re.I)


# ---------------------------------------------------------------- muscle layers
L = {
 # upper limb
 "ul_sh": r"deltoid muscle|teres minor",
 "ul_arm_a": r"biceps brachii|coracobrachialis|brachialis muscle",
 "ul_arm_p": r"triceps brachii|anconeus",
 "ul_fa_a1": r"pronator teres|flexor carpi radialis|palmaris longus|flexor carpi ulnaris|brachioradialis",
 "ul_fa_a2": r"flexor digitorum superficialis",
 "ul_fa_a3": r"flexor digitorum profundus|flexor pollicis longus|pronator quadratus",
 "ul_fa_p1": r"extensor carpi radialis|extensor digitorum$|extensor digiti minimi|extensor carpi ulnaris",
 "ul_fa_p2": r"supinator|abductor pollicis longus|extensor pollicis|extensor indicis",
 "ul_hand": r"pollicis brevis|opponens pollicis|adductor pollicis|of hand|lumbrical muscles of hand|palmar interossei",
 # lower limb
 "ll_hip_a": r"iliacus muscle|psoas major",
 "ll_hip_p": r"gluteus|tensor fasciae latae|piriformis muscle|obturator internus|obturator externus|gemellus|quadratus femoris",
 "ll_th_a": r"sartorius|rectus femoris|vastus",
 "ll_th_m": r"pectineus|adductor (longus|brevis|magnus|minimus)|gracilis",
 "ll_th_p": r"biceps femoris|semitendinosus|semimembranosus muscle",
 "ll_leg_a": r"tibialis anterior muscle|extensor hallucis longus|extensor digitorum longus|fibularis tertius",
 "ll_leg_l": r"fibularis (longus|brevis) muscle",
 "ll_leg_p1": r"gastrocnemius$|head of gastrocnemius|soleus|plantaris muscle|calcaneal tendon",
 "ll_leg_p2": r"popliteus|flexor digitorum longus|flexor hallucis longus|tibialis posterior muscle",
 "ll_foot": r"extensor (digitorum|hallucis) brevis|abductor hallucis|flexor hallucis brevis|adductor hallucis|of foot|flexor digitorum brevis|quadratus plantae|plantar interossei",
 # head and neck
 "hd_face": r"frontalis|occipitalis|temporoparietalis|epicranial|orbicularis oculi|corrugator|procerus|nasalis|depressor septi|levator labii|"
            r"levator nasolabialis|zygomaticus|risorius|levator anguli|depressor anguli|depressor labii|mentalis|orbicularis oris|bucinator",
 "hd_mast": r"masseter|temporalis muscle|pterygoid|masseteric fascia|temporal fascia",
 "hd_eye": r"^(superior|inferior|medial|lateral) rectus muscle$|^(superior|inferior) oblique muscle$|levator palpebrae|common tendinous ring|trochlea of superior|tarsus$",
 "hd_hyoid": r"digastric|stylohyoid muscle|mylohyoid|geniohyoid|thyrohyoid muscle",
 "hd_deep": r"longus capitis|rectus anterior capitis|rectus lateralis capitis",
 "hd_visc": r"glossus|pharyngeal constrictor|stylopharyngeus|palatopharyngeus|arytenoid|cricothyroid|thyro-arytenoid|crico-arytenoid",
 # back
 "bk_sub": r"rectus posterior|obliquus (inferior|superior) capitis",
 "bk_neck": r"splenius|longissimus capitis|longissimus colli|iliocostalis colli|semispinalis colli|spinalis c|multifidus colli|interspinales colli",
 "bk_lumb": r"multifidus lumborum|interspinales (lumborum|thoracis)|intertransversarii|thoracolumbar",
 # trunk walls
 "ab_wall": r"internal abdominal oblique|transversus abdominis|pyramidalis|linea alba|inguinal ligament|investing abdominal|transversalis fascia",
 "ab_post": r"quadratus lumborum|iliopsoas fascia",
 "pl_floor": r"coccygeus|iliococcygeus|pubococcygeus|pubo-analis|levator ani|external anal sphincter|piriformis fascia",
}
L = {k: re.compile(v, re.I) for k, v in L.items()}
FASCIA_RX = re.compile(r"fascia|bursa|sheath|retinacul|septum|aponeuros|tract|ligament|tendon of|cruciform|synovial", re.I)


def muscle_group(base, region):
    for k, rx in L.items():
        if rx.search(base):
            if k.startswith("ab_") or k.startswith("pl_") or k in ("hd_mast",):
                return "mus_" + k
            if FASCIA_RX.search(base) and not re.search(r"calcaneal tendon|iliotibial|tensor fasciae", base, re.I):
                break
            return "mus_" + k
    if FASCIA_RX.search(base):
        return "fasc_" + ("head" if region in ("head",) else region)
    return "mus_" + {"ul": "ul_x", "ll": "ll_x", "head": "hd_x", "back": "bk_x", "abd": "ab_x", "pel": "pl_x", "thx": "bk_x"}.get(region, "ab_x")


def coarse(group):
    """fine group -> coarse (tree / visibility) group"""
    if group.startswith("mus_"):
        r = group[4:].split("_")[0]
        return "mus_" + {"ul": "ul", "ll": "ll", "hd": "head", "bk": "back", "ab": "abd", "pl": "pel"}.get(r, r)
    if group.startswith("cns_"):
        return "cns"
    if group.startswith("sense_"):
        return "sense"
    return group


# ---------------------------------------------------------------- vessels, nerves, viscera
VEIN_RX = re.compile(r"vein|vena|venous|sinus|plexus", re.I)
BIG_VESSEL = re.compile(r"aorta|vena cava|common iliac|external iliac|internal iliac|femoral (artery|vein)|popliteal (artery|vein)|carotid|subclavian|"
                        r"brachial artery|axillary|portal|superior mesenteric|splenic vein|renal (artery|vein)|coeliac|saphenous|jugular|basilar|"
                        r"sagittal sinus|transverse sinus|sigmoid sinus|cephalic|basilic", re.I)


def cns_group(base):
    n = base.lower()
    if re.search(r"tract|fasciculus|cauda equina|central canal|intermediomedial|lateral intermediate|reticular process|nucleus of accessory|"
                 r"fasciculus proprius|posterolateral tract", n) and not re.search(r"optic tract", n):
        return "cns_cord"
    if re.search(r"culmen|declive|vermis|flocculus|tonsil of cerebellum|lingula of cerebellum|central lobule|wing of central|biventral|"
                 r"gracile lobule|semilunar|quadrangular lobule|cerebellar peduncle", n):
        return "cns_cbl"
    if re.search(r"\bpons|medulla oblongata|midbrain|olive|pyramid of medulla|collicul|base of peduncle|interpeduncular|red nucleus|vestibular nuclei|"
                 r"posterior cochlear nucleus|aqueduct|fourth ventricle", n):
        return "cns_stem"
    if re.search(r"ventricle|choroid plexus|septum pellucidum", n):
        return "cns_vent"
    if re.search(r"falx|tentorium", n):
        return "cns_mening"
    if re.search(r"thalam|hypothal|habenula|geniculate|mamillary|caudate|putamen|globus pallidus|lentiform|amygdal|hippocamp|fornix|commissure|"
                 r"corpus callosum|stria |septal nuclei|optic chiasm|optic tract|hypophysis|pineal|white matter", n):
        return "cns_deep"
    return "cns_cortex"


SENSE_RX = re.compile(r"eyeball|cornea|sclera|retina|\blens\b|iris|ciliary|vitreous|lacrimal|nasolacrimal|suspensory ligament of eyeball|"
                      r"cochlea$|vestibule|tympanic membrane|auditory tube", re.I)


def classify(inv, used):
    out = []
    seen = set()
    for o in inv:
        if o["n"] in used:
            continue
        top = o["path"][0]
        m = re.match(r"(\d):", top)
        if not m or m.group(1) not in SYS:
            continue
        sysk = SYS[m.group(1)]
        name = o["n"]
        if sysk == "att":
            continue                      # attachments are grouped separately (ext_parts.attachments)
        side = ""
        mm = re.match(r"^(.*)\.([lr])$", name)
        base = mm.group(1) if mm else name
        if mm:
            side = mm.group(2)
        base_c = base.strip()
        if base_c in SKIP_NAMES or name.endswith(".g") or o["t"] == "MESH" and o["nv"] < 30:
            continue
        reg = region_of(o, base_c, sysk)
        if reg == "thx":
            if sysk in ("visc", "vessel"):
                reg = "abd"
            elif sysk == "lymph" and "axillary" in base_c.lower():
                reg = "ul"
            elif sysk == "lymph":
                reg = "abd"
        if sysk == "visc" and re.search(r"colon|appendix|caec|meso|taenia|omentum|jejun|ile", base_c, re.I) and reg == "pel":
            reg = "abd"
        if sysk == "bone":
            grp = "bone_" + reg
            if re.search(r"incisor|canine|premolar|molar", base_c, re.I):
                grp = "teeth"
            elif re.search(r"arytenoid|corniculate|alar cartilage|septal cartilage|nasal septal", base_c, re.I):
                grp = "visc_head"
            elif reg == "cns":
                grp = "bone_head"
        elif sysk == "joint":
            grp = "joint_" + ("head" if reg == "cns" else reg)
        elif sysk == "mus":
            grp = muscle_group(base_c, reg)
        elif sysk == "vessel":
            grp = ("vein_" if VEIN_RX.search(base_c) else "art_") + ("head" if reg == "cns" else reg)
        elif sysk == "lymph":
            grp = "lymph_" + ("head" if reg == "cns" else reg)
        elif sysk == "neuro":
            if reg == "cns":
                grp = cns_group(base_c)
            elif SENSE_RX.search(base_c):
                grp = "sense_eye" if not re.search(r"cochlea|vestibule|tympanic|auditory", base_c, re.I) else "sense_ear"
            else:
                grp = "nerve_" + reg
        elif sysk == "visc":
            if re.search(r"hypophysis|pineal", base_c, re.I):
                grp = "cns_deep"
            elif re.search(r"bronchus", base_c, re.I):
                continue
            else:
                grp = "visc_" + ("head" if reg == "cns" else reg)
        elif sysk == "surf":
            if re.search(r"hair|eyelash", base_c, re.I):
                grp = "surf_hair"
            else:
                grp = "surf_" + ("head" if reg == "cns" else reg)
        else:
            continue
        pid = slug(base_c) + ("_" + side if side else "")
        if pid in seen:
            pid = pid + "_2"
        seen.add(pid)
        # mesh resolution
        opts = {}
        if o["t"] == "CURVE":
            if sysk == "vessel":
                opts["res"] = (3, 8) if BIG_VESSEL.search(base_c) else (1, 4)
            elif grp.startswith("cns_"):
                opts["res"] = (2, 6)
            else:
                opts["res"] = (1, 4) if sysk in ("neuro",) else (2, 6)
        else:
            nv = o["nv"]
            opts["sub"] = 0
            if grp.startswith("surf_"):
                opts["dec"] = 0.6 if nv > 600 else 1.0
            elif sysk == "bone":
                opts["dec"] = 0.45 if nv > 3000 else 0.6 if nv > 800 else 1.0
            elif grp.startswith("cns_cortex"):
                opts["dec"] = 0.45 if nv > 800 else 1.0
            elif nv > 4000:
                opts["dec"] = 0.3
            elif nv > 1500:
                opts["dec"] = 0.45
            elif nv > 500:
                opts["dec"] = 0.65
            if opts.get("dec", 1.0) >= 0.99:
                opts.pop("dec", None)
        out.append(dict(id=pid, names=[name], group=grp, region=reg, chunk=CHUNK.get(reg, "b_misc"), opts=opts, en=base_c, side=side, sys=sysk))
    # bones always go to the boot chunk
    for p in out:
        if p["group"].startswith("bone_") or p["group"] == "teeth":
            p["chunk"] = "b0"
    return out


CHUNK = {"head": "b_head", "cns": "b_cns", "thx": "b_back", "back": "b_back", "abd": "b_abd", "pel": "b_pel", "ul": "b_ul", "ll": "b_ll"}


def slug(s):
    s = s.lower().replace("'", "").replace("*", "")
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return "b_" + s[:64]


def attachments(inv, used):
    """muscle origins (o) and insertions (e) not already used by the chest: one part per muscle, kind and side"""
    groups = {}
    for o in inv:
        if not o["path"][0].startswith("2:") or o["n"] in used:
            continue
        m = re.match(r"^(.*)\.([oe])(\d*)([lr])$", o["n"])
        if not m:
            continue
        mus, kind, _, side = m.groups()
        pid = "a_" + slug(mus)[2:40] + f"_{kind}_{side}"
        g = groups.setdefault(pid, dict(mus=mus.strip("() "), kind=kind, side=side, names=[], mn=[9, 9, 9], mx=[-9, -9, -9]))
        g["names"].append(o["n"])
        g["mn"] = [min(a, b) for a, b in zip(g["mn"], o["mn"])]
        g["mx"] = [max(a, b) for a, b in zip(g["mx"], o["mx"])]
    out = []
    for pid, g in sorted(groups.items()):
        reg = region_of(dict(mn=g["mn"], mx=g["mx"]), g["mus"], "mus")
        if reg == "thx":
            reg = "back"
        out.append(dict(id=pid, names=sorted(g["names"]), group="att_" + reg, region=reg, chunk=CHUNK.get(reg, "b_back"), opts={"sub": 0},
                        en=g["mus"], side=g["side"], sys="att", kind=g["kind"]))
    return out
