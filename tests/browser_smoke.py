from pathlib import Path
import os
import tempfile
from threading import Thread
import time

from playwright.sync_api import sync_playwright
from starlette.applications import Starlette
import uvicorn

from ufg.core import Core
from ufg.web import web_middleware, web_routes

url = "http://127.0.0.1:8127"
scratch = tempfile.TemporaryDirectory()
core = Core(Path(scratch.name), url)
app = Starlette(routes=web_routes(core), middleware=web_middleware(core))
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8127, log_level="error"))
thread = Thread(target=server.run, daemon=True)
thread.start()
for i in range(120):
    if server.started:
        break
    time.sleep(.1)
assert server.started

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH"), args=["--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1312, "height": 850}, color_scheme="dark")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    # The tile homepage fills the viewport exactly and never scrolls on a desktop.
    assert page.locator(".t-brand h1").count() == 1
    assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
    assert page.get_by_role("link", name="Propose a problem").get_attribute("href") == "/contribute#propose"
    every = page.locator(".problem-tile").count()
    shown = page.locator(".problem-tile:visible").count()
    assert 0 < shown <= every and (shown == every or page.locator("[data-pager]").is_visible())
    assert page.locator(".problem-tile[data-grown]:visible").count() >= 3
    assert page.locator(".problem-tile:visible").evaluate_all(
        "tiles => tiles.every(tile => tile.offsetWidth >= 196 && tile.offsetHeight >= 120)")
    page.locator(".cat[data-category=Mathematics]").click()
    pager = page.locator("[data-pager]")
    if pager.is_visible():
        visited = set()
        for _ in range(every):
            visited.update(page.locator(".problem-tile:visible").evaluate_all("tiles => tiles.map(tile => tile.href)"))
            if "Back to the start" in pager.inner_text():
                break
            pager.click()
        assert "Back to the start" in pager.inner_text()
        assert len(visited) == page.locator('.problem-tile[data-category="Mathematics"]').count()
    page.locator(".cat[data-category=Chemistry]").click()
    page.wait_for_url("**/?category=Chemistry")
    tiles = page.locator(".problem-tile:visible")
    assert tiles.count() >= 3 and all(t == "Chemistry" for t in tiles.evaluate_all("ts => ts.map(t => t.dataset.category)"))
    assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
    # Every visible tile sits wholly inside the viewport.
    assert page.evaluate("[...document.querySelectorAll('.mosaic > .tile')].filter(t => t.offsetParent)"
                         ".every(t => t.getBoundingClientRect().bottom <= innerHeight + 1)")
    # Each problem rotates within its own grid cell, while the pager stays on the same page.
    carousel = browser.new_page(viewport={"width": 1312, "height": 850})
    carousel.clock.install()
    carousel.goto(url)
    tiles = carousel.locator(".problem-tile:visible")

    def snapshot():
        return dict(tiles.evaluate_all(
            "tiles => tiles.map(tile => [tile.style.gridColumn + '/' + tile.style.gridRow, tile.href])"))

    first = snapshot()
    wide = {cell for cell in first if "span 2" in cell}
    assert len(wide) >= 3
    pager_label = carousel.locator("[data-pager-label]")
    page_label = pager_label.text_content()
    held = tiles.first
    held_link = held.get_attribute("href")
    held.hover()
    carousel.clock.run_for(6000)
    assert snapshot() == first
    carousel.clock.run_for(4500)
    middle = snapshot()
    changed = sum(first[cell] != middle[cell] for cell in first)
    assert 0 < changed < len(first)
    assert first.keys() == middle.keys()
    carousel.clock.run_for(2900)
    latest = snapshot()
    assert first.keys() == latest.keys() and len(set(latest.values())) == len(first)
    assert any(first[cell] != latest[cell] for cell in wide)
    assert any(first[cell] == latest[cell] for cell in first)
    assert held.get_attribute("href") == held_link
    assert pager_label.text_content() == page_label
    carousel.locator("[data-pager]").hover()
    pause = carousel.get_by_role("button", name="Pause problem rotation")
    pause.click()
    paused = snapshot()
    carousel.clock.run_for(14000)
    assert pause.get_attribute("aria-pressed") == "true" and snapshot() == paused
    carousel.close()
    page.goto(url+"/playground")
    assert page.locator("footer").count() == 0
    assert page.locator(".tilebar-inner").get_by_role("link", name="Tour", exact=True).count() == 1
    a, b = [page.locator(selector).bounding_box()["height"] for selector in (".tilebar [data-palette]", ".tilebar a[href='/account']")]
    assert a == b, (a, b)
    page.goto(url)
    for width in (1312, 1170, 1081, 1024, 941, 880, 630, 390, 320):
        page.set_viewport_size({"width":width, "height":825})
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth"), width
    page.set_viewport_size({"width":1312,"height":850})
    page.goto(url+"/tour")
    assert page.locator(".tour-step:visible").count() == 1
    page.keyboard.press("ArrowRight")
    assert page.locator("#step-2").is_visible()
    assert page.locator("#step-2 circle").count() >= 40
    page.keyboard.press("n")
    assert page.locator("#step-2 aside").is_visible()
    page.keyboard.press("o")
    assert page.locator(".tour-step:visible").count() == 6
    page.keyboard.press("o")
    page.get_by_role("button", name="Autoplay").click()
    assert page.get_by_role("button", name="Pause").is_visible()
    page.get_by_role("button", name="Pause").click()
    page.locator(".tour-picture:visible").scroll_into_view_if_needed()
    page.wait_for_function("document.documentElement.dataset.motion === '2'", timeout=15000)
    page.get_by_role("button", name="Next slide").click()
    page.locator(".tour-picture:visible").scroll_into_view_if_needed()
    page.wait_for_selector("canvas.tour-canvas", state="attached")
    assert page.locator("canvas.tour-canvas").count() == 1
    page.wait_for_selector("canvas.tour-canvas", state="detached")
    page.goto(url+"/playground")
    page.wait_for_function("document.documentElement.dataset.motion === '2'", timeout=10000)
    page.locator("[name=formula]").fill("gbar")
    page.wait_for_function("document.querySelector('.law-line animate, .law-dot animate, .residual animate')")
    assert page.locator("line.residual").count() >= 40
    for slug in ("code-a16-6-7", "ramsey-4-6", "cage-3-13", "srg-88-27-6-9"):
        page.goto(url + "/p/" + slug)
        stage = page.locator('.stage[data-scene="research"]')
        stage.scroll_into_view_if_needed()
        assert stage.locator("svg [data-beat]").count() == 3
        page.wait_for_function("""() => {
            const canvas = document.querySelector('.stage.playing canvas');
            if (!canvas || canvas.width <= 1) return false;
            const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
            return pixels.some((channel, i) => i % 4 === 3 && channel > 0);
        }""", timeout=10000)
    stage.get_by_role("button", name="Replay").wait_for(state="visible", timeout=10000)
    assert stage.locator("svg").is_visible()
    page.goto(url+"/?tab=records")
    actor = core.identity("browser-record")
    result = core.submit(actor, "logic-minimization",
                         {"gates": [["and", 0, 1], ["or", 0, 1], ["and", 2, 3], ["or", 2, 3],
                                    ["and", 5, 8], ["and", 7, 6], ["and", 5, 4], ["and", 7, 4],
                                    ["and", 6, 8], ["and", 13, 4], ["or", 9, 10],
                                    ["or", 11, 12], ["or", 15, 16], ["or", 17, 14]]},
                         "Reuse pair conjunctions and disjunctions.")
    assert result["solved"]
    chip = page.get_by_role("row").filter(has_text="logic-minimization").locator(".record-chip")
    chip.wait_for(state="visible")
    assert chip.text_content() == "Record"
    no_js = browser.new_page(java_script_enabled=False)
    no_js.goto(url+"/tour")
    assert no_js.locator(".tour-step:visible").count() == 6
    assert no_js.locator("svg.tour-art").count() == 6
    reduced = browser.new_page(reduced_motion="reduce")
    reduced.goto(url)
    assert reduced.get_by_role("button", name="Pause problem rotation").get_attribute("aria-pressed") == "true"
    reduced.goto(url+"/tour")
    assert reduced.locator(".tour-step:visible").count() == 1
    reduced.keyboard.press("ArrowRight")
    assert reduced.locator("#step-2").is_visible()
    assert reduced.locator("canvas").count() == 0
    reduced.goto(url+"/p/cage-3-13")
    assert reduced.locator('.stage[data-scene="research"] svg').is_visible()
    assert reduced.locator("html").get_attribute("data-motion") == "0"
    assert not errors, errors
    print("Desktop/mobile layout, tile rotation, tour controls, research scenes, tier-2 Canvas, reduced motion, no JS and playground morph passed.")
server.should_exit = True
thread.join(6)
