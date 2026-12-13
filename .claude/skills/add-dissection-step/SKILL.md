---
name: add-dissection-step
description: Add or change a layer-by-layer dissection step (camera, visible structures, labels, clipping, motion, CT) in this anatomy viewer. Use when asked to add, reorder, fix or improve a 解剖步骤 / step for any body region.
---

# 加或改解剖步骤

全身的步骤在 `src/content/body_steps.py` 的 `STEPS` 列表里；胸部（心、肺、纵隔）的在 `src/content/thorax.json`。

## 步骤

1. 先读 `STEPS` 里同一部位（`region`）的前后几步，保持讲解顺序：由浅入深、先整体后局部。
2. 查出要用的结构编号：`python dev.py find <中文名或英文名>`，例如 `python dev.py find 尺神经 右`。
   - 不要凭记忆编造编号。查不到的结构就是没有，不能写。
   - 整组可以用分组名（如 `mus_ul`、`bone_pel`），见 `src/content/body_meta.py` 的 `GNAME`。
3. 写一个 `dict`，字段如下：
   - `id`：小写加下划线，前缀表示部位，如 `ul_`、`abd_`；
   - `region`、`title`；
   - `cam`：镜头方向，x 指向身体左侧，y 向上，z 向前；
   - `frame`、`frame_k`：镜头对准哪些结构，以及缩放；
   - `text`：右侧的讲解；
   - `states`：用 `S(...)` 和 `M(...)` 组合。`s` 实体，`g` 半透明，没写到的结构隐藏；
   - `labels`：标注，6 到 12 个为宜；
   - 可选：`note`（补充说明）、`clip`（剖切）、`hl`（高亮）、`motion`（动作演示，见 `motions.py`）、`ct=True`（CT 对照）。
   照着相邻步骤的写法来写。
4. `text` 写成教材风格的中文：
   - 先讲看到了什么，再讲关系和临床要点，3 到 6 句；
   - 用全角标点，数字和单位之间加空格；
   - 涉及推算或示意的结构，在 `note` 里说明。
5. 生成并检查：按 `build-and-verify` 技能操作。必须是"0 条新警告"。
6. 在预览里打开这一步（`http://localhost:8080/#<region>-<序号>`），确认镜头、显示和标注合理，控制台没有报错。

## 注意

- 步骤的序号由列表顺序决定。在中间插入新步骤，后面步骤的网址序号会变。
- 只加载需要的块：`states` 里引用的结构决定要下载哪些部位的数据，不要随手把整个身体都设成可见。
