# Joint motion demos: joint centre, rotation axis and limb direction measured from the bones; prime movers and antagonists.
import numpy as np
import re


def build(V, META, MID):
    """V: id -> vertices. returns list of motion dicts for the viewer"""
    def ids_of(*names, side="r"):
        out = []
        for k, m in META.items():
            z = re.sub(r"（[左右]）$", "", m.get("zh", ""))
            if z in names and (k.endswith("_" + side) or ("（右）" if side == "r" else "（左）") in m.get("zh", "")) and not k.startswith(("att", "a_", "lm:", "derm", "cutan")):
                out.append(k)
        return out
    def top(v, f=0.05): return v[v[:, 1] >= np.quantile(v[:, 1], 1 - f)].mean(0)
    def bot(v, f=0.05): return v[v[:, 1] <= np.quantile(v[:, 1], f)].mean(0)
    def unit(x): return x / np.linalg.norm(x)
    def orient(axis, c, probe, want):
        """flip axis so that rotating `probe` by a small positive angle moves it along `want`"""
        a = unit(axis); v = probe - c
        moved = v + 0.05 * np.cross(a, v)
        return a if (moved - v) @ want > 0 else -a
    hu, ra, ul = V["b_humerus_r"], V["b_radius_r"], V["b_ulna_r"]
    fe, ti, fi = V["b_femur_r"], V["b_tibia_r"], V["b_fibula_r"]
    S = top(hu, 0.04)
    dist = hu[hu[:, 1] < np.quantile(hu[:, 1], 0.06)]
    me, le = dist[np.argmax(dist[:, 0])], dist[np.argmin(dist[:, 0])]          # right side: medial is +x
    E = (me + le) / 2
    W = (bot(ra, 0.03) + bot(ul, 0.03)) / 2
    rh, uh = top(ra, 0.04), bot(ul, 0.03)
    H = top(fe, 0.03)
    kd = fe[fe[:, 1] < np.quantile(fe[:, 1], 0.05)]
    K = kd.mean(0) + np.array([0, 8, 0])
    A = (bot(ti, 0.015) + bot(fi, 0.015)) / 2 + np.array([0, -10, 0])
    arm_box = [[-1e4, -1e4, -1e4], [MID - 120, S[1] + 60, 1e4]]
    leg_box = [[-1e4, -1e4, -1e4], [MID - 8, H[1] + 40, 1e4]]
    leg_box2 = [[-1e4, -1e4, -1e4], [MID - 8, H[1] - 120, 1e4]]
    M = []
    def mo(id_, name, c, axis, d, L, amp, box, ago, ant, text, twist=False, fixed=(), neg=0.0, ago2=(), ant2=()):
        M.append(dict(id=id_, name=name, c=[round(float(x), 2) for x in c], axis=[round(float(x), 4) for x in axis], dir=[round(float(x), 4) for x in unit(d)],
                      L=L, amp=amp, neg=neg, box=box, ago=ago, ant=ant, ago2=list(ago2), ant2=list(ant2), text=text, twist=twist, fixed=list(fixed)))
    ax = orient(le - me, E, W, np.array([0, 0, 1.0]))
    mo("elbow", "屈肘和伸肘", E, ax, W - E, 22, 125, arm_box,
       ids_of("肱二头肌长头", "肱二头肌短头", "肱肌", "肱桡肌"), ids_of("肱三头肌长头", "肱三头肌外侧头", "肱三头肌内侧头", "肘肌"),
       "屈肘的主动肌是肱肌、肱二头肌和肱桡肌（红色，收缩变短），拮抗肌是肱三头肌和肘肌（蓝色，被拉长）。肘关节是肱尺关节为主的滑车关节，只能绕冠状轴屈伸，活动范围约 0°–145°。")
    ax2 = orient(uh - rh, (rh + uh) / 2, bot(ra, 0.03), np.array([0, 0, 1.0]))
    mo("pron", "前臂旋前和旋后", (rh + uh) / 2, ax2, W - E, -float(np.linalg.norm(W - E)), 140, arm_box,
       ids_of("旋前圆肌肱头（浅头）", "旋前圆肌尺头（深头）", "旋前方肌"), ids_of("旋后肌", "肱二头肌长头", "肱二头肌短头"),
       "旋前时桡骨下端绕尺骨头向内转，桡、尺骨交叉，手掌转向后（红色：旋前圆肌、旋前方肌）；旋后时桡骨转回与尺骨平行（蓝色：旋后肌和肱二头肌，后者是最有力的旋后肌）。转动轴从桡骨头中心到尺骨头，尺骨基本不动。",
       twist=True, fixed=[k for k in ("b_ulna_r", "b_humerus_r")])
    ax3 = orient(np.array([0, 0, 1.0]), S, E, np.array([-1.0, 0, 0]))
    mo("abd", "肩关节外展", S, ax3, E - S, 34, 90, arm_box,
       ids_of("三角肌肩峰部", "冈上肌"), ids_of("背阔肌", "大圆肌", "胸大肌胸肋部", "胸大肌腹部"),
       "外展的主动肌是三角肌（中部）和冈上肌，冈上肌负责起始的 15° 左右。演示只转动盂肱关节到 90°；真实的上举还需要肩胛骨同时向上回旋（肩肱节律约 2:1），这里没有模拟。")
    ax4 = orient(np.array([1.0, 0, 0]), H, K, np.array([0, 0, 1.0]))
    mo("hip", "屈髋", H, ax4, K - H, 36, 95, leg_box,
       ids_of("髂肌", "腰大肌", "股直肌", "缝匠肌", "阔筋膜张肌"), ids_of("臀大肌", "股二头肌长头", "半腱肌", "半膜肌"),
       "屈髋的主动肌是髂腰肌（髂肌和腰大肌），股直肌、缝匠肌和阔筋膜张肌协助；拮抗肌是臀大肌和腘绳肌。屈膝时屈髋可达 120° 以上，伸膝时受腘绳肌牵拉只有 90° 左右。")
    ax5 = orient(np.array([1.0, 0, 0]), K, A, np.array([0, 0, -1.0]))
    mo("knee", "屈膝", K, ax5, A - K, 26, 120, leg_box2,
       ids_of("股二头肌长头", "股二头肌短头", "半腱肌", "半膜肌", "腓肠肌内侧头", "腓肠肌外侧头", "腘肌"), ids_of("股直肌", "股内侧肌", "股外侧肌", "股中间肌"),
       "屈膝的主动肌是腘绳肌（股二头肌、半腱肌、半膜肌），腓肠肌和腘肌协助；拮抗肌是股四头肌。伸膝最后约 15° 时股骨相对胫骨内旋（“锁扣”），屈膝开始时腘肌把它解锁。")
    toe = V["b_distal_phalanx_of_second_finger_of_foot_r"].mean(0)
    ax6 = orient(np.array([1.0, 0, 0]), A, toe, np.array([0, -1.0, 0]))
    mo("ankle", "踝关节跖屈和背屈", A, ax6, toe - A, 9, 45, [[-1e4, -1e4, -1e4], [MID - 8, A[1] + 140, 1e4]],
       ids_of("腓肠肌内侧头", "腓肠肌外侧头", "比目鱼肌", "胫骨后肌", "腓骨长肌", "腓骨短肌"), ids_of("胫骨前肌", "趾长伸肌", "拇长伸肌（足）", "第三腓骨肌"),
       "跖屈（足尖向下）的主动肌是小腿三头肌（腓肠肌和比目鱼肌），胫骨后肌和腓骨长、短肌协助；背屈的主动肌是胫骨前肌、趾长伸肌和拇长伸肌。颜色随方向互换：红色是正在收缩的一组。距小腿关节背屈约 20°、跖屈约 50°。",
       neg=-0.45)
    return M
