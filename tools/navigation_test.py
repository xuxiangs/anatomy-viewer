#!/usr/bin/env python3
"""Exercise search, selection, interrupted loads, mobile navigation and file:// in Chromium.

    python tools/navigation_test.py [--soft] [--chrome PATH]
"""
import os, sys
if os.name == "nt" and not sys.flags.utf8_mode:
    import subprocess
    sys.exit(subprocess.call([sys.executable, "-X", "utf8"] + sys.argv))
import argparse, asyncio, functools, http.server, threading
from contextlib import asynccontextmanager
from pathlib import Path

from playwright.async_api import async_playwright
from smoke_test import Quiet, ROOT, WEB, TREE


async def search(page, query):
    await page.fill("#q", query)
    await page.press("#q", "Enter")


async def loaded(page):
    await page.wait_for_function("window.__ready && Object.values(__chunks()).every(v => v === 'done')")
    await page.wait_for_function(TREE)


async def broken_manifest(route):
    await route.fulfill(content_type="application/json", body="{")


@asynccontextmanager
async def delayed(page, pattern):
    started, release = asyncio.Event(), asyncio.Event()

    async def slow(route):
        started.set()
        await release.wait()
        await route.continue_()

    await page.route(pattern, slow, times=1)
    try:
        yield started
    finally:
        release.set()


async def desktop(page, url):
    async with delayed(page, "**/b0.wasm") as started:
        await page.goto(url, wait_until="domcontentloaded")
        await asyncio.wait_for(started.wait(), 15)
        await search(page, "左股骨")
    await loaded(page)
    await page.wait_for_selector("#sel-actions")
    assert await page.inner_text("#sel-name") == "股骨（左）", "首个步骤覆盖了启动期间的搜索"
    await page.click("#step-reset")
    await page.fill("#q", "窦房结")
    assert "示意" in await page.inner_text("#q-opt-0")
    await page.fill("#q", "上腔静脉口")
    assert "标志点" in await page.inner_text("#q-opt-0")
    await page.fill("#q", "动脉")
    first = await page.query_selector("#q-opt-0")
    await page.press("#q", "ArrowUp")
    assert await page.get_attribute("#q", "aria-activedescendant") == "q-opt-59"
    await page.press("#q", "ArrowDown")
    assert await first.evaluate("el => el.isConnected && el.getAttribute('aria-selected') === 'true'")
    await page.press("#q", "Escape")
    await page.press("#q", "Enter")
    assert await page.is_hidden("#sel-actions")
    await page.fill("#q", "左桡动脉")
    await page.dispatch_event("#q", "keydown", {"key": "Enter", "isComposing": True})
    assert await page.is_visible("#q-opt-0"), "输入法确认候选词时误选了结构"

    fold = await page.query_selector('#tree .fold[aria-expanded=false]')
    await fold.click()
    assert await fold.get_attribute("aria-expanded") == "true"
    original = await page.query_selector("#tree [data-id=b_femur_l]")
    async with delayed(page, "**/b_ul.wasm") as started:
        await search(page, "左桡动脉")
        await asyncio.wait_for(started.wait(), 15)
        await page.click("#next")
        await page.wait_for_function("location.hash === '#body-2'")
    await loaded(page)
    assert await page.is_hidden("#sel-actions"), "旧搜索覆盖了新步骤"
    assert await original.evaluate("el => el.isConnected"), "目录重建了原有行"
    assert await fold.get_attribute("aria-expanded") == "true", "加载其他分组后原来的分组被折叠"

    await page.route("**/b_cns.m.json", broken_manifest, times=1)
    await search(page, "右中脑")
    await page.wait_for_selector("#xload.bad")
    assert await page.is_hidden("#sel-actions")
    await page.click("#xload")
    await loaded(page)
    await page.wait_for_selector('#tree [data-id=b_midbrain_r] .pick[aria-current=true]')
    assert await page.inner_text("#sel-name") == "中脑（右）"
    assert await page.evaluate("""() => {
        const row = document.querySelector('#tree [data-id=b_midbrain_r]').getBoundingClientRect();
        return row.top >= document.querySelector('.side').getBoundingClientRect().top &&
            row.bottom <= innerHeight && document.getElementById('q').getBoundingClientRect().top >= 0;
    }""")
    await page.click("#act-iso")
    assert await page.locator('#tree .item:not([data-state=h])').count() == 1
    await page.click("#step-reset")
    assert await page.is_hidden("#sel-actions")
    assert await page.locator('#tree .item[data-state=s]').count() > 1

    await search(page, "right radial artery")
    await page.wait_for_selector("#sel-related")
    await page.select_option("#sel-related", index=1)
    await loaded(page)
    assert page.url.endswith("#ul-13")
    assert await page.inner_text("#sel-name") == "桡动脉（右）"
    await search(page, "肘关节")
    await loaded(page)
    assert page.url.endswith("#ul-5")
    assert await page.is_hidden("#sel-actions")
    await page.click("#ct-on")
    await page.wait_for_function("document.getElementById('ct-orient').textContent.length > 0")
    await check_comparison(page)
    await page.click("#measure")
    await search(page, "左侧股骨")
    await page.wait_for_selector("#sel-actions")
    assert await page.is_hidden("#ct")
    for control in ("#clip-on", "#measure", "#ct-on"):
        assert await page.get_attribute(control, "aria-pressed") == "false", control
    print("通过：启动期间搜索、中英文搜索、键盘、旧请求、重试、目录、只看它、还原、相关步骤、切面和测距")


async def check_comparison(page):
    assert await page.evaluate("""() => {
        const stage = document.querySelector('#stage').getBoundingClientRect();
        const ct = document.querySelector('#ct').getBoundingClientRect();
        const image = document.querySelector('#ct-cv').getBoundingClientRect();
        return ct.width && image.width > 0 && Math.abs(image.width - image.height) < 1 &&
            (ct.top >= stage.bottom - 1 || ct.left >= stage.right - 1);
    }"""), "影像对照挡住标本或影像比例失真"


async def check_slice_pick(page):
    await page.wait_for_function("document.getElementById('ct-orient').textContent.length > 0")
    image = page.locator("#ct-cv")
    rect = await image.bounding_box()
    await image.tap(position={"x": 2, "y": 2})
    assert await page.is_hidden("#sel-actions")
    assert "没有可选" in await page.inner_text("#ct-name")
    await image.evaluate("el => { window.sliceBefore = el.toDataURL(); }")
    await image.tap(position={"x": rect["width"] * 0.40, "y": rect["height"] * 0.40})
    picked = await page.inner_text("#sel-name")
    assert picked == await page.inner_text("#ct-name")
    assert await image.evaluate("el => el.toDataURL() !== window.sliceBefore"), "点选后断层图未描边"
    row = await page.wait_for_selector('#tree .pick[aria-current=true]')
    assert picked in await row.inner_text()
    await page.tap("#sel-clear")
    assert await image.evaluate("el => el.toDataURL() === window.sliceBefore"), "取消选中后轮廓没有清除"
    await row.tap()
    assert picked == await page.inner_text("#ct-name")
    assert await image.evaluate("el => el.toDataURL() !== window.sliceBefore"), "从目录选择时断层图未同步"
    await page.select_option("#ct-mode", "t2")
    assert picked == await page.inner_text("#ct-name"), "换影像类型后丢失选中结构"
    await page.evaluate("window.scrollTo(0, 0)")


async def mobile(page, url):
    await page.route("**/b_ul.m.json", broken_manifest, times=1)
    await page.goto(url + "#ul-5")
    await loaded(page)
    assert await page.locator("#tree [data-id=b_femur_l]").count() == 1, "重试丢失了骨骼"
    assert await page.input_value("#region-pick") == "ul"
    for width in (320, 360, 390, 768, 860):
        await page.set_viewport_size({"width": width, "height": 800})
        assert await page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
            ['q', 'region-pick', 'prev', 'next', 'step-reset'].every(id => {
                const r = document.getElementById(id).getBoundingClientRect();
                return r.height > 0 && r.top >= 0 && r.bottom <= innerHeight;
            })"""), width
    await page.set_viewport_size({"width": 390, "height": 800})
    await page.evaluate("window.scrollTo(0, 900)")
    await page.select_option("#region-pick", "body")
    await loaded(page)
    assert page.url.endswith("#body-1") and await page.evaluate("scrollY === 0")
    await page.fill("#q", "左股骨")
    await page.tap("#q-opt-0")
    await page.wait_for_selector("#sel-actions")
    assert await page.inner_text("#sel-name") == "股骨（左）"
    assert await page.evaluate("scrollY === 0")
    await search(page, "经基底核的横断面")
    await loaded(page)
    await page.wait_for_selector("#ct-cv")
    await check_slice_pick(page)
    for width, height in ((320, 568), (390, 800), (768, 1024), (844, 390), (861, 720)):
        await page.set_viewport_size({"width": width, "height": height})
        await check_comparison(page)
    print("通过：首次加载失败后自动重试、窄屏导航、触屏搜索、断层图与目录双向选中、横竖屏影像对照")


async def offline(page):
    requests = []
    page.on("request", lambda r: requests.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    await page.goto((Path(ROOT) / "dist" / "offline" / "index.html").as_uri())
    await page.wait_for_selector("#boot", state="hidden")
    await search(page, "b_radial_artery_l")
    await page.wait_for_selector("#sel-actions")
    assert await page.inner_text("#sel-name") == "桡动脉（左）"
    await page.click("#act-trace")
    await page.wait_for_selector("#trace-end")
    await page.click("#step-reset")
    assert await page.is_hidden("#trace-out")
    assert not requests, requests
    print("通过：离线搜索、跨部位追溯和还原，无 HTTP 请求")


async def run(args):
    flags = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] if args.soft else []
    errors = []
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB)) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d/test.html" % server.server_port
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=args.chrome, args=flags)
            for test in (desktop, mobile, offline):
                touch = test is mobile
                page = await browser.new_page(viewport={"width": 390 if touch else 1440, "height": 800 if touch else 900},
                                              is_mobile=touch, has_touch=touch, reduced_motion="reduce")
                page.set_default_timeout(90000)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text[:300]) if m.type == "error" else None)
                if test is offline:
                    await offline(page)
                else:
                    await test(page, url)
                await page.close()
            await browser.close()
        server.shutdown()
    assert not errors, errors
    print("结果：通过")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome")
    parser.add_argument("--soft", action="store_true")
    asyncio.run(run(parser.parse_args()))
