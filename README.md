<h1 align="center">人体逐层解剖</h1>

<p align="center">
  <strong>一部能旋转、能剖切、能离线使用的中文 3D 解剖图谱</strong><br>
  9 个部位 · 162 个解剖步骤 · 4,273 个可查看的结构和标志点
</p>

<p align="center">
  <a href="https://github.com/xuxiangs/anatomy-viewer/releases/latest/download/anatomy-viewer-offline.zip"><strong>↓ 下载离线版</strong></a>
  &nbsp; · &nbsp; <a href="#从源码运行">从源码运行</a>
  &nbsp; · &nbsp; <a href="docs/development.md">开发指南</a>
  &nbsp; · &nbsp; <a href="https://github.com/xuxiangs/anatomy-viewer/issues">反馈问题</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/heart-dark.png">
  <img width="100%" src="docs/images/heart-light.png" alt="胸部第 26 步，心和大血管的三维前面观。左侧可调节结构和外观，中间是中文引线标注，右侧可切换解剖步骤或自测。">
</picture>

<p align="center"><sub>胸 · 第 26 步　整体观察心和大血管</sub></p>

## 先看一颗心

1. **打开图谱。** [下载离线版 ZIP](https://github.com/xuxiangs/anatomy-viewer/releases/latest/download/anatomy-viewer-offline.zip)，完整解压，双击文件夹里的 `index.html`。建议用开启硬件加速的 Chrome 或 Edge。无需安装 Python，也不用联网。
2. **找到封面。** 选择「胸」的第 26 步，或按 <kbd>/</kbd> 搜索「整体观察心和大血管」。拖动旋转，滚轮缩放。点一下主动脉弓，再按 <kbd>F</kbd> 放大。
3. **换个角度看。** 第 27 步沿心表面看冠状动脉，第 38 步切到心室短轴，比较左右心室壁的厚度。点「还原本步」即可回到起始视角。

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/images/arteries.png" alt="透过半透明颅骨观察头颈动脉走行"><br><strong>头颈 · 08</strong><br>头颈部的动脉</td>
    <td width="33%" align="center"><img src="docs/images/bronchi.png" alt="透明肺内的支气管树与肺血管分支"><br><strong>胸 · 23</strong><br>支气管树和肺血管</td>
    <td width="33%" align="center"><img src="docs/images/brain.png" alt="大脑半球外侧面的脑沟与脑回标注"><br><strong>脑和脊髓 · 01</strong><br>大脑半球外侧面</td>
  </tr>
</table>

## 试试这些操作

| 想看什么 | 怎么操作 |
| --- | --- |
| 右桡动脉从哪里来 | 搜「右桡动脉」或 `right radial artery`，点「追溯来源」。也可以用「只看它」单独观察，或从「查看相关步骤」进入「上肢的动脉」。 |
| 断面上的结构在哪里 | 搜「经基底核的横断面」，在示意 CT / MRI 上点选结构，或在三维标本上点选，查看对应的断面轮廓。 |
| 屈肘时哪些肌肉在动 | 搜「屈肘和伸肘」，暂停演示，拖动动作幅度滑块。 |
| 皮节和皮神经分布有什么区别 | 在「全身」第 11–14 步来回切换，对照前面观和后面观。 |
| 两个结构离多远 | 调整切面、透明度或分解程度，再打开「测距」，在标本上选两个点。 |
| 记住了多少 | 在「自测」中选「四选一」或「找结构」，直接在当前标本上练习。 |

桌面端用 <kbd>←</kbd> <kbd>→</kbd> 切换步骤，<kbd>Esc</kbd> 取消选中或退出追溯。手机和平板也可以用触屏操作。

> 图谱仅供学习。部分血管、神经和间隙根据周围结构推算，断层对照为程序生成的示意图。请结合教材与实体标本核对，勿用于临床判断。

## 从源码运行

通过 **Code → Download ZIP** 取得的是源码。仓库已包含生成网页所需的网格数据，无需下载原始模型或安装 Blender。查看器使用 three.js 和 WebGL 在浏览器中绘制，无需后端。

```bash
git clone https://github.com/xuxiangs/anatomy-viewer.git
cd anatomy-viewer
python -m pip install -r requirements.txt   # numpy、scipy
python dev.py check                         # 检查环境
python dev.py build                         # 生成网页，完成后可双击 open-viewer.html
```

Windows 用户安装依赖后也可以双击 `build.bat` 生成，或双击 `dev.bat` 预览。要部署到服务器，把生成的 `dist/server/` 拷到服务器，在其中运行 `python3 serve.py 8080`。详见 [部署说明](docs/deployment.md)。

## 开发与检查

```bash
python dev.py watch                         # 本地预览：http://localhost:8080 ，保存文件后自动重新生成并刷新
python dev.py test                          # 单元测试，需要 Node.js 18 或更新版本
python dev.py review                        # 导出内容审核表到 dist/review/，见 docs/content-review.md
```

欢迎提交 [Issue](https://github.com/xuxiangs/anatomy-viewer/issues) 或 Pull Request。反馈解剖内容时，请写明部位、步骤、结构名和参考出处。反馈显示问题时，请附上浏览器、设备和复现步骤。

[开发指南](docs/development.md) · [架构](docs/architecture.md) · [几何处理](pipeline/README.md) · [内容审核](docs/content-review.md) · [浏览器测试](.agents/skills/build-and-verify/SKILL.md)

<details>
<summary>查看项目目录</summary>

```
anatomy-viewer/
├── README.md, AGENTS.md, CLAUDE.md, LICENSE, NOTICE.md
├── dev.py                 开发工具：watch / build / serve / check / find / test / review
├── dev.bat, build.bat     Windows 双击启动
├── open-viewer.html       打开离线版
├── src/
│   ├── build.py           生成脚本：读取 src/ 和 data/，写出 dist/
│   ├── web/               页面程序 app/（一个文件一个模块）、布局和样式 head.html、着色器 shaders.js、three.js
│   └── content/           中文名称、说明、解剖步骤、肌的神经和血供、来源追溯、关节动作
├── pipeline/              几何管线：示意血管神经、皮节、腹膜等补充结构的计算
├── data/meshes/           中间网格数据，按部位分块（生成脚本的输入）
├── dist/                  生成结果，不要手改：offline/（离线版）、server/（服务器版）、web/（在线版和测试页）
├── tests/                 单元测试：python dev.py test（需要 Node.js）
├── tools/smoke_test.py    自动打开所有步骤检查报错（需要 Playwright）
├── tools/navigation_test.py  搜索、加载重试、屏幕布局和离线交互检查
├── tools/content_review.py  导出内容审核表，自动核对前后不一致的地方
├── docs/                  开发、部署、架构、性能、界面细节、内容审核说明
└── .agents/skills/        给 AI 编程助手的技能（.claude/skills/ 是同一份副本）
```

</details>

## 数据来源和许可

- 原创代码采用 [MIT 许可证](LICENSE)。随附的 three.js r128 保留[原许可](src/web/vendor/LICENSE)。
- 模型来自 BodyParts3D（© DBCLS，CC BY 4.0），经 Z-Anatomy（CC BY-SA 4.0）整理。本项目的模型改编、截图、中文解剖说明和教学步骤按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 共享。
- 第三方素材保留各自的许可。Z-Anatomy 列出的内耳和肾脏参考模型带有非商业条款。复用前请阅读 [署名和许可](NOTICE.md)。
