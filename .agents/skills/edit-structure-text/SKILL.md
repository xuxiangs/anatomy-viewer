---
name: edit-structure-text
description: Change a structure's Chinese name, description, muscle attachments, innervation, blood supply or source-tracing data in this anatomy viewer. Use for 名称、说明、起止、神经支配、血供、追溯来源 corrections or additions.
---

# 改结构的名称和说明

## 先确定结构

运行 `python dev.py find <关键词>`，查到编号、中文名、英文名和所在的块。

## 文件和优先级

后面的覆盖前面的：

1. **中文名：**`src/content/body_zh1.py`、`body_zh2.py`、`body_zh3.py`（按英文名对照）。单个改名写在 `src/content/fixes_meta.py` 的 `ZHN` 里，按编号对照。
2. **说明：**`src/content/desc_body.py`、`desc_body2.py`、`desc_body3.py`（按英文名对照）。整段替换写在 `fixes_meta.py` 的 `D` 里。
3. **肌：**
   - 起止和作用：`body_muscles.py`；
   - 神经支配和血供：`muscle_supply.py`。生成时会自动在说明末尾加上"由…支配。""血供：…。"。
4. **来源追溯：**`trace_tree.py`。文本表的格式见文件开头，例如"子 > 父1 | 父2 ; 备注"、`@root:`。脊髓节段在 `SEG` 里。
5. **皮节和皮神经：**`skin_meta.py`。
6. **胸部块（编号如 `tv`、`mv`）：**在 `src/content/thorax.json` 的 `META` 里。
7. **补充结构（`x_` 开头）和示意结构（`s_` 开头）：**说明由 `pipeline/body_extra.py`、`body_schematic.py` 写进 `data/meshes/b_ext.meta.json` 和 `b_sch.meta.json`。
   - 小改：直接改这两个 JSON；
   - 要长期保留：同时改脚本里的文字，否则重新运行脚本时会被覆盖。

## 写作规范

- 名词与国内《系统解剖学》《局部解剖学》教材一致。左右写成"（左）""（右）"。
- 用全角标点，数字和单位之间加空格（"约 7 cm"），范围用"–"。
- 说明先讲位置和形态，再讲毗邻、功能和临床要点，一般 2 到 5 句。
- 推算或示意的结构要写明"示意"。
- 没有把握的事实不要写，在回复里提出来让人核对。

## 检查

- 按 `build-and-verify` 技能生成，确认"0 条新警告"。
- 在预览里点选这个结构，看名称和说明是否正确；用搜索框搜中文名和别名，确认能搜到。
