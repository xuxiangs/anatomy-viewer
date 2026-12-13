# AGENTS.md

给在本仓库工作的 AI 编程助手（Codex、Claude Code 等）的说明。人看的说明在 README.md 和 docs/。

## 项目是什么

中文的人体逐层解剖 3D 查看器，面向医学生。`src/build.py` 把页面源码（`src/web/`）、中文内容（`src/content/`）和中间网格（`data/meshes/`）拼成单文件网页，写到 `dist/`。网页用 three.js r128 在浏览器里渲染，没有后端。

## 命令

```bash
python dev.py check        # 检查依赖（numpy、scipy）和数据
python dev.py build        # 生成 dist/。首次约 1 分钟，之后约 10 秒（网格压缩结果缓存在 data/cache/）
python dev.py watch        # 本地预览 http://localhost:8080 ，改动后自动生成并刷新
python dev.py find 关键词   # 按中文名、英文名或编号查结构编号
python dev.py test         # 单元测试（tests/），需要 Node.js 18 或更新的版本，不用安装依赖
python tools/smoke_test.py [区域...]   # 无头浏览器逐步检查，需要 Playwright；没有显卡时加 --soft
python dev.py review       # 导出给解剖学老师审核的表格和自动核对结果到 dist/review/，见 docs/content-review.md
```

## 改什么在哪里

- 交互、加载、渲染、搜索、追溯、动作、CT：`src/web/app/`，一个文件一个模块（接口表见 docs/architecture.md）。
- 布局和样式：`src/web/head.html`。着色器：`src/web/shaders.js`。
- 全身的解剖步骤：`src/content/body_steps.py`（`STEPS`、`REGIONS`）。胸部的步骤和说明：`src/content/thorax.json`。
- 中文名：`src/content/body_zh1.py`、`body_zh2.py`、`body_zh3.py`。改名和整段覆盖说明：`fixes_meta.py`（`ZHN`、`D`）。
- 说明文字：`desc_body.py`、`desc_body2.py`、`desc_body3.py`。
- 肌的起止、神经和血供：`body_muscles.py`、`muscle_supply.py`。
- 来源追溯：`trace_tree.py`。皮节：`skin_meta.py`。关节动作：`motions.py`。
- 分组、颜色和隐藏的结构：`body_meta.py`。
- 新几何：`pipeline/`（见 `pipeline/README.md`）。

详细说明见 docs/development.md，架构见 docs/architecture.md，界面和交互的约定见 docs/ui-details.md。

## 必须遵守

- **不要手改 `dist/`**，它由 build.py 生成；`data/cache/` 可以随时删除。
- **完成标准：**
  - `python dev.py build` 成功，输出里是"步骤检查：0 条新警告"；
  - 改到的步骤或功能在预览里看过，浏览器控制台没有报错；
  - 改了 `src/web/app/` 时，`python dev.py test` 要全部通过；改了页面程序或步骤时，最好再跑一遍 `tools/smoke_test.py`。
- 已知的无害警告在 `src/content/known_warnings.json`。只有确认无害时才往里加，不要用它掩盖拼错的编号。
- **保持离线版可用：**`dist/offline/` 要能直接双击打开（`file://`）。离线时数据通过 `<script>` 加载（`window.OFFLINE`、`fetchLocal`），新增的数据文件也要走这条路。不要引入 ES modules 或 CDN 依赖。
- **页面代码保持现有风格：**`var`、函数声明，不依赖打包工具。`__META__`、`__STEPS__` 等占位符由 build.py 替换。
- **模块的写法：**`src/web/app/` 里每个文件是一个 `AV.module('名字', function (名字) { … })`。别的模块的东西一律写“模块.名字”（如 `Render.invalidate()`、`State.selected`），开头用 `AV.use('模块名')` 引入，变量名是模块名首字母大写；要给别的模块用的函数和数据，挂到自己名下导出。不要写 `import` 或 `export`。新文件用两位数字开头来决定加载顺序。生成时会检查这些约定。
- **模块之间的通知：**要求重画用 `AV.redraw()`。特性模块（外观、测距、自测、动作演示、影像对照、追溯、着色器预编译）不能被别的模块引入，要用到它们的地方改用 `AV.emit` / `AV.on` 发通知，或用 `AV.ask` 提问。加了新的通知，要写进 docs/architecture.md 的通知表，测试会核对。
- **改了能单独测的逻辑，就在 `tests/` 里加或改测试。**需要测私有函数时用 `tests/load.js` 的 `expose`，不要为了测试去扩大模块的接口。
- **标本区上的文字和线条：**直接画在标本画面上的元素（提示文字、引线等），颜色用 `head.html` 里的 `--s-*` 变量，它们跟着标本区的底色变；不要用页面主题色。
- **改了结构的显示状态，要走 `paint(id)`：**它会把合批标记为需要重建（`batchMark`）。不要绕过它直接改材质或 `visible`，否则合批绘制会画出过时的状态。
- **性能：**转动时只画低分辨率、不算阴影和环境光遮蔽；不要在每帧的渲染路径里加遍历全部结构的操作。改着色器、合批或剖切之前先看 `docs/performance.md`：组织着色器里的噪声函数只能在统一计算的那一段调用，着色器程序变体要保持有限。静止后的多帧累积和近看时的网格细分也在这份文档里（第十三、十四节）。
- **坐标：**单位 mm，+x 指向身体左侧，+y 向上，+z 向前；正中矢状面约在 x = -22.8。
- **结构编号：**`b_` 来自原始模型；`x_` 是补充结构（`b_ext` 块）；`s_` 是示意血管和神经（`b_sch`）；`derm_`、`cutan_` 是皮节和皮神经分布区（`b_skin`）。左右用后缀 `_l`、`_r`。胸部块（`z`、`zx`）的编号较短，例如 `tv`、`mv`。
- **中文内容：**
  - 用规范的解剖学名词，与国内《系统解剖学》《局部解剖学》教材一致；
  - 全角标点，数字和单位之间加空格，如"10–14 cm"；
  - 推算或示意的结构，要在说明或步骤的 `note` 里写明；
  - 没有把握的解剖事实不要写，宁可留空，交给人核对。
  - 改了内容以后运行 `python dev.py review`：`dist/review/可疑之处.csv` 现在是 0 条，冒出来的每一条都是这次改动带来的，要处理掉。它只报告，不改内容。确认是规范名称、只是模型里没有的神经和动脉名，登记到 `src/content/review_known.json`。
- **编码：**所有文本文件都用 UTF-8。Python 脚本在 Windows 上会自动切到 UTF-8 模式，不要删掉文件开头那段代码。
- **许可：**原创代码用 MIT。模型数据来自 BodyParts3D（CC BY 4.0）和 Z-Anatomy（本项目所用版本为 CC BY-SA 4.0）。第三方素材分别适用上游条款。保留 LICENSE、NOTICE.md、第三方许可证和页面里的署名。

## 技能

`.agents/skills/` 里有分步骤的操作说明：
- 加或改解剖步骤：`add-dissection-step`
- 改名称和说明：`edit-structure-text`
- 生成和检查：`build-and-verify`
- 重新计算几何：`regenerate-geometry`
- 部署到服务器：`deploy-server`

`.claude/skills/` 是同一份副本，改的时候两边都要改。
