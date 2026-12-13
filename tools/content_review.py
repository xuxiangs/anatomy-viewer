#!/usr/bin/env python3
"""把结构和步骤的中文内容导出成给解剖学老师审核的表格，并自动找出可能前后不一致的地方。只用 Python 标准库。

    python dev.py review                 先运行 python dev.py build；结果写到 dist/review/
    python tools/content_review.py [--out 目录]

读的是生成后的页面 dist/web/index.html（META、STEPS）和 dist/web/data/*.m.json（分组、示意标记），
另外读 src/content/ 里的肌起止表、肌的神经血供表和追溯表，用来做交叉核对。说明见 docs/content-review.md。
"""
import os, sys
if os.name == "nt" and not sys.flags.utf8_mode:
    import subprocess
    sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))
import collections, csv, difflib, importlib, json, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "dist", "web")
CONTENT = os.path.join(ROOT, "src", "content")
OUT = os.path.join(ROOT, "dist", "review")

VERDICT = ["审核结论", "审核意见"]
SIDE_ZH = {"r": "右", "l": "左"}
MIDLINE = -22.8
REGION_BY_CHUNK = {"z": "thorax", "zx": "thorax", "b_head": "head", "b_cns": "cns", "b_abd": "abd", "b_pel": "pel", "b_back": "back",
                   "b_ul": "ul", "b_ll": "ll", "b_skin": "body", "b0": "body"}
REGION_BY_SUFFIX = {"head": "head", "hd": "head", "abd": "abd", "ab": "abd", "pel": "pel", "pl": "pel", "ul": "ul", "ll": "ll", "back": "back", "bk": "back"}
SEGS = ["C%d" % i for i in range(1, 9)] + ["T%d" % i for i in range(1, 13)] + ["L%d" % i for i in range(1, 6)] + ["S%d" % i for i in range(1, 6)] + ["Co1"]
SEGI = {s: i for i, s in enumerate(SEGS)}
SEG_CN = {"颈": "C", "胸": "T", "腰": "L", "骶": "S"}
SCHEM_WORDS = ("示意", "推算", "没有建出", "没有这一结构", "这份数据没有", "原始数据里没有", "原始数据没有")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def grab(html, marker):
    i = html.index(marker) + len(marker)
    return json.JSONDecoder().raw_decode(html, i)[0]


def js_object(html, name, value=r"(?:1|'[^']*')"):
    m = re.search(r"var %s = \{([^}]*)\}" % name, html)
    return {k: v.strip("'") for k, v in re.findall(r"(\w+):\s*(%s)" % value, m.group(1))} if m else {}


def base_zh(z):
    return re.sub(r"（[左右]）$", "", z or "")


def side_free(t):
    return re.sub(r"[左右]", "□", t or "")


def side_of_id(k):
    return k[-1] if re.search(r"_[lr]$", k) else ""


def seg_range(a, b):
    i, j = SEGI.get(a), SEGI.get(b)
    if i is None or j is None:
        return set()
    return set(SEGS[min(i, j): max(i, j) + 1])


def parse_segs(t):
    out = set()
    t = t.replace("Co", "Q")
    for m in re.finditer(r"(?<![A-Za-z0-9])([CTLSQ])(\d{1,2})(?:\s*[–\-~～]\s*([CTLSQ])?(\d{1,2}))?(?![A-Za-z0-9])", t):
        a = m.group(1).replace("Q", "Co") + m.group(2)
        if m.group(4):
            b = (m.group(3) or m.group(1)).replace("Q", "Co") + m.group(4)
            out |= seg_range(a, b)
        elif a in SEGI:
            out.add(a)
    for m in re.finditer(r"第\s*(\d{1,2})\s*(?:[–\-~～]\s*(\d{1,2})|、\s*(\d{1,2}))?\s*(?:对)?\s*([颈胸腰骶])神经", t):
        p = SEG_CN[m.group(4)]
        a = p + m.group(1)
        if m.group(2):
            out |= seg_range(a, p + m.group(2))
        else:
            out.add(a)
            if m.group(3):
                out.add(p + m.group(3))
    for m in re.finditer(r"第\s*(\d{1,2})\s*(?:[–\-~～]\s*(\d{1,2}))?\s*肋间神经", t):
        out |= seg_range("T" + m.group(1), "T" + (m.group(2) or m.group(1)))
    return out


def parse_ts(ts):
    main = re.sub(r"（[^）]*）", "", ts)
    extra = "".join(re.findall(r"（([^）]*)）", ts))
    return parse_segs(main), parse_segs(extra)


def fmt_segs(s):
    return "、".join(sorted(s, key=lambda x: SEGI[x])) or "无"


class Data:
    def __init__(self, web):
        html = read(os.path.join(web, "index.html"))
        self.META = grab(html, "var META = ")
        self.STEPS = grab(html, "var STEPS = ")
        self.SPECS = grab(html, "var SPECS = ")
        for k, o in ((self.SPECS[0].get("over") or {}) if self.SPECS else {}).items():
            if k in self.META:
                self.META[k] = dict(self.META[k], **{f: o[f] for f in ("zh", "en", "d") if o.get(f)})
        self.CHUNKS = grab(html, "var CHUNKS = ")
        self.REGIONS = grab(html, "REGIONS = ")
        self.BODYG = grab(html, "var BODYG = ")
        self.MOTIONS = grab(html, "MOTIONS = ") if "MOTIONS = " in html else []
        self.SUB = js_object(html, "SUB")
        self.CTX = set(js_object(html, "CTX")) | {g["id"] for g in self.BODYG}
        self.GNAME = dict(re.findall(r"\{ id: '(\w+)', name: '([^']*)'", html))
        self.GNAME.update({g["id"]: g["name"] for g in self.BODYG})
        self.GORDER = list(dict.fromkeys(list(self.GNAME)))
        self.RNAME = {r["key"]: r["name"] for r in self.REGIONS}
        self.ROrder = [r["key"] for r in self.REGIONS]
        self.parts, self.pins = {}, {}
        for ch in self.CHUNKS:
            m = json.loads(read(os.path.join(web, "data", ch + ".m.json")))
            for p in m["parts"]:
                self.parts[p["id"]] = dict(chunk=ch, sub=p["group"], coarse=self.coarse(p["group"]), sch=bool(p.get("sch")),
                                           xs=[a[0] for a in p.get("la") or []])
            for q in m.get("pins", []):
                self.pins[q["id"]] = dict(chunk=ch, src=q.get("src", "data"), host=q.get("host"))
        notes = (self.SPECS[0].get("notes") or {}) if self.SPECS else {}
        self.steps = []
        per = collections.Counter()
        for s in self.STEPS:
            per[s["region"]] += 1
            self.steps.append(dict(s, hash="%s-%d" % (s["region"], per[s["region"]]), note_text=notes.get(s["id"]) or s.get("note", "")))
        self.state = {}
        for s in self.steps:
            st = {}
            for k, p in self.parts.items():
                st[k] = s["states"].get(k) or s["states"].get(p["sub"]) or s["states"].get(p["coarse"]) or ("s" if s["region"] == "thorax" and p["coarse"] not in self.CTX else "h")
            self.state[s["id"]] = st
        self.labelled = collections.defaultdict(list)
        self.shown = collections.defaultdict(list)
        for s in self.steps:
            for l in s.get("labels", []):
                self.labelled[l].append(s["hash"])
            for k, v in self.state[s["id"]].items():
                if v in ("s", "g"):
                    self.shown[k].append(s["hash"])
        for k, q in self.pins.items():
            if q["host"]:
                self.shown[k] = self.shown.get(q["host"], [])
            elif q["chunk"] in ("z", "zx"):
                self.shown[k] = [s["hash"] for s in self.steps if s["region"] == "thorax"]
        self.region = {k: self.region_of(k) for k in self.META}

    def coarse(self, sub):
        if sub in self.SUB:
            return self.SUB[sub]
        m = re.match(r"^mus_(ul|ll|hd|bk|ab|pl)_", sub)
        if m:
            return "mus_" + {"ul": "ul", "ll": "ll", "hd": "head", "bk": "back", "ab": "abd", "pl": "pel"}[m.group(1)]
        for pre in ("cns", "sense", "lymph"):
            if sub.startswith(pre + "_"):
                return pre
        return sub

    def kind(self, k):
        if k in self.parts:
            return "part"
        if k in self.pins:
            return "pin"
        return "none"

    def sub(self, k):
        if k in self.parts:
            return self.parts[k]["sub"]
        if k in self.pins and self.pins[k]["host"] in self.parts:
            return self.parts[self.pins[k]["host"]]["sub"]
        return ""

    def schematic(self, k):
        if k in self.parts:
            return self.parts[k]["sch"]
        if k in self.pins:
            return self.pins[k]["src"] != "data"
        return False

    def region_of(self, k):
        if k in self.pins:
            h = self.pins[k]["host"]
            return self.region_of(h) if h in self.parts else REGION_BY_CHUNK.get(self.pins[k]["chunk"], "body")
        if k not in self.parts:
            return ""
        p = self.parts[k]
        ch, sub = p["chunk"], p["sub"]
        if ch in ("z", "zx", "b_skin"):
            return REGION_BY_CHUNK[ch]
        m = re.match(r"^mus_(ul|ll|hd|bk|ab|pl)_", sub)
        if m:
            return REGION_BY_SUFFIX[m.group(1)]
        if sub.startswith("cns"):
            return "cns"
        if sub.startswith("sense") or sub == "teeth":
            return "head"
        if sub == "chest":
            return "thorax"
        if sub == "perit":
            return "abd"
        suf = sub.rsplit("_", 1)[-1]
        if suf in REGION_BY_SUFFIX:
            return REGION_BY_SUFFIX[suf]
        if ch in REGION_BY_CHUNK:
            return REGION_BY_CHUNK[ch]
        for h in self.labelled.get(k, []) + self.shown.get(k, []):
            r = h.rsplit("-", 1)[0]
            if r != "body":
                return r
        return "body"

    def name(self, k):
        return self.META.get(k, {}).get("zh", k)

    def group_name(self, k):
        sub = self.sub(k)
        return self.GNAME.get(self.coarse(sub), self.GNAME.get(sub, sub)) if sub else ""

    def ancestors(self, k):
        seen, todo, out = {k}, list(self.META.get(k, {}).get("tp", [])), []
        while todo:
            x = todo.pop(0)
            if x in seen:
                continue
            seen.add(x)
            out.append(x)
            todo += self.META.get(x, {}).get("tp", [])
        return out


def load_known():
    p = os.path.join(CONTENT, "review_known.json")
    return json.loads(read(p)) if os.path.exists(p) else {}


def load_content():
    sys.path.insert(0, CONTENT)
    mods = {}
    for name in ("body_muscles", "muscle_supply", "trace_tree"):
        try:
            mods[name] = importlib.import_module(name)
        except Exception as e:
            print("读不了 src/content/%s.py（%s），相关的核对跳过。" % (name, e))
    return mods


def muscle_fields(d):
    def one(pat):
        return "；".join(x.strip() for x in re.findall(pat, d))
    return dict(origin=one(r"(?:起自|起于)([^，。；]+)"), insertion=one(r"止于([^，。；]+)"), action=one(r"作用：([^。]+)"),
                nerve=one(r"(?:由|受)([^。；]*?)支配"), blood=one(r"血供：([^。]+)"))


def is_muscle(D, k, non_muscle):
    sub = D.sub(k)
    return k in D.parts and sub.startswith("mus") and not k.startswith(("att", "a_")) and base_zh(D.name(k)).replace("（上部）", "") not in non_muscle


def literal_from(path, name):
    import ast
    tree = ast.parse(read(path))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def near(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


class Review:
    CHECKS = [
        ("N1", "名称", "左右成对的结构写得不一样"),
        ("N2", "名称", "同一个英文名对应了不同的中文名"),
        ("N3", "名称", "同一个中文名对应了不同的英文名"),
        ("N4", "名称", "不同的结构用了完全相同的中文名"),
        ("N5", "名称", "名称里的左右与结构在模型上的位置不一致"),
        ("N6", "名称", "结构的名称与所在分组矛盾"),
        ("A1", "解剖内容", "肌的神经支配或血供：页面上的说明与肌的数据表不一致"),
        ("A2", "解剖内容", "神经的说明写它支配某块肌，那块肌的说明却写由别的神经支配"),
        ("A3", "解剖内容", "说明里写的起始或回流与“追溯来源”的数据不一致"),
        ("A4", "解剖内容", "文中写的脊髓节段超出了追溯数据的节段"),
        ("A5", "解剖内容", "“追溯来源”的数据本身可疑"),
        ("A6", "解剖内容", "肌的神经或动脉名称在模型和追溯表里都没有（请确认是规范名称）"),
        ("A7", "解剖内容", "一段说明写的是某个结构，却也用在了别的结构上"),
        ("A8", "解剖内容", "推算的示意结构，说明里没有写明是示意"),
        ("A9", "解剖内容", "肌附着点的位置与肌的起止写得不一致"),
        ("A10", "解剖内容", "关节动作演示的主动肌、拮抗肌与肌的说明矛盾"),
        ("A11", "解剖内容", "肌的说明里没有写作用，肌的数据表里有"),
        ("S1", "步骤", "步骤标注了本步并不显示的结构"),
        ("F1", "文字格式", "括号或引号不配对"),
        ("F2", "文字格式", "标点或数字的写法与全书不一致"),
    ]
    TITLE = {c: t for c, _, t in CHECKS}
    KIND = {c: k for c, k, _ in CHECKS}

    def __init__(self, D, mods):
        self.D, self.M, self.mods = D, D.META, mods
        self.findings = []
        self.visible = [k for k in self.M if D.kind(k) != "none"]
        self.non_muscle = getattr(mods.get("muscle_supply"), "NON_MUSCLE", set())
        self.dg = set((literal_from(os.path.join(CONTENT, "body_meta.py"), "DG") or {}).values())
        self.stats = collections.Counter()
        self.notes, self.uncovered, self.known = {}, [], load_known()

    def add(self, code, ids, field, problem, reason, region=None, obj="结构"):
        ids = [ids] if isinstance(ids, str) else list(ids)
        if region is None:
            region = self.D.region.get(ids[0], "") if ids else ""
        names = "、".join(dict.fromkeys(self.D.name(k) for k in ids)) if obj == "结构" else ""
        self.findings.append(dict(code=code, region=region, obj=obj, ids="、".join(ids), names=names, field=field, problem=problem, reason=reason))

    def run(self):
        for f in (self.pairs, self.names, self.sides, self.group_names, self.muscle_nerves, self.nerve_targets, self.trace_text,
                  self.segments, self.trace_data, self.vocabulary, self.same_text, self.schematic_text, self.attachments, self.motions, self.muscle_gaps, self.step_labels,
                  self.never_shown, self.brackets, self.punctuation):
            f()
        order = {c: i for i, (c, _, _) in enumerate(self.CHECKS)}
        rorder = {r: i for i, r in enumerate(self.D.ROrder)}
        self.findings.sort(key=lambda x: (order[x["code"]], rorder.get(x["region"], 99), x["ids"]))
        return self.findings

    def zkey(self, k):
        return base_zh(self.D.name(k))

    def ekey(self, k):
        return re.sub(r",\s*(left|right)$", "", (self.M[k].get("en") or "").strip(), flags=re.I).lower()

    def side(self, k):
        m = re.search(r"（([左右])）$", self.D.name(k))
        if m:
            return "r" if m.group(1) == "右" else "l"
        return side_of_id(k)

    def pairs(self):
        M, D = self.M, self.D
        suffixed = lambda k: bool(re.search(r"（[左右]）$", D.name(k)))
        done, pairs = set(), []
        for k in self.visible:
            r = k[:-2] + "_r"
            if k.endswith("_l") and r in M and D.kind(r) != "none" and suffixed(k) and suffixed(r):
                pairs.append((r, k)); done |= {k, r}
        by = collections.defaultdict(lambda: {"r": [], "l": []})
        for k in self.visible:
            m = re.search(r"（([左右])）$", D.name(k))
            if m and k not in done and not k.startswith("lm:"):
                by[(base_zh(D.name(k)), D.sub(k))]["r" if m.group(1) == "右" else "l"].append(k)
        for v in by.values():
            if len(v["r"]) == 1 and len(v["l"]) == 1:
                pairs.append((v["r"][0], v["l"][0]))
        self.stats["N1"] = len(pairs)
        for r, l in pairs:
            a, b = M[r], M[l]
            if base_zh(a["zh"]) != base_zh(b["zh"]):
                self.add("N1", [r, l], "中文名", "右侧叫“%s”，左侧叫“%s”。" % (a["zh"], b["zh"]), "左右成对的结构，名称除“（左）”“（右）”以外应该一样。")
            if self.ekey(r) != self.ekey(l):
                self.add("N1", [r, l], "英文名", "右侧是“%s”，左侧是“%s”。" % (a["en"], b["en"]), "左右成对的结构，英文名除 left、right 以外应该一样。")
            if side_free(a["d"]) != side_free(b["d"]):
                self.add("N1", [r, l], "说明", self.diff(a["d"], b["d"]), "两侧的说明在“左”“右”以外还有不同，可能是一侧改过、另一侧漏改。")
            if D.sub(r) != D.sub(l):
                self.add("N1", [r, l], "分组", "右侧在“%s”，左侧在“%s”。" % (D.group_name(r) or D.sub(r), D.group_name(l) or D.sub(l)), "左右成对的结构一般在同一组。")
            if D.schematic(r) != D.schematic(l):
                self.add("N1", [r, l], "示意", "右侧%s示意结构，左侧%s。" % ("是" if D.schematic(r) else "不是", "是" if D.schematic(l) else "不是"), "同一结构两侧的来源一般相同。")
            for f, label in (("att", "起止点类型"), ("ts", "脊髓节段"), ("tr", "追溯的起点")):
                x, y = str(a.get(f, "")), str(b.get(f, ""))
                if side_free(x) != side_free(y):
                    self.add("N1", [r, l], label, "右侧是“%s”，左侧是“%s”。" % (x or "（空）", y or "（空）"), "左右成对的结构，这一项一般相同。")

    def diff(self, x, y):
        sm = difflib.SequenceMatcher(None, side_free(x), side_free(y), autojunk=False)
        parts = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                parts.append("右侧“%s”，左侧“%s”" % (x[i1:i2] or "（无）", y[j1:j2] or "（无）"))
        s = "；".join(parts)
        return ("不同之处：" + s) if len(s) < 400 else "两侧说明差别较大。右侧：%s　左侧：%s" % (x, y)

    def names(self):
        by_en, by_zh = collections.defaultdict(list), collections.defaultdict(list)
        for k in self.visible:
            by_en[self.ekey(k)].append(k); by_zh[self.zkey(k)].append(k)
        self.stats["N2"], self.stats["N3"] = len(by_en), len(by_zh)
        for e, ks in sorted(by_en.items()):
            zs = collections.OrderedDict()
            for k in ks:
                zs.setdefault(self.zkey(k), []).append(k)
            if len(zs) > 1 and e:
                ids = [v[0] for v in zs.values()]
                self.add("N2", ids, "中文名", "英文名“%s”对应 %s。" % (re.sub(r",\s*(left|right)$", "", self.M[ids[0]]["en"]), "、".join("“%s”" % self.zkey(k) for k in ids)),
                         "同一个英文名一般只对应一个中文名。可能是译名不统一，也可能是其中一个结构的英文名没写全（例如皮神经分布区沿用了神经的英文名）。")
        for z, ks in sorted(by_zh.items()):
            es = collections.OrderedDict()
            for k in ks:
                es.setdefault(self.ekey(k), []).append(k)
            if len(es) > 1 and z:
                ids = [v[0] for v in es.values()]
                if len(ids) == 2 and {self.side(x) for x in ids} == {"l", "r"}:
                    continue
                self.add("N3", ids, "英文名", "中文名“%s”对应 %s。" % (z, "、".join("“%s”" % self.M[k]["en"] for k in ids)),
                         "同一个中文名的英文名写法不统一，或者是不同结构用了同一个中文名。")
        exact = collections.defaultdict(list)
        for k in self.visible:
            exact[self.D.name(k)].append(k)
        for z, ks in sorted(exact.items()):
            if any(not k.startswith("lm:") for k in ks):
                ks = [k for k in ks if not k.startswith("lm:")]
            if len(ks) > 1:
                self.add("N4", ks, "中文名", "%d 个结构都叫“%s”：%s。" % (len(ks), z, "、".join(ks)),
                         "名称完全相同，在搜索结果、标注和自测的选项里分不出来。如果确实是不同结构，名称里要写出区别。")

    def sides(self):
        n = swapped = 0
        for k in self.visible:
            m, xs = re.search("（([左右])）$", self.D.name(k)), (self.D.parts.get(k) or {}).get("xs")
            actual = "" if not xs else "l" if all(x > MIDLINE + 3 for x in xs) else "r" if all(x < MIDLINE - 3 for x in xs) else ""
            if not m or not actual:
                continue
            n += 1
            s_name = "r" if m.group(1) == "右" else "l"
            if actual != s_name:
                self.add("N5", k, "中文名", "名称写的是“%s”，模型上它在身体%s侧。" % (self.D.name(k), SIDE_ZH[actual]),
                         "名称里的左右和结构的实际位置对不上。位置看结构表面的几个标注落点，它们全在正中矢状面（约 x = -22.8）的同一侧才算；身体左侧的 x 坐标较大。")
            elif side_of_id(k) and side_of_id(k) != s_name:
                swapped += 1
        self.stats["N5"] = n
        if swapped:
            self.notes["N5"] = "另有 %d 个结构的编号和名称左右相反，名称与位置一致，是原始数据的编号标反了" % swapped

    def group_names(self):
        n = 0
        for k in self.visible:
            if k not in self.D.parts:
                continue
            sub, z = self.D.sub(k), base_zh(self.D.name(k))
            n += sub.startswith(("art", "vein", "nerve"))
            if sub.startswith("art") and "静脉" in z and "动脉" not in z:
                self.add("N6", k, "分组", "“%s”是静脉的名称，却在动脉组“%s”里。" % (z, self.D.group_name(k)), "分组和名称矛盾，按分组上色和追溯时会当成动脉。")
            if sub.startswith("vein") and "动脉" in z and "静脉" not in z:
                self.add("N6", k, "分组", "“%s”是动脉的名称，却在静脉组“%s”里。" % (z, self.D.group_name(k)), "分组和名称矛盾，按分组上色和追溯时会当成静脉。")
            if sub.startswith(("art", "vein")) and re.search(r"神经$", z):
                self.add("N6", k, "分组", "“%s”是神经的名称，却在血管组“%s”里。" % (z, self.D.group_name(k)), "分组和名称矛盾。")
            if sub.startswith("nerve") and re.search(r"[动静]脉$", z):
                self.add("N6", k, "分组", "“%s”是血管的名称，却在神经组“%s”里。" % (z, self.D.group_name(k)), "分组和名称矛盾。")
        self.stats["N6"] = n

    def norm_en(self, e):
        e = re.sub(r",\s*(left|right)$", "", e or "", flags=re.I)
        return re.sub(r"[()*'.]", "", e).strip().lower()

    def mus_entry(self, k):
        mus = getattr(self.mods.get("body_muscles"), "MUS", None)
        if not mus:
            return None
        if not hasattr(self, "_mus"):
            self._mus = {self.norm_en(e): v for e, v in mus.items()}
        e = self.norm_en(self.M[k].get("en"))
        return self._mus.get(e) or self._mus.get(e + " muscle")

    GENERIC = re.compile(r"^(?:脊神经|[颈胸腰骶]神经)")

    @classmethod
    def names_in(cls, t, word, stems_only=False):
        out = set()
        for x in re.split(r"[、，,和及与或；;（）()的是由]", t or ""):
            x = re.sub(r"^(?:第?\s*[\d–\-、 ]+\s*|[上中下]位|[上下]\s*\d+\s*对|[桡尺]侧半|主要是|主要|部分|均|也|常|经|随|兼|并有|其中)+", "", x.strip())
            if word in x:
                stem = x[:x.rfind(word) + len(word)]
                for y in ((stem,) if stems_only else (x, stem)):
                    if len(y) >= 3:
                        out.add(y)
        return out

    def overlap(self, a, b, word):
        A, B = self.names_in(a, word), self.names_in(b, word)
        if not A or not B:
            return True
        if any(x in b for x in A) or any(y in a for y in B):
            return True
        if word == "神经" and any(self.GENERIC.match(x) for x in A) and any(self.GENERIC.match(y) for y in B):
            return True
        return False

    def muscle_nerves(self):
        supply = getattr(self.mods.get("muscle_supply"), "S", {})
        n = 0
        for k in self.visible:
            if not is_muscle(self.D, k, self.non_muscle):
                continue
            d = self.M[k]["d"]
            f = muscle_fields(d)
            z = base_zh(self.D.name(k)).replace("（上部）", "")
            sources = []
            m = self.mus_entry(k)
            if m and m[3] and m[3] != "—":
                sources.append(("肌的起止表", "src/content/body_muscles.py", m[3]))
            if z in supply and supply[z][0]:
                sources.append(("肌的神经血供表", "src/content/muscle_supply.py", supply[z][0]))
            for what, path, nerve in sources:
                n += 1
                if f["nerve"] and not self.overlap(nerve, f["nerve"], "神经"):
                    self.add("A1", k, "神经支配", "页面说明写“由%s支配”，%s写的是“%s”。" % (f["nerve"], what, nerve),
                             "两处说的神经没有一条相同。页面上显示的是说明里的这一句，%s（%s）里的这一项因为说明里已经写了神经，没有显示出来；两处可能有一处不对。" % (what, path))
            if z in supply and supply[z][1] and f["blood"]:
                n += 1
                if not self.overlap(supply[z][1], f["blood"], "动脉"):
                    self.add("A1", k, "血供", "页面说明写“血供：%s”，肌的神经血供表写的是“%s”。" % (f["blood"], supply[z][1]),
                             "两处说的动脉没有一条相同。说明里已经写了血供，表（src/content/muscle_supply.py）里的这一项没有显示出来。")
        self.stats["A1"] = n

    def children(self):
        if not hasattr(self, "_kids"):
            self._kids = collections.defaultdict(list)
            for k, v in self.M.items():
                for p in v.get("tp", []):
                    self._kids[p].append(k)
        return self._kids

    def family(self, k):
        out, todo, seen = [], [k], set()
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x); out.append(x)
            todo += self.children().get(x, [])
        return out + self.D.ancestors(k)

    @staticmethod
    def plain(z):
        z = re.sub(r"（[^）]*）", "", base_zh(z))
        return re.sub(r"^[左右]", "", z)

    @staticmethod
    def scan(text, vocab):
        hits, i = [], 0
        longest = max((len(w) for w in vocab), default=0)
        while i < len(text):
            for n in range(min(longest, len(text) - i), 1, -1):
                w = text[i:i + n]
                if w in vocab:
                    hits.append((i, i + n, w)); i += n; break
            else:
                i += 1
        return hits

    def nerve_targets(self):
        mus_by = collections.defaultdict(list)
        for k in self.visible:
            if is_muscle(self.D, k, self.non_muscle):
                mus_by[base_zh(self.D.name(k))].append(k)
        vocab = set(w for w in mus_by if len(w) >= 2)
        seen, n = set(), 0
        for k in self.visible:
            if not self.D.sub(k).startswith("nerve") or "支配" not in self.M[k]["d"]:
                continue
            d = self.M[k]["d"]
            names = {self.plain(self.D.name(x)) for x in self.family(k)}
            names |= {re.sub(r"(?:肌支|分支|[前后浅深]支)$", "", x) for x in names}
            names |= set(re.findall("[一-鿿]{1,4}丛", d))
            names = {x for x in names if len(x) >= 2}
            for m in re.finditer(r"(不)?支配([^。；]*)", d):
                if m.group(1):
                    continue
                for _, _, w in self.scan(m.group(2), vocab):
                    cands = [x for x in mus_by[w] if self.side(x) == self.side(k)] or mus_by[w]
                    mk = cands[0]
                    key = (self.plain(self.D.name(k)), w)
                    nv = muscle_fields(self.M[mk]["d"])["nerve"]
                    n += 1
                    if nv and not any(x in nv for x in names) and key not in seen:
                        seen.add(key)
                        self.add("A2", [k, mk], "神经支配", "“%s”的说明写它支配%s；“%s”的说明写的是“由%s支配”。" % (base_zh(self.D.name(k)), w, w, nv),
                                 "按追溯数据，%s本身、它的上级神经和分支都没有出现在%s的神经支配里。" % (base_zh(self.D.name(k)), w))
        self.stats["A2"] = n

    PATTERNS = {
        "A": (("起自", "发自", "起于", "续于"), ("的分支", "分支", "的终支", "终支", "的延续", "的续行", "的直接延续")),
        "V": (("注入", "汇入", "回流到", "回流入", "流入", "开口于"), ("的属支",)),
        "N": (("起自", "发自", "起于"), ("的分支", "分支", "的终支", "终支", "的延续")),
    }
    ENDS = {"A": ("动脉", "干", "弓"), "V": ("静脉", "窦", "弓", "丛"), "N": ("神经", "丛", "节", "干", "支")}
    HEDGE = ("也可", "或", "有时", "偶", "变异", "少数", "多数", "常见", "也有", "吻合", "交通", "伴行", "相伴", "之间")

    def trace_vocab(self):
        if hasattr(self, "_tv"):
            return self._tv
        names = set()
        for k in self.visible:
            if self.kind_of(k):
                names.add(self.plain(self.D.name(k)))
        tt = self.mods.get("trace_tree")
        if tt:
            for text in (tt.A, tt.V, tt.N):
                for ch, e in tt.parse(text).items():
                    names.add(self.plain(ch))
                    for p in e["par"]:
                        names.add(self.plain(re.sub(r"^[右左]:", "", p).rstrip("*").replace("{s}", "")))
        self._tv = {x for x in names if len(x) >= 3}
        return self._tv

    def by_plain(self):
        if not hasattr(self, "_bp"):
            self._bp = collections.defaultdict(list)
            for k in self.visible:
                if self.kind_of(k):
                    self._bp[self.plain(self.D.name(k))].append(k)
        return self._bp

    def trace_text(self):
        vocab = self.trace_vocab()
        n = 0
        for k in self.visible:
            v = self.M[k]
            kind = self.kind_of(k)
            if not v.get("tp") or k not in self.D.parts or not kind:
                continue
            left_p, right_p = self.PATTERNS[kind]
            d, me = v["d"], self.plain(self.D.name(k))
            anc = self.D.ancestors(k)
            chain = {self.plain(self.D.name(x)) for x in anc} | {me}
            roots = " ".join(self.M[x].get("tr", "") for x in anc + [k])
            bad, skipped, untraced = [], [], []
            n += 1
            for i, j, w in self.scan(d, vocab):
                if not w.endswith(self.ENDS[kind]):
                    continue
                left, right = d[max(0, i - 3):i], d[j:j + 5]
                by_left = any(left.endswith(p) for p in left_p)
                by_right = any(right.startswith(p) for p in right_p) or (kind != "V" and left.endswith("由") and right.startswith(("发出", "分出")))
                if not (by_left or by_right):
                    continue
                clause = re.split(r"[，。；]", d[:i])[-1] + w + re.split(r"[，。；]", d[j:])[0]
                if any(h in clause for h in self.HEDGE) or left.endswith(("与", "和")):
                    continue
                if w == me or any(w in c or c in w for c in chain) or w in roots:
                    continue
                there = self.by_plain().get(w, [])
                if any(set(self.D.ancestors(x)) & set(v["tp"]) for x in there):
                    skipped.append(w)
                elif there and not any(self.M[x].get("tp") for x in there):
                    untraced.append(w)
                else:
                    bad.append(w)
            up = "、".join(base_zh(self.D.name(x)) for x in v["tp"])
            path = " → ".join(base_zh(self.D.name(x)) for x in [k] + anc[:6])
            if bad:
                w = "、".join(dict.fromkeys(bad))
                self.add("A3", k, "说明/追溯", "说明里写它%s“%s”，追溯数据里它的上一级是“%s”。" % ("注入" if kind == "V" else "来自", w, up),
                         "“%s”不在追溯数据给出的来源链上（%s）。可能说明写错了，也可能追溯表（src/content/trace_tree.py）写错了。" % (w, path))
            if skipped:
                w = "、".join(dict.fromkeys(skipped))
                self.add("A3", k, "说明/追溯", "说明里写它%s“%s”，追溯数据却直接连到“%s”，跳过了“%s”。" % ("注入" if kind == "V" else "来自", w, up, w),
                         "模型里有“%s”，它本身也连到“%s”。两种说法不矛盾，但追溯显示的来源链少了一级（%s）。" % (w, up, path))
            if untraced:
                w = "、".join(dict.fromkeys(untraced))
                self.add("A3", k, "说明/追溯", "说明里写它%s“%s”，追溯数据里它的上一级是“%s”。模型里有“%s”，但它没有追溯数据。" % ("注入" if kind == "V" else "来自", w, up, w),
                         "如果“%s”本身是“%s”的分支，两种说法并不矛盾，只是追溯少了一级；否则说明和追溯有一处不对（%s）。" % (w, up, path))
        self.stats["A3"] = n

    def ts_by_name(self):
        if hasattr(self, "_ts"):
            return self._ts
        ts = {}
        tt = self.mods.get("trace_tree")
        for k in self.visible:
            if self.M[k].get("ts"):
                ts.setdefault(self.plain(self.D.name(k)), self.M[k]["ts"])
        for name, s in (getattr(tt, "SEG", {}) or {}).items():
            ts.setdefault(self.plain(name), s)
        self._ts = ts
        return ts

    def texts(self):
        for k in self.visible:
            yield ("结构", k, "说明", self.M[k]["d"], self.D.region.get(k, ""))
        for s in self.D.steps:
            for f, label in (("text", "讲解"), ("note_text", "补充说明")):
                if s.get(f):
                    yield ("步骤", s["hash"], label, s[f], s["region"])

    def segments(self):
        ts = self.ts_by_name()
        names = sorted(ts, key=len, reverse=True)
        if not names:
            return
        pat = re.compile("(%s)（([^）]*)）" % "|".join(re.escape(x) for x in names))
        n = 0
        for obj, k, field, text, region in self.texts():
            for m in pat.finditer(text):
                said = parse_segs(m.group(2))
                main, extra = parse_ts(ts[m.group(1)])
                if not said or not main:
                    continue
                n += 1
                more = said - main - extra
                if more:
                    where = ("“%s”" % self.D.name(k)) if obj == "结构" else ("步骤 %s" % k)
                    self.add("A4", [k], field, "%s的%s写“%s（%s）”，追溯数据里%s的脊髓节段是 %s。" % (where, field, m.group(1), m.group(2), m.group(1), ts[m.group(1)]),
                             "文中多出 %s。节段表在 src/content/trace_tree.py 的 SEG。" % fmt_segs(more), region=region, obj=obj)
        for k in self.visible:
            v = self.M[k]
            if not v.get("ts") or not self.D.sub(k).startswith("nerve"):
                continue
            d = pat.sub("", v["d"])
            said = parse_segs(d)
            main, extra = parse_ts(v["ts"])
            if said and main:
                n += 1
                if said - main - extra:
                    self.add("A4", k, "说明", "说明里提到 %s，追溯数据里它的脊髓节段是 %s。" % (fmt_segs(said), v["ts"]),
                             "说明里多出 %s。也可能说明里提到的是别的神经的节段，请看原文。" % fmt_segs(said - main - extra))
        self.stats["A4"] = n

    KINDS = (("A", ("art", "cor", "aorta", "pa")), ("V", ("vein", "cava", "pvein", "pv2", "cvein")), ("N", ("nerve", "cond")))

    def kind_of(self, k):
        sub = self.D.sub(k) if k in self.D.parts else ""
        for kind, pres in self.KINDS:
            if sub.startswith(pres):
                return kind
        return ""

    def trace_data(self):
        word = {"A": "动脉", "V": "静脉", "N": "神经", "": "其他结构"}
        n = 0
        for k in self.visible:
            v = self.M[k]
            sides = {self.side(p) for p in v.get("tp", []) if p in self.M}
            for p in v.get("tp", []):
                n += 1
                if p not in self.M:
                    self.add("A5", k, "追溯", "追溯的上一级编号 %s 不存在。" % p, "追溯数据指向了页面里没有的结构。")
                    continue
                a, b = self.kind_of(k), self.kind_of(p)
                if a and b and a != b:
                    self.add("A5", [k, p], "追溯", "“%s”是%s，它的上一级“%s”却是%s。" % (base_zh(self.D.name(k)), word[a], base_zh(self.D.name(p)), word[b]),
                             "追溯链里动脉、静脉、神经不应混在一起。可能是同名结构选错了，见 src/content/trace_tree.py。")
                sa, sb = self.side(k), self.side(p)
                if sa and sb and sa != sb and not {"l", "r"} <= sides:
                    self.add("A5", [k, p], "追溯", "“%s”追溯到对侧的“%s”。" % (self.D.name(k), self.D.name(p)),
                             "左右交叉的来源很少见，可能是按名称匹配时选错了一侧。")
            if k in self.D.ancestors(k):
                self.add("A5", k, "追溯", "追溯链绕回了它自己。", "追溯数据里有环，页面上的来源链会重复。")
        self.stats["A5"] = n

    def vocabulary(self):
        known = {self.plain(self.D.name(k)) for k in self.visible} | self.trace_vocab()
        tt = self.mods.get("trace_tree")
        known |= {self.plain(x) for x in getattr(tt, "SEG", {})}
        known = {x for x in known if len(x) >= 3}
        seen = collections.defaultdict(list)
        for k in self.visible:
            if not is_muscle(self.D, k, self.non_muscle):
                continue
            f = muscle_fields(self.M[k]["d"])
            for t in self.names_in(f["nerve"], "神经", True):
                seen[("神经", t)].append(k)
            for t in self.names_in(f["blood"], "动脉", True):
                seen[("动脉", t)].append(k)
        self.stats["A6"] = len(seen)
        ok, confirmed = set(self.known.get("A6", [])), 0
        stale = sorted(ok - {t for _, t in seen})
        if stale:
            self.notes["A6"] = "review_known.json 里有 %d 个名称已经用不到，可以删掉：%s" % (len(stale), "、".join(stale))
        for (kind, t), ks in sorted(seen.items()):
            if t in ok:
                confirmed += 1
                self.notes["A6"] = "另有 %d 个模型里没有的名称已确认是规范名称，见 src/content/review_known.json" % confirmed + ("；其中 %d 个已经用不到：%s" % (len(stale), "、".join(stale)) if stale else "")
                continue
            if t in known or any(t in x for x in known) or self.GENERIC.match(t) or t in ("交感神经", "副交感神经"):
                continue
            ids = list(dict.fromkeys(ks))
            close = sorted(x for x in known if x.endswith(kind) and near(t, x))
            self.add("A6", ids, "神经支配" if kind == "神经" else "血供",
                     "%s“%s”出现在 %d 块肌的说明里（%s），模型的结构名和追溯表里都没有这个名称%s。" % (kind, t, len(set(base_zh(self.D.name(x)) for x in ids)), "、".join(dict.fromkeys(base_zh(self.D.name(x)) for x in ids[:6])), ("；字面相近的有“%s”" % "”“".join(close)) if close else ""),
                     "多数是模型里没有建出的%s，这本身不算错。请确认它是教材里的规范名称、没有写错字。" % kind)

    def same_text(self):
        by = collections.defaultdict(list)
        for k in self.visible:
            d = self.M[k]["d"]
            if not d or d in self.dg or re.match(r"^.{1,20}上的标志点，位置来自原始数据。$", d):
                continue
            by[d].append(k)
        shared = 0
        for d, ks in by.items():
            groups = collections.OrderedDict()
            for k in ks:
                groups.setdefault(self.plain(self.D.name(k)), []).append(k)
            if len(groups) < 2:
                continue
            shared += 1
            names = list(groups)
            pre = os.path.commonprefix(names)
            suf = os.path.commonprefix([x[::-1] for x in names])[::-1]
            core = {x: x[len(pre): len(x) - len(suf) if suf else None] for x in names}
            core = {x: c for x, c in core.items() if len(c) >= 2}
            said = [x for x, c in core.items() if c in d]
            unsaid = [x for x, c in core.items() if c not in d]
            if said and unsaid:
                ids = [groups[x][0] for x in said + unsaid]
                self.add("A7", ids, "说明", "这段说明提到了%s，却也用在%s上：“%s”" % ("、".join(said), "、".join(unsaid), d[:120] + ("…" if len(d) > 120 else "")),
                         "看起来是为前者写的说明，复制给了后者，后者可能需要自己的说明。")
        self.stats["A7"] = shared

    def schematic_text(self):
        n = 0
        for k in self.visible:
            if self.D.schematic(k):
                n += 1
                if not any(w in self.M[k]["d"] for w in SCHEM_WORDS):
                    what = "标注点" if k in self.D.pins else "结构"
                    self.add("A8", k, "说明", "这个%s是按周围结构推算的示意，说明里没有写明。" % what,
                             "AGENTS.md 要求推算或示意的结构在说明里写明。页面上会另外显示“示意”标记，这一条只关系到说明文字会不会让人以为它是实测的形态。")
        self.stats["A8"] = n

    def step_labels(self):
        n = 0
        for s in self.D.steps:
            st = self.D.state[s["id"]]
            for l in s.get("labels", []):
                k, via = l, ""
                if l in self.D.pins:
                    k = self.D.pins[l]["host"]
                    if not k:
                        continue
                    via = "（标注点所在的“%s”）" % self.D.name(k)
                n += 1
                if st.get(k) == "h":
                    self.add("S1", [s["hash"]], "标注", "步骤 %s「%s」标注了“%s”%s，但这一步把它隐藏了。" % (s["hash"], s["title"], self.D.name(l), via),
                             "隐藏的结构不会显示标注，所以这个标注在页面上看不到。可能是步骤里漏写了显示状态，或者标注写错了结构。", region=s["region"], obj="步骤")
        self.stats["S1"] = n

    def never_shown(self):
        by = collections.defaultdict(list)
        for k in self.visible:
            if not self.D.shown.get(k):
                by[self.D.sub(k)].append(k)
        for sub, ks in sorted(by.items(), key=lambda x: -len(x[1])):
            name = self.D.GNAME.get(sub) or self.D.GNAME.get(self.D.coarse(sub)) or sub
            self.uncovered.append((name, sub, ks))

    @staticmethod
    def unbalanced(t):
        out = []
        for a, b in (("（", "）"), ("(", ")"), ("“", "”"), ("《", "》")):
            depth = 0
            for ch in t:
                depth += (ch == a) - (ch == b)
                if depth < 0:
                    break
            if depth != 0:
                out.append(a + b)
        return out

    def items(self):
        for k in self.visible:
            for f, label in (("zh", "中文名"), ("en", "英文名"), ("d", "说明")):
                yield "结构", k, label, self.M[k].get(f, ""), self.D.region.get(k, "")
        for s in self.D.steps:
            for f, label in (("title", "标题"), ("text", "讲解"), ("note_text", "补充说明")):
                yield "步骤", s["hash"], label, s.get(f, ""), s["region"]

    def grouped(self, code, hits, why):
        for (obj, label, what), xs in sorted(hits.items(), key=lambda x: -len(x[1])):
            ids = [x[0] for x in xs]
            ex = "；".join("%s“%s”" % (self.D.name(k) if obj == "结构" else "步骤 " + k, c) for k, c, _ in xs[:6])
            self.add(code, ids, label, "%d 处%s的%s：%s%s" % (len(xs), obj, label + what, ex, "……" if len(xs) > 6 else ""), why[what] if isinstance(why, dict) else why,
                     region=xs[0][2] if len({x[2] for x in xs}) == 1 else "", obj=obj)

    def brackets(self):
        hits = collections.defaultdict(list)
        for obj, k, label, t, region in self.items():
            bad = self.unbalanced(t)
            if bad:
                hits[(obj, label, "里 %s 不配对" % "、".join(bad))].append((k, t if len(t) < 60 else t[:60] + "…", region))
        self.grouped("F1", hits, "可能是少打了半个括号，也可能是生成名称时截掉了。逐条列出的编号见“编号”一栏。")

    PUNCT = [(re.compile(r"[一-鿿][,;:?!][一-鿿\s]|[一-鿿]\([^)]*\)"), "用了半角标点", "AGENTS.md 要求中文内容用全角标点。"),
             (re.compile(r"\d(?:mm|cm|ml|mL|kg|Hz)\b"), "里数字和单位之间没有空格", "AGENTS.md 要求数字和单位之间加空格，如“10–14 cm”。"),
             (re.compile(r"[一-鿿]\d|\d[一-鿿]"), "里汉字和数字之间没有空格", "本项目其他地方都在汉字和阿拉伯数字之间留一个空格，如“第 3 骶椎”。"),
             (re.compile(r"\d\s*[-~～]\s*\d"), "里数字范围用了连字符或波浪号", "本项目的数字范围写作“10–14”（短横线 –）。")]

    def punctuation(self):
        hits = collections.defaultdict(list)
        for obj, k, label, t, region in self.items():
            if label == "英文名":
                continue
            for rx, what, why in self.PUNCT:
                m = rx.search(t)
                if m:
                    hits[(obj, label, what)].append((k, t[max(0, m.start() - 8): m.end() + 8], region))
        self.grouped("F2", hits, {what: why for rx, what, why in self.PUNCT})

    def bone_vocab(self):
        if not hasattr(self, "_bv"):
            v = set()
            for k in self.visible:
                sub = self.D.sub(k)
                if (k in self.D.parts and (sub.startswith("bone") or sub in ("chest", "teeth"))) or k.startswith("lm:"):
                    v.add(self.plain(self.D.name(k)))
            self._bv = {x for x in v if len(x) >= 2}
        return self._bv

    def terms(self, t):
        return {w for _, _, w in self.scan(t or "", self.bone_vocab())}

    @staticmethod
    def related(a, b):
        return any(x in y or y in x for x in a for y in b)

    def attachments(self):
        mus_by = collections.defaultdict(list)
        for k in self.visible:
            if is_muscle(self.D, k, self.non_muscle):
                mus_by[base_zh(self.D.name(k))].append(k)
        n = 0
        for k in self.visible:
            role = self.M[k].get("att")
            if role not in ("o", "i"):
                continue
            z = base_zh(self.D.name(k))
            x = re.sub(r"(起点|止点)(（[^）]*）)?$", "", z)
            if x not in mus_by:
                continue
            mk = ([m for m in mus_by[x] if self.side(m) == self.side(k)] or mus_by[x])[0]
            d = self.M[k]["d"]
            m = re.search(r"的(?:起点|止点)：([^。]+)", d) or re.search(r"在(.+?)的(?:起点|止点)附着区", d)
            if not m:
                continue
            f = muscle_fields(self.M[mk]["d"])
            want, other = (f["origin"], f["insertion"]) if role == "o" else (f["insertion"], f["origin"])
            ta, tw, to = self.terms(m.group(1)), self.terms(want), self.terms(other)
            if not ta or not tw:
                continue
            n += 1
            if self.related(ta, tw):
                continue
            what, opp = ("起点", "止点") if role == "o" else ("止点", "起点")
            swap = self.related(ta, to)
            self.add("A9", [k, mk], what, "“%s”的说明写它在“%s”；“%s”的说明写%s是“%s”%s。" % (z, m.group(1), x, "起自" if role == "o" else "止于", want, ("，%s才是“%s”" % (opp, other)) if swap else ""),
                     ("附着点写的位置正好是肌的%s，可能把起点和止点标反了。" % opp) if swap else "附着点和肌的说明提到的骨性部位没有重合，可能有一处写错，也可能只是肌的说明没有写全。")
        self.stats["A9"] = n

    MOTION_WORDS = {"elbow": ("屈肘", "伸肘"), "pron": ("旋前", "旋后"), "abd": ("外展", "内收"), "hip": ("屈髋", "伸髋"), "knee": ("屈膝", "伸膝"), "ankle": ("跖屈", "背屈")}

    def motions(self):
        n = 0
        for mo in self.D.MOTIONS:
            words = self.MOTION_WORDS.get(mo["id"])
            if not words:
                continue
            for role, (want, opp) in (("ago", words), ("ant", words[::-1])):
                for k in mo.get(role, []):
                    if k not in self.M:
                        continue
                    d = self.M[k]["d"]
                    n += 1
                    if opp in d and want not in d:
                        self.add("A10", k, "作用", "关节动作演示“%s”把它当作%s（%s），它的说明却只写了“%s”。" % (mo["name"], "主动肌" if role == "ago" else "拮抗肌", want, opp),
                                 "演示的主动肌、拮抗肌名单在 src/content/motions.py，和肌的说明矛盾。")
        self.stats["A10"] = n

    def muscle_gaps(self):
        n, miss = 0, collections.defaultdict(list)
        for k in self.visible:
            if not is_muscle(self.D, k, self.non_muscle):
                continue
            m = self.mus_entry(k)
            if not m:
                continue
            n += 1
            d = self.M[k]["d"]
            if "作用" in d:
                continue
            acts = [re.sub("^使", "", a) for a in re.split("[、，；,]", re.sub("（[^）]*）", "", m[2]))]
            acts = [a for a in acts if len(a) >= 2]
            words = {w for a in acts for w in re.findall(r"[屈伸旋展收提降内外前后跖背][一-鿿]?", a)}
            if acts and not any(a in d for a in acts) and not any(w in d for w in words if len(w) == 2):
                miss[base_zh(self.D.name(k))].append(k)
        for z, ks in sorted(miss.items()):
            m = self.mus_entry(ks[0])
            self.add("A11", ks, "作用", "页面说明里没有写它的作用；肌的起止表里写的是“%s”。" % m[2],
                     "这块肌的说明来自单独写的文字，起止表（src/content/body_muscles.py）里的作用没有显示出来。请确认表里的作用是否正确，需要时补进说明。")
        self.stats["A11"] = n


STRUCT_COLS = ["结构编号", "中文名", "英文名", "分组", "分组编号", "示意", "类型", "说明", "起点", "止点", "作用", "神经支配", "血供",
               "追溯：上一级", "追溯：来源链的起点", "追溯：备注", "脊髓节段", "标注它的步骤", "最早显示它的步骤", "可疑之处"] + VERDICT
STEP_COLS = ["部位", "步骤", "标题", "讲解", "补充说明", "标注的结构", "标注的结构编号", "剖切、动作或影像", "内部编号", "可疑之处"] + VERDICT
COVER_COLS = ["分组", "分组编号", "结构数", "结构编号", "名称"]
FIND_COLS = ["编号", "类别", "检查项", "部位", "对象", "涉及的结构或步骤", "名称", "字段", "发现的问题", "为什么可疑"] + VERDICT
HOW = """怎样填写
  每个表最后两列是“审核结论”和“审核意见”，请只填这两列，其他列不要改（按“结构编号”或“步骤”对回去）。
  结构表、步骤表的审核结论填：正确 / 有误 / 存疑。有误时在审核意见里写正确的说法和依据（教材名称、版次、页码）。
  可疑之处的审核结论填：确有问题 / 不是问题 / 存疑。确有问题时写清应该改哪一处、改成什么。
  一行里有几件事（例如说明里一句对、一句错），结论填“有误”，意见里只写错的那一句。
  拿不准的填“存疑”，不要猜。没审到的行空着。
  用 Excel 打开时文件已带 UTF-8 标记，中文不会乱码；保存时请仍存为 CSV（UTF-8）或另存为 xlsx。
  请把文件复制到别处再填写：重新运行导出会覆盖 dist/review/ 里的文件（已经填过的文件会先改名备份）。
"""


def cell(v):
    if isinstance(v, (list, tuple)):
        v = "、".join(str(x) for x in v)
    v = "" if v is None else str(v)
    return ("'" + v) if v[:1] in ("=", "+", "-", "@") else v


def filled(path, cols):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            r = csv.DictReader(f)
            return any((row.get(c) or "").strip() for row in r for c in cols)
    except (OSError, csv.Error, UnicodeDecodeError):
        return False


def write_csv(path, cols, rows, kept):
    if os.path.exists(path) and filled(path, VERDICT):
        import time
        bak = path[:-4] + ".已填写备份-" + time.strftime("%Y%m%d-%H%M%S") + ".csv"
        shutil.move(path, bak)
        kept.append(os.path.basename(bak))
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([cell(r.get(c, "")) for c in cols])


def structure_row(D, rv, k, refs):
    v = D.META[k]
    kind = "标志点" if k.startswith("lm:") else "肌附着点" if v.get("att") in ("o", "i") else "结构"
    row = {"结构编号": k, "中文名": v.get("zh", ""), "英文名": v.get("en", ""), "分组": D.group_name(k), "分组编号": D.sub(k),
           "示意": "是" if D.schematic(k) else "", "类型": kind, "说明": v.get("d", ""),
           "追溯：上一级": [D.name(x) for x in v.get("tp", [])], "追溯：来源链的起点": v.get("tr", ""), "追溯：备注": v.get("tn", ""), "脊髓节段": v.get("ts", ""),
           "标注它的步骤": D.labelled.get(k, []), "最早显示它的步骤": (D.shown.get(k) or [""])[0], "可疑之处": refs.get(k, [])}
    if is_muscle(D, k, rv.non_muscle):
        f = muscle_fields(v.get("d", ""))
        row.update({"起点": f["origin"], "止点": f["insertion"], "作用": f["action"], "神经支配": f["nerve"], "血供": f["blood"]})
    return row


def step_row(D, s, refs):
    extra = []
    if s.get("clip"):
        extra.append("剖切（%s）" % {"x": "矢状面", "y": "横断面", "z": "冠状面", "short": "心短轴面"}.get(s["clip"].get("axis"), s["clip"].get("axis")))
    if s.get("motion"):
        extra.append("关节动作：%s" % s["motion"])
    if s.get("ct"):
        extra.append("影像对照")
    return {"部位": D.RNAME.get(s["region"], s["region"]), "步骤": s["hash"], "标题": s.get("title", ""), "讲解": s.get("text", ""), "补充说明": s.get("note_text", ""),
            "标注的结构": [D.name(l) for l in s.get("labels", [])], "标注的结构编号": s.get("labels", []), "剖切、动作或影像": extra, "内部编号": s["id"], "可疑之处": refs.get(s["hash"], [])}


def export(out):
    if not os.path.exists(os.path.join(WEB, "index.html")):
        print("没有找到 dist/web/index.html，先运行：python dev.py build")
        return 1
    D = Data(WEB)
    mods = load_content()
    rv = Review(D, mods)
    F = rv.run()
    per = collections.Counter()
    refs = collections.defaultdict(list)
    for f in F:
        per[f["code"]] += 1
        f["no"] = "%s-%03d" % (f["code"], per[f["code"]])
        for x in f["ids"].split("、"):
            refs[x].append(f["no"])
    os.makedirs(out, exist_ok=True)
    kept, files = [], []
    by_region = collections.defaultdict(list)
    for k in D.META:
        if D.kind(k) != "none":
            by_region[D.region[k]].append(k)
    gorder = {g: i for i, g in enumerate(D.GORDER)}
    for i, r in enumerate(D.ROrder, 1):
        ks = sorted(by_region.get(r, []), key=lambda k: (k.startswith("lm:"), gorder.get(D.coarse(D.sub(k)), 999), D.sub(k), base_zh(D.name(k)), k))
        name = "结构_%02d_%s.csv" % (i, D.RNAME[r])
        write_csv(os.path.join(out, name), STRUCT_COLS, [structure_row(D, rv, k, refs) for k in ks], kept)
        files.append((name, "%d 个结构" % len(ks)))
    write_csv(os.path.join(out, "步骤.csv"), STEP_COLS, [step_row(D, s, refs) for s in D.steps], kept)
    files.append(("步骤.csv", "%d 个步骤" % len(D.steps)))
    rows = [{"编号": f["no"], "类别": Review.KIND[f["code"]], "检查项": Review.TITLE[f["code"]], "部位": D.RNAME.get(f["region"], ""), "对象": f["obj"],
             "涉及的结构或步骤": f["ids"], "名称": f["names"], "字段": f["field"], "发现的问题": f["problem"], "为什么可疑": f["reason"]} for f in F]
    write_csv(os.path.join(out, "可疑之处.csv"), FIND_COLS, rows, kept)
    files.append(("可疑之处.csv", "%d 条" % len(F)))
    hidden = [k for k in D.META if D.kind(k) == "none"]
    write_csv(os.path.join(out, "不显示的条目.csv"), STRUCT_COLS, [structure_row(D, rv, k, refs) for k in hidden], kept)
    files.append(("不显示的条目.csv", "%d 条，页面上看不到，不用审" % len(hidden)))
    write_csv(os.path.join(out, "步骤没有显示的结构.csv"), COVER_COLS,
              [{"分组": name, "分组编号": sub, "结构数": len(ks), "结构编号": ks, "名称": [D.name(k) for k in ks]} for name, sub, ks in rv.uncovered], kept)
    files.append(("步骤没有显示的结构.csv", "%d 个分组、%d 个结构，不算问题，供安排审核顺序和补步骤参考" % (len(rv.uncovered), sum(len(ks) for _, _, ks in rv.uncovered))))
    lines = ["人体逐层解剖：内容审核表", "由 tools/content_review.py 从 dist/web/index.html 生成。说明见仓库里的 docs/content-review.md。", "", "文件"]
    lines += ["  %-24s %s" % (n, t) for n, t in files]
    lines += ["", HOW, "自动核对（每一条都要人来判断，不一定是错）"]
    for code, kind, title in Review.CHECKS:
        st = rv.stats.get(code)
        lines.append("  %-4s %-6s %s：%d 条%s" % (code, kind, title, per[code], ("（核对了 %d 处）" % st) if st else "") + ("；" + rv.notes[code] if code in rv.notes else ""))
    shown = sum(1 for k in D.META if D.kind(k) != "none" and D.shown.get(k))
    lab = sum(1 for k in D.META if D.kind(k) != "none" and D.labelled.get(k))
    vis = sum(1 for k in D.META if D.kind(k) != "none")
    lines += ["", "覆盖情况", "  页面上能看到的结构和标志点 %d 个，其中 %d 个至少在一个步骤里显示，%d 个至少在一个步骤里被标注。" % (vis, shown, lab),
              "  有 %d 个分组共 %d 个结构不在任何步骤里显示，只能从目录或搜索里打开，清单见“步骤没有显示的结构.csv”。" % (len(rv.uncovered), sum(len(ks) for _, _, ks in rv.uncovered))]
    text = "\n".join(lines) + "\n"
    with open(os.path.join(out, "汇总.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(text)
    print(text)
    for b in kept:
        print("注意：原来的文件里已经填了审核结论，已改名保存为", b)
    print("已写到", out)
    return 0


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__); return 0
    out = os.path.abspath(args[args.index("--out") + 1]) if "--out" in args else OUT
    return export(out)


if __name__ == "__main__":
    sys.exit(main())
