---
name: regenerate-geometry
description: Recompute generated meshes (schematic vessels and nerves, peritoneum, meninges, spaces, kidney interior, dermatomes) with the scripts in pipeline/ and rebuild. Use when a structure's shape, position or extent must change, or a new generated structure is needed.
---

# 重新计算几何

只在要改结构的**形状**时才需要。改名称、说明或步骤用不到这个技能。

## 准备

运行 `python -m pip install -r requirements-pipeline.txt`，需要 numpy、scipy、scikit-image，以及 mathutils 或 bpy。

## 哪个脚本管哪些结构

| 结构 | 脚本 | 输出 |
|---|---|---|
| 示意血管和神经（`s_` 开头） | `pipeline/body_schematic.py` | `data/meshes/b_sch.*`、`sch_paths.pkl` |
| 腹膜和腹膜形成的结构、脑膜、管和间隙、肾内部、补充的小结构（`x_` 开头） | `pipeline/body_extra.py [目录] [brain perit folds nerves small spaces kidney]` | `data/meshes/b_ext.*` |
| 皮节和皮神经分布区（`derm_`、`cutan_` 开头） | `pipeline/body_skin.py` | `data/meshes/b_skin.*` |

原始模型里的结构（`b_` 开头）来自上游导出，需要 Z-Anatomy 的原始文件和 Blender，见 `pipeline/README.md`，这里改不了。

## 步骤

1. 改之前先备份要动的块，例如：
   `copy data\meshes\b_ext.bin data\meshes\b_ext.bin.bak`
   `.manifest.json` 和 `.meta.json` 也要一起备份。
2. 修改脚本，只重算需要的部分，例如 `python pipeline/body_extra.py "" perit folds`。
3. 运行 `python dev.py build`。只有改过的块会重新压缩。
4. 在预览里对照周围结构检查：
   - 位置：用剖切和半透明看；
   - 有没有穿插；
   - 法线方向：剖面封口颜色是否正常；
   - 标注锚点是否合理。
5. 新结构要有中文名和说明，见 `edit-structure-text`；要放进合适的步骤，见 `add-dissection-step`。
6. 最后按 `build-and-verify` 技能检查一遍。

## 注意

- `body_extra.py` 的 `folds`（肝圆韧带）和 `nerves`（眶上神经、滑车上神经）会读 `body_schematic.py` 生成的 `sch_paths.pkl`。改了这些示意神经或血管后，要重算这两部分。
- `body_skin.py` 会读 `dist/web/index.html`，所以要先生成过一次网页。
- 推算出来的结构要在说明里写明"示意"。
