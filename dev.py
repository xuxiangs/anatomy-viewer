#!/usr/bin/env python3
"""人体逐层解剖（anatomy-viewer）开发工具。本文件只用 Python 标准库；生成网页还需要 numpy 和 scipy。

    python dev.py watch [端口]   开发时用这个：打开本地预览，改了源文件会自动重新生成并刷新页面
    python dev.py build          重新生成一次 dist/（离线版、服务器版、网页版）
    python dev.py serve [端口]   只打开本地预览，不监视文件
    python dev.py check          检查 Python 依赖和中间数据是否齐全
    python dev.py test           运行单元测试（tests/，需要 Node.js 18 或更新的版本，不用安装依赖）
    python dev.py find 关键词     按中文名、英文名或编号查结构编号（写步骤时用）
    python dev.py review         导出给解剖学老师审核的表格和自动核对的结果，写到 dist/review/（见 docs/content-review.md）

默认端口 8080。预览地址 http://localhost:8080/ ，可以在地址后面加 #步骤编号，例如 #ul-5。
"""
import os, sys
if os.name == "nt" and not sys.flags.utf8_mode:   # Windows: run in UTF-8 mode so Chinese text prints correctly
    import subprocess
    sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))
import subprocess, threading, time, webbrowser, http.server, functools, json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
BUILD_PY = os.path.join(SRC, "build.py")
MESHES = os.path.join(HERE, "data", "meshes")
DIST = os.path.join(HERE, "dist")
SERVER = os.path.join(DIST, "server")
LOCAL = os.path.join(DIST, "offline")

# files whose change means the page has to be rebuilt
WATCH = [(SRC, (".py", ".js", ".html", ".json")), (MESHES, (".json", ".bin"))]
SKIP_DIRS = {"vendor", "__pycache__"}


def check(quiet=False):
    ok = True
    if sys.version_info < (3, 8):
        print("需要 Python 3.8 或更新的版本，现在是", sys.version.split()[0]); ok = False
    missing = []
    for mod in ("numpy", "scipy"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        ok = False
        print("缺少 Python 包：", " ".join(missing))
        print("安装命令：\n    \"%s\" -m pip install %s" % (sys.executable, " ".join(missing)))
    need = ["b0.bin", "b0.manifest.json", "b_ext.meta.json", "b_sch.meta.json", "lm_body.json", "body_parts.pkl"]
    lost = [f for f in need if not os.path.exists(os.path.join(MESHES, f))]
    if lost:
        ok = False
        print("中间数据不全（data/meshes 里缺少）：", ", ".join(lost))
    if ok and not quiet:
        print("检查通过：Python %s，numpy、scipy 已安装，中间数据齐全。" % sys.version.split()[0])
    return ok


def build():
    t = time.time()
    print("\n[%s] 正在重新生成……" % time.strftime("%H:%M:%S"), flush=True)
    r = subprocess.call([sys.executable, "-X", "utf8", BUILD_PY], cwd=HERE)
    if r == 0:
        print("[%s] 生成完成，用时 %.0f 秒。" % (time.strftime("%H:%M:%S"), time.time() - t), flush=True)
    else:
        print("[%s] 生成失败（上面是出错信息），页面保持上一次的结果。" % time.strftime("%H:%M:%S"), flush=True)
    return r == 0


VERSION = {"n": 0}
RELOAD = b"""<script>(function(){var v=null;setInterval(function(){fetch('/__version',{cache:'no-store'}).then(function(r){return r.text();}).then(function(t){if(v===null)v=t;else if(t!==v)location.reload();}).catch(function(){});},1500);})();</script>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{".wasm": "application/octet-stream", ".json": "application/json", ".js": "text/javascript"})

    def do_GET(self):
        path = self.path.split("?")[0].split("#")[0]
        if path == "/__version":
            body = str(VERSION["n"]).encode()
            self.send_response(200); self.send_header("Content-Type", "text/plain"); self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body); return
        if path in ("/", "/index.html"):
            # development preview: the page reloads itself after each rebuild
            try:
                html = open(os.path.join(SERVER, "index.html"), "rb").read().replace(b"</body>", RELOAD + b"</body>", 1)
            except OSError:
                self.send_error(404, "index.html not found; run: python dev.py build"); return
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(html))); self.end_headers()
            self.wfile.write(html); return
        return super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")   # always fresh while developing
        super().end_headers()

    def log_message(self, fmt, *a):
        pass


def serve(port):
    if not os.path.exists(os.path.join(SERVER, "index.html")):
        print("还没有生成过网页，先生成一次。")
        if not build():
            return None
    handler = functools.partial(Handler, directory=SERVER)
    for p in range(port, port + 20):
        try:
            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", p), handler)
            break
        except OSError:
            continue
    else:
        print("端口 %d-%d 都被占用了。" % (port, port + 19)); return None
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/" % p
    print("本地预览：%s   （按 Ctrl+C 停止）" % url, flush=True)
    webbrowser.open(url)
    return httpd


def snapshot():
    sig = {}
    for root, exts in WATCH:
        if not os.path.isdir(root):
            continue
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".")]
            for f in fns:
                if f.endswith(exts):
                    fp = os.path.join(dp, f)
                    try:
                        sig[fp] = os.stat(fp).st_mtime_ns
                    except OSError:
                        pass
    return sig


def watch(port):
    if not serve(port):
        return
    print("正在监视 src/ 和 data/meshes/。保存文件后会自动重新生成，浏览器自动刷新。", flush=True)
    last = snapshot()
    try:
        while True:
            time.sleep(1)
            now = snapshot()
            if now != last:
                changed = [os.path.relpath(f, HERE) for f in set(now) | set(last) if now.get(f) != last.get(f)]
                print("有改动：", ", ".join(sorted(changed)[:6]) + (" 等" if len(changed) > 6 else ""), flush=True)
                time.sleep(0.5)            # let the editor finish writing
                if build():
                    VERSION["n"] += 1
                last = snapshot()
    except KeyboardInterrupt:
        print("\n已停止。")


def find(words):
    idx = os.path.join(DIST, "structures.tsv")
    if not os.path.exists(idx):
        print("先生成一次网页：python dev.py build"); return
    words = [w.lower() for w in words]
    rows = [l.rstrip("\n").split("\t") for l in open(idx, encoding="utf-8")][1:]
    hit = [r for r in rows if all(w in "\t".join(r).lower() for w in words)]
    for r in hit[:60]:
        print("%-48s %-16s %s" % (r[0], r[1], r[2]))
    print("共 %d 个结果%s" % (len(hit), "（只显示前 60 个）" if len(hit) > 60 else ""))


def test():
    import glob, shutil
    node = shutil.which("node")
    if not node:
        print("没有找到 Node.js。单元测试用它自带的测试运行器，需要 18 或更新的版本：https://nodejs.org/")
        return False
    files = sorted(glob.glob(os.path.join(HERE, "tests", "*.test.js")))
    return subprocess.call([node, "--test"] + files, cwd=HERE) == 0


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else "watch"
    port = int(args[1]) if len(args) > 1 and args[1].isdigit() else 8080
    if cmd == "check":
        sys.exit(0 if check() else 1)
    if cmd == "find":
        find(args[1:]); return
    if cmd == "test":
        sys.exit(0 if test() else 1)
    if cmd == "review":
        if not os.path.exists(os.path.join(DIST, "web", "index.html")) and not (check(quiet=True) and build()):
            sys.exit(1)
        sys.exit(subprocess.call([sys.executable, "-X", "utf8", os.path.join(HERE, "tools", "content_review.py")] + args[1:]))
    if cmd in ("build", "watch") and not check(quiet=True):
        sys.exit(1)
    if cmd == "build":
        ok = build()
        if ok:
            print("\n查看结果：双击 open-viewer.html（离线版），或者运行 dev.bat / python dev.py watch，边改边看、自动刷新。")
        sys.exit(0 if ok else 1)
    if cmd == "serve":
        if serve(port):
            try:
                while True:
                    time.sleep(3600)
            except KeyboardInterrupt:
                print("\n已停止。")
        return
    if cmd == "watch":
        watch(port); return
    print(__doc__)


if __name__ == "__main__":
    main()
