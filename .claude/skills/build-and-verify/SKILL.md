---
name: build-and-verify
description: Rebuild the anatomy viewer (dist/) and check that nothing broke — step warnings, page errors, every step opening. Use after any change to src/, data/ or pipeline/, before saying a change is done.
---

# 生成和检查

1. **环境：**`python dev.py check`。缺包时按提示安装（`python -m pip install -r requirements.txt`）。
2. **生成：**`python dev.py build`。
   - 必须成功退出，并打印"步骤检查：0 条新警告"。
   - 如果有"步骤里有找不到的结构"，说明步骤里的编号拼错了，或者那个结构不存在。用 `python dev.py find` 查到正确编号后修正，不要把它加进 `known_warnings.json`。
   - 第一次生成或网格有变化时约 1 分钟，否则约 10 秒。
3. **手动看：**运行 `python dev.py watch`，打开 http://localhost:8080/#<步骤>。
   - 检查改动的地方；
   - 按 F12 看控制台，不能有报错。
4. **单元测试**（改了 `src/web/app/` 时必须做）：`python dev.py test`，需要 Node.js 18 或更新的版本，不用安装依赖，结果必须全部通过。改了能单独测的逻辑时，在 `tests/` 里加或改测试。
5. **自动检查**（改了 `src/web/app/`、步骤或数据时建议做）：
   - 安装：`python -m pip install -r requirements-dev.txt`，然后 `python -m playwright install chromium`；
   - 运行：`python tools/smoke_test.py`，或只查部分区域，如 `python tools/smoke_test.py ul abd`；
   - 机器没有显卡时加 `--soft`，会很慢；
   - 结果必须是"通过"。列出的"没有标注"或"没有显示任何结构"的步骤要逐个确认是不是本来如此。
6. **离线版：**双击 `dist/offline/index.html`，确认能打开。这一版不经过服务器，`file://` 下的加载方式和服务器版不同。
7. 改动搜索、加载或界面时，运行 `python tools/navigation_test.py`，检查键盘和触屏操作、加载失败后的恢复、断层图与标本的双向选择以及离线加载。可以用 `--chrome 路径` 指定 Chromium，或用 `--soft` 启用软件渲染。

全部通过才算完成。回复里要说明做了哪些检查、结果如何。
