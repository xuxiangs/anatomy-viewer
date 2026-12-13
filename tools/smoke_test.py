#!/usr/bin/env python3
"""Smoke test: open every dissection step of dist/web/test.html in a headless browser.

Reports page errors, steps that show no structure, and steps whose labels are all missing.
Needs Playwright:  python -m pip install playwright && python -m playwright install chromium

    python tools/smoke_test.py                 all regions
    python tools/smoke_test.py ul abd          only these regions
    python tools/smoke_test.py --soft          software WebGL (machines without a GPU, slow)
    python tools/smoke_test.py --chrome PATH   use an installed Chrome instead of Playwright's Chromium
"""
import os, sys
if os.name == "nt" and not sys.flags.utf8_mode:
    import subprocess
    sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))
import asyncio, functools, http.server, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "dist", "web")
IDLE = "Object.values(window.__chunks()).every(function(v){return v!=='loading'})"
TREE = "document.querySelectorAll('#tree .item').length === Number(document.getElementById('count').textContent)"


class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{".wasm": "application/octet-stream", ".js": "text/javascript"})

    def log_message(self, *a):
        pass


async def settled(pg):
    from playwright.async_api import TimeoutError
    await pg.wait_for_function(IDLE)
    try:
        await pg.wait_for_function(TREE, timeout=5000)
    except TimeoutError:
        pass


async def run(regions, soft, chrome):
    from playwright.async_api import async_playwright
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/test.html" % httpd.server_address[1]
    args = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] if soft else []
    errors, problems, total = [], [], 0
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path=chrome, args=args) if chrome else await p.chromium.launch(args=args)
        pg = await br.new_page(viewport={"width": 1440, "height": 880})
        pg.set_default_timeout(600000)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append(m.text[:300]) if m.type == "error" and "404" not in m.text else None)
        t = time.time()
        await pg.goto(url)
        await pg.wait_for_function("window.__ready")
        print("页面就绪，用时 %.1f 秒" % (time.time() - t))
        all_regions = await pg.evaluate("Array.from(document.querySelectorAll('#specs button')).map(b=>b.dataset.region)")
        for r in [x for x in all_regions if not regions or x in regions]:
            await pg.click('#specs button[data-region="%s"]' % r)
            await settled(pg)
            n = int((await pg.inner_text("#step-count")).split("/")[1])
            for i in range(1, n + 1):
                if i > 1:
                    await pg.click("#next")
                    await settled(pg)
                await pg.evaluate("window.__render()")
                title = await pg.inner_text("#step-title")
                labels = await pg.evaluate("Array.from(document.querySelectorAll('.lbl')).filter(e=>e.style.display!=='none').length")
                shown = await pg.evaluate("(function(){var n=0;document.querySelectorAll('#tree .item').forEach(function(r){if(r.dataset.state!=='h')n++});return n})()")
                total += 1
                flag = ""
                if shown == 0:
                    flag = "没有显示任何结构"
                elif labels == 0:
                    flag = "没有标注"
                if flag:
                    problems.append("%s-%d %s：%s" % (r, i, title, flag))
                print("  %s-%-3d %3d 个标注 %4d 个结构  %s%s" % (r, i, labels, shown, title, "   <-- " + flag if flag else ""), flush=True)
        await br.close()
    httpd.shutdown()
    print("\n检查了 %d 个步骤。" % total)
    for x in problems:
        print("需要看一下：", x)
    for e in errors:
        print("页面报错：", e)
    print("结果：%s" % ("通过" if not errors else "有页面报错"))
    return 1 if errors else 0


def main():
    a = sys.argv[1:]
    soft = "--soft" in a
    chrome = None
    if "--chrome" in a:
        chrome = a[a.index("--chrome") + 1]
        a = [x for x in a if x not in ("--chrome", chrome)]
    regions = [x for x in a if not x.startswith("--")]
    if not os.path.exists(os.path.join(WEB, "test.html")):
        print("先生成网页：python dev.py build")
        sys.exit(1)
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("需要 Playwright：\n    %s -m pip install playwright\n    %s -m playwright install chromium" % (sys.executable, sys.executable))
        sys.exit(1)
    sys.exit(asyncio.run(run(regions, soft, chrome)))


if __name__ == "__main__":
    main()
