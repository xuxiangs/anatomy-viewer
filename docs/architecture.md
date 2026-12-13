# 架构

## 数据流

```
Z-Anatomy 原始 Blender 文件 ──(pipeline/ 上游脚本，需要 Blender)──┐
                                                                 ▼
pipeline/body_schematic.py · body_extra.py · body_skin.py ──► data/meshes/   每个部位一块：<块>.bin + <块>.manifest.json
                                                                 │
src/content/（名称、说明、步骤……） + src/web/（程序、样式、着色器）
                                                                 ▼
                                                        src/build.py
                                                                 ▼
             dist/web/（在线版，three.js 走 CDN；test.html 带测试钩子）
             dist/offline/（离线版，数据是 data/*.js，双击打开）
             dist/server/（服务器版，数据是二进制，附 serve.py）
             dist/structures.tsv（结构编号索引，dev.py find 用）
```

## 网格块（data/meshes）

每个部位一块，块名就是编号：
- `b0`：全身骨骼，首屏只加载这一块；
- `z`、`zx`：胸部（心、肺、纵隔，以及胸壁、颈根部）；
- `b_head`、`b_cns`、`b_abd`、`b_pel`、`b_back`、`b_ul`、`b_ll`：头颈、脑和脊髓、腹、盆、背、上肢、下肢；
- `b_sch`、`b_ext`、`b_skin`：示意血管和神经、补充结构、皮节；
- `zh_*`、`hb_*`：高精度网格包，近看时按需替换。

`<块>.manifest.json` 的字段：
- `min`、`ext`：坐标量化范围。顶点坐标存成 16 位整数，`坐标 = q / 65535 × ext + min`，单位 mm。
- `parts[]`：每个结构一项。
  - `id` 编号，`group` 分组；
  - `nv`、`ni`：顶点数和索引数；`vo`、`io`：顶点和索引在 `.bin` 里的字节偏移；
  - `big`：索引是否用 32 位；
  - `ao`、`af`：每顶点 1 字节的属性偏移。着色器里叫 `aOut`、`aFat`，用于组织质感；
  - `la`：6 个标注锚点，每个是坐标加法线；
  - `src`：对应原始模型里的对象名。
- 胸部块额外有 `axis`、`lvc`、`lvr`：心的长轴，用于心脏切面。

`src/build.py` 打包时会做这些处理：
- 给空腔脏器加内壁（`WALL`，生成后标记 `hol`）；
- 标记不封闭的网格（`open`）；
- 加上标注点（`pins`）；
- 压缩：三角形按 Morton 曲线排序，顶点和索引做差分，再按字节拆分，最后整体 gzip，标记 `gz: 1`；
- 写成 `dist/*/data/<块>.m.json` 和 `<块>.wasm`。`.wasm` 只是借用的扩展名，内容是 gzip 数据，不是 WebAssembly。

## 页面运行时（src/web/app/）

页面程序分成三十来个模块，一个文件一个模块，外加一个核心文件。`build.py` 按下面的顺序把它们接起来，包在一个函数里嵌进页面：`app/00-core.js`，然后是 `app/` 下按文件名排序的各个模块，`shaders.js` 排在 `00-structures.js` 后面。不用 ES modules，也不用打包工具，离线版照样能双击打开。

### 模块的写法

```js
AV.module('clip', function (Clip) {
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Render = AV.use('render');
  Clip.applyClip = applyClip;
  var clip = { on: false, axis: 'short', pos: 0, flip: false }; Clip.clip = clip;
  function applyClip() { … Render.invalidate(); … }
});
```

- **自己的东西直接写名字，别的模块的东西一律写“模块.名字”**，例如 `Render.invalidate()`、`State.selected`、`Scene.camera`。
- **引入：**文件开头用 `AV.use('模块名')` 取得别的模块，变量名固定是模块名首字母大写。`$` 是 `AV.$`，按编号取页面元素。
- **导出：**只有挂到自己名下的东西别的模块才用得到，其余都是私有的。
  - 函数在文件开头统一导出（`Clip.applyClip = applyClip;`）；
  - 不会被重新赋值的数据，在声明的那一行后面导出（`Clip.clip = clip;`）；
  - 会被重新赋值的状态（如 `State.selected`、`Specimen.parts`、`Steps.stepIndex`）直接放在模块名下，本模块里也这样写，这样各处看到的始终是同一个值。
- **加载顺序：**模块按文件名顺序执行。函数里可以调用任何模块；模块最外层直接执行的语句，只能用排在前面的模块。
- **核心文件 `00-core.js`：**`AV.$`、`AV.use`、`AV.module`、`AV.fail()`，以及下一节的 `AV.redraw`、`AV.on`、`AV.emit`、`AV.ask`。浏览器不支持 WebGL 时调用 `AV.fail()`，后面的模块就不再执行。
- **Worker：**它的代码是用 `data` 模块里几个函数的源码拼出来的（`decode`、`gunzip`、`unfilter`、`meshData`、`refine`、`workerMain`），这几个函数不能用它们之外的任何名字。

`build.py` 在生成时检查三件事，不满足就报错停下：每个文件是一个与文件名同名的 `AV.module`；`AV.use` 的模块存在，而且变量名合乎上面的约定；用到的“模块.名字”确实被那个模块导出了。

### 模块之间的通知

有些事不值得让两个模块直接认识：渲染模块每帧要让动作演示走一步，切面变了影像对照要重画。这类联系通过核心文件里的三个函数传递：

- `AV.redraw(n)`：要求重画。`render` 模块提供实现，其他模块不用为了这一件事引入它。
- `AV.on(名字, 函数)` 和 `AV.emit(名字, a, b)`：发通知。收到通知的函数按登记的先后（也就是模块加载的先后）依次执行。
- `AV.ask(名字, a)`：提问。返回第一个非空的回答，没人回答时是 `null`。

| 通知 | 方式 | 谁发出 | 含义 | 谁在听 |
|---|---|---|---|---|
| `content` | emit | `chunks`、`motion`、`trace`、`quiz`、`state` | 画面内容变了，编号图要重算 | `state`（版本号加一）、`vis` |
| `rebatch` | emit | `chunks`、`clip`、`motion` | 所有合批都要重建 | `batch` |
| `clip` | emit | `clip`，切面生效以后 | 切面的开关或位置变了 | `ct`（重画断层） |
| `clipedit` | emit | `clip`、`quiz` | 手动调整了切面或分解，或自测收起切面 | `measure`（清除测距）、`steps`（保留手动调整） |
| `leave` | emit | `steps`，换步骤、改显示状态之前 | 要离开当前步骤了 | `motion`、`trace`、`ct`、`search` |
| `started` | emit | `start`，初始化首个步骤后 | 可以定位启动期间已确认的搜索结果 | `search` |
| `step` | emit | `steps`，新步骤的显示状态画好以后 | 进入了新步骤 | `look`、`measure`、`ct` |
| `selected` | emit | `state`，“所选结构”卡片写好以后 | 展示这个结构或标志点 | `trace`（追溯按钮）、`steps`（相关步骤） |
| `pick` | emit | `state` | 选中结构或取消选中 | `chunks`（取消之前等待数据的操作）、`ct`（同步描边） |
| `inspect` | emit | `state` | 查看搜索结果或单独看一个结构，参数是结构编号 | `chunks`、`measure`、`steps`（标志点的周围结构）、`labels`、`motion` |
| `endquiz` | emit | `steps`、`state`，跳到别处之前 | 请结束正在进行的自测 | `quiz` |
| `quizstart` | emit | `quiz` | 自测开始了 | `measure`、`chunks`、`trace` |
| `endtrace` | emit | `state` | 请结束追溯，参数为真时保留当前的显示状态 | `trace` |
| `frame` | emit | `render`，每一帧开头 | 新的一帧 | `motion`（动作走一步） |
| `drawn` | emit | `render`，每次画完 | 画面刚画好 | `measure`（把距离标签放到位） |
| `frameend` | emit | `render`，每一帧末尾；第二个参数是已经静止了多少毫秒 | 这一帧处理完了 | `prewarm`（空闲时在后台预编译着色器） |
| `resize` | emit | `start`，标本区大小变了 | 界面尺寸变了 | `ct`（检查影像面板与标本是否重叠） |
| `quiz` | ask | `chunks`、`state`、`steps`、`tree`、`labels`、`zoom`、`ct` | 自测未答时回答 `open`，答完后回答 `done` | `quiz` |
| `click` | ask | `pick`，在标本上点了一下 | 有没有功能要接管这次点击 | `measure`（取一个测量点）、`quiz`（找结构时判对错） |
| `pointer` | ask | `pick`（悬停）、`zoom`（双击） | 指针是不是正被别的功能占用 | `measure`、`quiz` |
| `escape` | ask | `zoom`，按了 Esc | 有没有功能要先退出 | `chunks`、`measure`、`search`、`trace` |
| `glow` | ask | `state`，给结构上色时 | 这个结构要不要标成追溯的颜色 | `trace` |
| `labels` | ask | `labels`，选标注时 | 有没有必须标出的一组结构（有的话只标它们） | `trace` |
| `busy` | ask | `render` | 现在是不是有东西在持续变化，不适合做多帧累积 | `motion`（播放中） |
| `loose` | ask | `batch` | 这个结构是不是必须单独画，不能进合批 | `motion`、`trace` |
| `hold` | ask | `lod`、`ct` | 这个结构的网格是不是正在被变形，不能换网格，也不能按包围盒跳过 | `motion` |
| `avoid` | ask | `labels` | 标注要避开的区域 | `ct`（分栏时返回 `null`，浮窗时返回它的位置） |

- `leave` 和 `step` 带步骤 `s` 和一个 Promise `ready`。`Chunks.whenReady` 等到本次操作需要的块全部加载成功才返回 `true`。加载失败时可以点提示重试。新操作取代旧操作时，旧的 Promise 得到 `false`，下载仍可继续并留给以后使用。
- 多个模块回答同一个问题时，按模块加载的先后来问，第一个给出非空回答的说了算。例如在标本上点一下，先问测距，再问自测。
- `tests/core.test.js` 检查这张表和代码一致，并且每个通知都既有人发、也有人听。

**效果：**
- 外观（`look`）、测距（`measure`）、自测（`quiz`）、动作演示（`motion`）、影像对照（`ct`）、追溯（`trace`）、着色器预编译（`prewarm`）这七个模块，没有任何模块引入它们：把文件拿掉，页面照样能生成和运行，只是少了对应的功能。测试会保持这一点。
- 剩下的直接依赖集中在几个公共模块上：结构表（`specimen`）、场景（`scene`）、显示状态（`state`）、编号图（`vis`）。

### 各模块的接口

| 模块 | 文件 | 内容 | 导出的函数 | 导出的数据和状态 |
|---|---|---|---|---|
| `structures` | `app/00-structures.js` | 分组、颜色、组织类型 | `coarseOf`、`teachColor`、`kindOf` | `GROUPS`、`CTX`、`CUT`、`AMP`、`META`、`SPECS`、`STEPS` |
| `shaders` | `shaders.js` | 组织着色器和材质补丁 | `patchPhysical`、`patchCut` | `TEX`、`OCT`、`SHADOW_LIVE`、`GLSL_COMMON`、`GLSL_TISSUE`、`GLSL_CUT`、`GHOST_F`、`VDECL`、`VMAIN`、`LIGHTS_SSS`、`SSS_OK`、`LIGHTS_BEGIN` |
| `scene` | `app/01-scene.js` | 渲染器、相机、灯光、环境贴图 | `keepPrograms`、`placeLights`、`scatterOf` | `stage`、`renderer`、`HIDPI`、`GPU`、`DPR`、`scene`、`camera`、`TARGET`、`HEART`、`key`、`controls`、`clipPlane`、`root` |
| `data` | `app/02-data.js` | 解压、还原、网格计算、细分、Worker、下载 | `wk`、`fetchChunk` | `DATA`、`WK` |
| `specimen` | `app/03-specimen.js` | 当前标本的结构表、几何体的建立 | `meta`、`hex`、`makeGeo` | `spec`、`man`、`parts`、`order`、`fronts`、`SCHEM`、`PINS`、`AXIS`、`UP` |
| `lod` | `app/04-lod.js` | 细节层次：高精度网格包、按需细分、把一块数据建成结构 | `buildHiIndex`、`lodPass`、`addChunk` | `hiBusy`、`RF` |
| `chunks` | `app/05-chunks.js` | 分块加载、加载提示、部位 | `init`、`loadChunk`、`needChunks`、`whenReady`、`stateFor`、`regionSteps` | `region`、`CHUNKS`、`REGIONS`、`chunkState`、`FOCUS`、`RNAME` |
| `look` | `app/06-look.js` | 逼真纹理和教学配色 | — | — |
| `state` | `app/07-state.js` | 显示状态、选中、“所选结构”卡片 | `paint`、`paintRow`、`setState`、`setAll`、`select`、`inspect`、`renderSel` | `selected`、`inspecting`、`stateVer`、`HL`、`ROWS` |
| `tree` | `app/08-tree.js` | 结构目录 | `reveal`、`buildTree` | — |
| `camera` | `app/09-camera.js` | 镜头飞行、视角按钮、视野读数 | `flyTo`、`stepFly`、`updateZoomRead` | `fly` |
| `clip` | `app/10-clip.js` | 切面和分解 | `clipFrame`、`clipRegion`、`applyClip`、`applyExplode` | `clip` |
| `pick` | `app/11-pick.js` | 点选和悬停提示 | `cast`、`pick` | `ray`、`ndc` |
| `measure` | `app/12-measure.js` | 测距 | — | — |
| `actions` | `app/13-actions.js` | 所选结构的操作按钮 | `isCtx`、`facing` | — |
| `steps` | `app/14-steps.js` | 解剖步骤、地址里的步骤编号 | `goStep`、`fromHash` | `steps`、`stepIndex` |
| `layout` | `app/15-layout.js` | 标注的排版（纯计算） | `place` | — |
| `quiz` | `app/15-quiz.js` | 自测 | — | — |
| `vis` | `app/15-vis.js` | 编号图：每个像素是哪个结构、深度和落点 | `sigNow`、`visPoll`、`visPass`、`visFinish`、`idAt`、`visPointAt`、`hitPart`、`partAnchor`、`pxPerMm`、`tick`、`sync`、`touch` | `vis`、`visDirty`、`visSig`、`visFresh` |
| `labels` | `app/16-labels.js` | 选哪些结构标注、引线标注的绘制 | `chooseLabels`、`updateLabels`、`hideHint`、`refreshNow` | `hintH` |
| `zoom` | `app/17-zoom.js` | 缩放、键盘操作 | `focusOn` | — |
| `batch` | `app/18-batch.js` | 合批 | `keyBatch`、`keyBatchCut`、`parSet`、`batchSync`、`patchBatch`、`patchBatchCut`、`batchBuild` | `PAR`、`PID_BATCH`、`BAT`、`batchRoot` |
| `motion` | `app/19-motion.js` | 关节动作演示 | — | — |
| `ct` | `app/20-ct.js` | 断层影像对照 | — | — |
| `search` | `app/21-search.js` | 搜索 | `focusSearch` | — |
| `ao` | `app/22-ao.js` | 环境光遮蔽 | `state`、`drop` | `compute`、`composite` |
| `prewarm` | `app/22-prewarm.js` | 空闲时预编译剖切用的着色器 | — | — |
| `trace` | `app/22-trace.js` | 追溯来源 | — | — |
| `render` | `app/23-render.js` | 画质选项、多帧累积、每帧的主循环 | `setSmooth`、`frame`、`resize` | `smooth`、`shadowSig` |
| `start` | `app/24-start.js` | 预热、启动 | — | — |
| `toolbar` | `app/25-toolbar.js` | 窄屏时工具栏“更多”的展开和收起 | — | — |

下面这些导出只有测试页的钩子（`src/web/test-hooks.js`）在用，正式页面里没有别的模块依赖它们：`scene`：`hemi`、`rim`；`lod`：`hiState`；`labels`：`current`；`zoom`：`zoomBy`；`render`：`setPR`、`fitClip`、`renderNow`、`setAO`、`setShadow`、`stats`、`ACC`。

### 测试

- **单元测试**（`tests/`，`python dev.py test`）：用 Node.js 自带的测试运行器，不需要安装依赖。`tests/load.js` 把指定的模块装进一个假的页面环境里。需要测私有函数时，由加载器临时导出（`expose`），不用为了测试扩大模块的接口。
  - 纯逻辑：数据解码和网格计算、细分、组织分类、搜索排序、追溯层级、断层切割、步骤和地址、标注的排版（不重叠、不出界、放不下时按优先级舍去、避开影像对照小窗）、核心文件的通知机制。
  - 依赖 WebGL 的模块：`tests/shapes.js` 的 `fakeScene()` 用真实的 three.js 对象（相机、场景、材质、几何体）配一个不画任何东西的假渲染器。在它上面测合批的归属和合并结果、镜头飞行、着色器补丁。真正画到屏幕上的结果仍然靠冒烟测试和截图对比。
  - three.js 的约定（`tests/three.test.js`）：着色器补丁的每个挂接点都还在，光照代码确实被改到了，剖切变体能推导出来并能推回去。换 three.js 版本时，这些测试会指出哪一处对不上。
- **静态检查**（可选，`tests/lint.test.js`）：装了 acorn（`npm install --no-save acorn`）时，检查每个模块有没有用到未声明的名字。这类错误在浏览器里要等那一行代码真的执行到才会暴露。
- **冒烟测试**（`tools/smoke_test.py`）：在真实浏览器里逐步打开 162 个步骤。渲染、合批、标注这些依赖 WebGL 的模块靠它覆盖。
- **交互测试**（`tools/navigation_test.py`）用 Playwright 模拟延迟和下载错误，检查搜索、目录、相关步骤、影像对照以及 `file://` 下的追溯。

- **占位符：**`__META__`（结构表）、`__STEPS__`、`__CHUNKS__`、`__REGIONS__`、`__BODYG__`、`__MOTIONS__`、`__GLSL__` 由 build.py 替换成 JSON 或代码。
- **加载：**
  - 先加载 `b0`，其余块在步骤需要时才下载；
  - 在线版分段读取网格数据（`readBody`），在加载提示里显示下载进度；
  - 解压（`DecompressionStream`）、还原差分、算法线和包围盒都在 Worker 里做（`decodeChunk`、`meshData`），Worker 不可用时退回主线程；
  - 离线版（`window.OFFLINE`）改用 `<script>` 加载 `data/*.js`，数据放在 `window.__D` 里，再交给同一个 Worker。
- **结构和状态：**
  - 每个结构是一个 `Group`，里面有正面网格（`MeshPhysicalMaterial`，配组织着色器）；实心结构另有背面网格，用来给剖面封口；
  - 状态有三种：`s` 实体、`g` 半透明、`h` 隐藏；
  - 改状态统一走 `paint(id)`。
- **合批：**
  - 静止、未选中、不透明（或统一半透明）的结构，按"块 × 实心与否 × 状态"合并成少数几个网格；
  - 全部结构的着色参数放在一张全局浮点纹理里（`PAR`），合批按顶点属性 `aPid`、单个结构按 `uPid` 读取，两者共用一个着色器程序；
  - 每个结构在参数纹理里记着归属于哪个合批，合批只画归属于自己的结构；显示状态的变化（选中、隐藏、透明、换高精度网格）先改归属，立即生效；
  - `batchMark` 标记某组需要重建，`batchBuild` 按时间预算分帧重建；
  - 选中和用高精度网格的结构留在合批里但被隐藏，改为单独绘制；高亮、追溯、动作演示中的结构不进合批。
- **标注和细节层次：**
  - 静止时做一次编号渲染（`visPass`），读回像素和深度（WebGL2 下异步读回，晚一两帧得到结果），得到每个结构在屏幕上的面积和可见表面的三维位置；
  - 用这个结果自动选择标注（`chooseLabels`），并决定哪些结构换成高精度网格、哪些再在 Worker 里细分一到两次（`lodPass`、`refine`）。
- **渲染：**
  - 只在画面变化时重画；
  - 转动时降低分辨率，不算阴影和环境光遮蔽；
  - 停下后补一帧完整画质：阴影（PCF 2048²）、环境光遮蔽、按 `fullPR()` 决定的像素比；
  - 之后再累积 16 帧略有偏移的画面（`accStep`）：抗锯齿、柔和投影、更细的环境光遮蔽；
  - 编译过的着色器程序整个会话都保留，不随材质释放而删除。原因和测量见 [performance.md](performance.md)。
- **其他模块：**
  - 搜索；
  - 键盘操作、加载提示、显卡连接中断时的处理，见 [ui-details.md](ui-details.md)；
  - 追溯来源：`META` 里的 `tp`、`tr`、`tn`、`ts`；
  - 关节动作：逐顶点旋转；
  - 断层影像对照：把切面上的结构切开，按组织类型填灰度；
  - 自测练习。

## 测试钩子

`dist/web/test.html` 是在 `index.html` 基础上加了 `window.__ready`、`__render()`、`__perf()`、`__prof()` 等函数，供 `tools/smoke_test.py` 和性能测试调用。不要在正式页面里依赖这些函数。

## 坐标和编号

- **坐标：**单位 mm，+x 指向身体左侧，+y 向上，+z 向前；正中矢状面约在 x = -22.8。
- **编号前缀：**
  - `b_`：原始模型；
  - `x_`：补充结构；
  - `s_`：示意血管和神经；
  - `derm_`、`cutan_`：皮节和皮神经分布区；
  - `a_`、`att_`：肌的附着点；
  - `ln_`：淋巴结。
- 左右用后缀 `_l`、`_r`。
