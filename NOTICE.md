# 署名和许可

## 查看器代码

本项目独立编写的查看器、构建工具、几何处理脚本和测试代码按 [MIT 许可证](LICENSE) 发布。源码见 [xuxiangs/anatomy-viewer](https://github.com/xuxiangs/anatomy-viewer)。模型数据、解剖教学内容和第三方文件的许可见下文。

## 模型与教学内容

- [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html)，© The Database Center for Life Science（DBCLS），Kousaku Okubo。[官方公告](https://dbarchive.biosciencedbc.jp/update_histories/180)已在 2026 年 11 月 26 日澄清，下载数据适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。部分旧文件头和早期上游说明仍标为 CC BY-SA 2.1 Japan。
- [Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy)，The libre 3D atlas of anatomy。Gauthier Kervyn（设计、三维、解剖），Marcin Zielinski（Blender 插件）等。本项目使用的是 2026 年取得的人体模型，适用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。详见上游的 [Z-LICENSE](https://docs.google.com/document/d/1peWW_7IiVgTTAwcI_auv38YSJ6qGWRuTMxzzhkRpXIk/edit?tab=t.0)。

本项目的网格来自 Z-Anatomy 整理的 BodyParts3D 模型，并做了以下改动：
- 减面，拆分左右和脏器；
- 补充了结构：腹膜和网膜囊、三层脑膜、管和间隙、肾内部结构、空腔脏器的壁和腔、示意血管和神经、皮节和皮神经分布区等；
- 补写了中文名称和说明。

本项目的模型改动、补充结构、中文解剖说明及教学步骤按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 共享。这包括 `data/meshes/` 中的模型改编和 `src/content/` 中以 Python 或 JSON 保存的教学内容。分发这些改编时请保留署名，标明改动，并按相同许可共享。随模型发布的查看器源码也在上述仓库公开。

### 上游列出的参考模型

以下署名来自 Z-Anatomy 的人体模型说明。上游没有逐一标明参考模型与导出网格的对应关系。涉及这些原作或其改编时，须遵守各自的条款。商业复用整套数据前尤其需要核实内耳和肾脏素材的来源与授权。

- *Brainder* 和 *White matter*，University of Washington。
- *Cranial Nerves and Foramina*，University of Dundee，CAHID，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
- *Anatomy of the Inner Ear*，University of Dundee School of Medicine，[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
- *Kidney*，Lissie Cowley，[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。

## 第三方代码

[three.js r128](https://github.com/mrdoob/three.js/tree/r128)（`three.min.js`、`OrbitControls.js`），© 2010–2021 three.js authors，[MIT License](https://github.com/mrdoob/three.js/blob/r128/LICENSE)。完整许可随代码保存在源码的 `src/web/vendor/LICENSE` 和生成版本的 `vendor/LICENSE`。
