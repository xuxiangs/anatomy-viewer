# 开发说明

## 一、准备（只需一次）

1. 安装 Python 3.8 或更新的版本。装了 Anaconda 的话就不用再装。
2. 在仓库根目录打开终端（或 Anaconda Prompt），安装依赖：

   ```
   python -m pip install -r requirements.txt
   ```

3. 检查环境：运行 `python dev.py check`，看到"检查通过"就可以了。
4. 运行 `python dev.py build` 生成网页。仓库里已包含所需的网格数据。`.gitignore` 会排除生成结果和缓存。

## 二、日常开发流程

1. 运行 `python dev.py watch`，或双击 `dev.bat`。
   - 浏览器会打开 http://localhost:8080/ 。
   - 之后每次保存源文件，大约 10 秒后自动重新生成，浏览器也会自动刷新。
   - 在地址后面加 `#步骤编号` 可以直接跳到某一步，例如 `#ul-5`、`#abd-3`。
2. 用编辑器（如 VS Code）修改下表里的文件，然后保存。
3. 在浏览器里检查效果。
   - 生成出错时，终端会显示 Python 的报错，页面保持上一次的结果。
   - 页面本身的报错，按 F12 在控制台里看。
4. 确认没问题：
   - 终端里应显示"步骤检查：0 条新警告"。
   - 改过页面程序的话，运行 `python dev.py test`（单元测试，几秒钟，需要 Node.js 18 或更新的版本）。
   - 改过页面程序或步骤的话，再跑一遍 `python tools/smoke_test.py`。它会自动打开每个步骤，检查报错，需要先装 `requirements-dev.txt` 里的 Playwright。
   - 改过搜索、加载或界面时，运行 `python tools/navigation_test.py` 检查键盘、触屏、加载重试、影像与标本双向选中和离线打开。两项浏览器测试都可以用 `--chrome 路径` 指定浏览器，或加 `--soft` 用软件渲染。
5. 提交：`git commit`。
6. 发布：生成结果在 `dist/` 里。
   - `dist/offline/` 是离线版，可以直接拷给别人；
   - `dist/server/` 是服务器版，部署方法见 [deployment.md](deployment.md)。

只想生成一次、不开预览，就运行 `python dev.py build`，或双击 `build.bat`。

第一次生成，或者网格数据有变化时，需要重新压缩网格，约 1 分钟。之后只改页面、文字或步骤，约 10 秒就够了。压缩结果缓存在 `data/cache/`，可以随时删，下次生成时会自动重建。

## 三、改什么在哪里

| 想改的 | 文件 | 说明 |
|---|---|---|
| 交互、按钮、加载、搜索、追溯来源、动作演示、CT 对照、性能 | `src/web/app/` | 网页的全部程序，一个文件一个模块。three.js r128，不用打包工具。模块的写法和接口表见 [architecture.md](architecture.md) |
| 页面布局、样式、按钮文字 | `src/web/head.html`、`tail.html` | HTML 和 CSS |
| 组织质感、剖面颜色、光照 | `src/web/shaders.js` | 着色器，生成时嵌入页面 |
| 全身各部位的解剖步骤 | `src/content/body_steps.py` | 每一步是一个 `dict`，写法见下 |
| 胸部（心、肺、纵隔）的步骤和说明 | `src/content/thorax.json` | 格式和 `STEPS` 相同 |
| 结构的中文名 | `src/content/body_zh1.py`、`body_zh2.py`、`body_zh3.py`；单独改名用 `fixes_meta.py` 里的 `ZHN` | 按英文名或编号对照 |
| 结构的说明文字 | `src/content/desc_body.py`、`desc_body2.py`、`desc_body3.py`；整段覆盖用 `fixes_meta.py` 里的 `D` | 按英文名或编号对照 |
| 肌的起止、神经支配、血供 | `src/content/body_muscles.py`、`muscle_supply.py` | |
| 神经、血管的来源追溯和脊髓节段 | `src/content/trace_tree.py` | 文本表，格式写在文件开头 |
| 皮节和皮神经分布区的说明 | `src/content/skin_meta.py` | |
| 关节动作演示 | `src/content/motions.py` | 转轴、角度、参与的肌 |
| 分组名称、颜色、哪些结构不显示 | `src/content/body_meta.py`（`GNAME`、`DROP` 等） | |
| 生成流程、压缩、空腔脏器壁厚 | `src/build.py`（`WALL`、`pack_chunk`） | 一般不用改 |
| 新增或修改网格 | `pipeline/` | 见下文"改几何" |

查结构编号：运行 `python dev.py find 肾`。可以用中文名、英文名或编号查；给多个关键词时要同时匹配，例如 `python dev.py find 肾 左`。

## 四、解剖步骤的写法（`src/content/body_steps.py`）

```python
dict(id="ab_perit", region="abd", title="腹膜和腹膜腔",
     cam=[0.35, 0.1, 1],                    # 镜头方向（x 指向身体左侧，y 向上，z 向前）
     frame=["x_peritoneum"], frame_k=0.95,  # 镜头对准哪些结构，以及缩放
     text="……",                             # 右侧的讲解
     note="……",                             # 可选：灰色的补充说明，例如"这是推算的示意面"
     states=M({"x_peritoneum": "s"}, S("liver", "stomach"), S("bone_pel", st="g")),
                                            # 显示状态：s 实体，g 半透明，没写到的结构隐藏
     labels=["x_peritoneum", "liver"],      # 标注
     clip=..., hl=..., motion="elbow", ct=True)  # 可选：剖切、高亮、动作演示、CT 对照
```

- 结构可以用编号写，例如 `liver`、`b_rectum`；也可以用英文名写，例如 `I("Kidney", "l")` 表示左肾。
- 整组结构用分组名表示，例如 `bone_pel`、`mus_ul`；`S(...)` 和 `M(...)` 是组合状态的小工具。
- 新步骤放进 `STEPS` 列表中合适的位置。`region` 决定它出现在哪个部位，可选的部位见同一文件的 `REGIONS`。
- 生成时如果出现"步骤里有找不到的结构"，说明编号拼错了，或者那个结构不存在。

## 五、改几何（新增或修改网格）

只有要新增或修改结构的形状时才需要这一步，详见 [pipeline/README.md](../pipeline/README.md)。改完后照常运行 `dev.py build` 或 `watch`。生成脚本会发现 `data/meshes/` 有变化，只重新压缩改过的那一块。

## 六、内容规范

- 名词与国内《系统解剖学》《局部解剖学》教材一致；用全角标点，数字和单位之间加空格，如"10–14 cm"。
- 推算或示意的结构，要在说明或步骤的 `note` 里写明。
- 改动解剖事实前先核对教材；没有把握就不要写。

## 七、界面和交互的约定

界面细节的问题、原因和改法记在 [ui-details.md](ui-details.md)，性能方面的记在 [performance.md](performance.md)。改页面时注意两条：

- 标本区里直接画在画面上的文字和线条，颜色用 `--s-*` 变量，不要用页面主题色；
- 每帧都会执行的代码里不要读 DOM 的尺寸。需要的尺寸在 `measureUI()` 里量好存起来，它只在标本区大小变化时执行。
