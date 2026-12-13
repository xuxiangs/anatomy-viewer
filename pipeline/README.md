# 几何管线

这里的脚本负责计算网格，并写到 `data/meshes/`。生成网页只需要 `data/meshes/` 里现成的数据，**日常开发不用运行这里的任何脚本**。

## 可以直接运行的脚本

这几个脚本只依赖 `data/meshes/`。依赖包装在 `requirements-pipeline.txt` 里，其中 mathutils 也可以换成 Blender 的 bpy。

| 脚本 | 生成 | 内容 |
|---|---|---|
| `body_schematic.py` | `b_sch.*`、`sch_paths.pkl` | 按周围结构推算的示意血管和神经 |
| `body_extra.py` | `b_ext.*` | 腹膜和腹膜形成的结构、三层脑膜、管和间隙、肾内部结构，以及补充的小结构 |
| `body_skin.py` | `b_skin.*` | 皮节和皮神经分布区（需要先生成过一次网页，因为要读 `dist/web/index.html`） |

运行方式：

```bash
python pipeline/body_schematic.py
python pipeline/body_extra.py                    # 全部重算
python pipeline/body_extra.py "" perit folds     # 只重算其中几部分：brain perit folds nerves small spaces kidney
python pipeline/body_skin.py
python dev.py build                              # 生成网页时，只会重新压缩改过的块
```

不带参数时，脚本默认读写 `data/meshes/`；第一个参数可以指定别的目录。`body_extra.py` 会用到 `body_schematic.py` 生成的 `sch_paths.pkl`。

## 上游脚本（需要原始数据）

下面这些脚本从 Z-Anatomy 的原始 Blender 文件导出、减面、分块，生成 `data/meshes/` 里的基础网格。它们需要原始文件和约 500 MB 的缓存，**这里没有附带**，而且要在 Blender（bpy）里运行。

- `export_z3.py`、`post_z.py`：从原始文件导出网格并后处理，包括瓣膜、示意结构和标志点；有胸部和全身两种模式；
- `body_parts.py`：给全身结构分组、分部位；
- `split_viscera.py`：按教材的分界切分肠管；
- `post_hi.py`：生成高精度网格包；
- `export_lm.py`：导出标注锚点；
- `export_z2.py`、`export_heart.py`、`export_hra*.py`、`ext_*.py`、`valves.py`：较早版本的脚本，保留作参考；
- `common_out.py`、`schematic.py`：公共函数，例如写出网格块、生成管状血管。

原始模型：https://github.com/Z-Anatomy/Models-of-human-anatomy
