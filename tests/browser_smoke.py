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

def assert_pager_corner(page):
    assert page.locator("[data-pager]").evaluate("""pager => {
        const grid = getComputedStyle(pager.parentElement);
        return Number(pager.style.gridColumnStart) === grid.gridTemplateColumns.split(" ").length &&
               Number(pager.style.gridRowStart) === grid.gridTemplateRows.split(" ").length &&
               pager.style.gridColumnEnd === "span 1" && pager.style.gridRowEnd === "span 1";
    }""")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH"), args=["--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1312, "height": 850}, color_scheme="dark")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    # The tile homepage fills the viewport exactly and never scrolls on a desktop.
    assert page.locator(".t-brand h1").count() == 1
    assert page.locator(".cat[aria-current]").evaluate("""link => {
        const style = getComputedStyle(link);
        return style.textDecorationLine === "none" && style.backgroundColor !== "rgba(0, 0, 0, 0)";
    }""")
    assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
    assert page.get_by_role("link", name="Propose a problem").get_attribute("href") == "/contribute#propose"
    terminal = page.locator(".t-connect")
    assert terminal.locator(".term-head .term-icon").text_content() == "›_ $"
    assert terminal.locator("code").text_content() == f"claude mcp add --transport http upforgrabs {url}/mcp"
    assert "$" not in terminal.locator(".command").text_content()
    every = page.locator(".problem-tile").count()
    shown = page.locator(".problem-tile:visible").count()
    assert 0 < shown <= every and (shown == every or page.locator("[data-pager]").is_visible())
    assert page.locator(".problem-tile[data-grown]:visible").count() >= 3
    assert_pager_corner(page)
    nav_rows = page.locator(".t-action.nav:not(.t-propose)").evaluate_all(
        "tiles => tiles.map(tile => tile.style.gridRowStart)")
    assert len(set(nav_rows)) >= 3
    assert page.locator(".problem-tile:visible").evaluate_all(
        "tiles => tiles.every(tile => tile.offsetWidth >= 196 && tile.offsetHeight >= 120)")
    pager = page.locator("[data-pager]")
    visited = set()
    for _ in range(every):
        assert_pager_corner(page)
        visited.update(page.locator(".problem-tile:visible").evaluate_all("tiles => tiles.map(tile => tile.href)"))
        if "Back to the start" in pager.inner_text():
            break
        pager.click()
    assert "Back to the start" in pager.inner_text()
    assert len(visited) == every
    catalog_entry = page.evaluate("navigation.currentEntry.key")
    page_label = page.locator("[data-pager-label]").text_content()
    page.locator(".problem-tile:visible").first.click()
    page.get_by_role("link", name="All problems").click()
    page.wait_for_url(url + "/", wait_until="commit")
    assert page.evaluate("navigation.currentEntry.key") == catalog_entry
    assert page.locator("[data-pager-label]").text_content() == page_label
    page.locator(".cat[data-category=Chemistry]").click()
    page.wait_for_url("**/?category=Chemistry")
    tiles = page.locator(".problem-tile:visible")
    assert tiles.count() >= 3 and all(t == "Chemistry" for t in tiles.evaluate_all("ts => ts.map(t => t.dataset.category)"))
    assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
    # Every visible tile sits wholly inside the viewport.
    assert page.evaluate("[...document.querySelectorAll('.mosaic > .tile')].filter(t => t.offsetParent)"
                         ".every(t => t.getBoundingClientRect().bottom <= innerHeight + 1)")
    slow = browser.new_page(viewport={"width": 1312, "height": 850})
    deferred = []
    slow.route("**/site.js", lambda route: deferred.append(route))
    slow.goto(url, wait_until="commit")
    slow.wait_for_function("""() => {
        const grid = document.querySelector(".mosaic");
        return grid && getComputedStyle(grid).visibility === "hidden" && !grid.hasAttribute("data-fit");
    }""")
    assert deferred
    deferred.pop().continue_()
    slow.locator(".mosaic[data-fit]").wait_for()
    assert slow.evaluate("document.documentElement.scrollHeight === innerHeight")
    slow.close()
    idle = browser.new_page(viewport={"width": 1312, "height": 850})
    idle.clock.install()
    idle.goto(url)
    desktop_tiles = idle.locator(".problem-tile:visible")
    initial = desktop_tiles.evaluate_all("tiles => tiles.map(tile => tile.href)")
    idle.clock.run_for(15000)
    assert desktop_tiles.evaluate_all("tiles => tiles.map(tile => tile.href)") == initial
    idle.close()
    catalog = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    catalog.on("pageerror", lambda error: errors.append(str(error)))
    catalog.goto(url)
    tiles = catalog.locator(".problem-tile:visible")
    first = tiles.evaluate_all("tiles => tiles.map(tile => tile.href)")
    assert 0 < len(first) < every
    assert catalog.locator(".t-action:visible").count() == 0
    assert_pager_corner(catalog)
    catalog.locator("[data-pager]").click()
    assert tiles.evaluate_all("tiles => tiles.map(tile => tile.href)") != first
    assert_pager_corner(catalog)
    catalog.get_by_role("button", name="Leaderboard").click()
    assert catalog.get_by_role("dialog", name="Leaderboard").is_visible()
    catalog.get_by_role("button", name="Close", exact=True).click()
    catalog.get_by_role("button", name="Menu", exact=True).click()
    assert catalog.locator("#palette").get_by_role("link", name="Propose a problem").is_visible()
    catalog.locator("#palette").get_by_role("button", name="Close").click()
    category_select = catalog.get_by_role("combobox", name="Filter problems")
    assert category_select.evaluate("el => el.offsetHeight >= 44 && parseFloat(getComputedStyle(el).fontSize) >= 16")
    category_select.select_option("Chemistry")
    assert set(tiles.evaluate_all("tiles => tiles.map(tile => tile.dataset.category)")) == {"Chemistry"}
    catalog.goto(url + "/families/constant-weight-codes")
    assert catalog.get_by_role("heading", name="Constant-weight codes").is_visible()
    assert catalog.locator(".table-wrap").evaluate("table => table.scrollWidth === table.clientWidth")
    catalog.get_by_role("link", name="A(16, 6, 7)", exact=True).click()
    assert catalog.locator('[data-problem="code-a16-6-7"]').is_visible()
    catalog.get_by_role("link", name="Constant-weight codes variants").click()
    assert catalog.get_by_role("heading", name="Constant-weight codes").is_visible()
    catalog.set_viewport_size({"width": 320, "height": 568})
    for path in ("/p/sparc", "/p/code-a16-6-7", "/playground", "/contribute"):
        catalog.goto(url + path)
        assert catalog.evaluate("document.documentElement.scrollWidth === document.documentElement.clientWidth"), path
        nav = catalog.get_by_role("navigation", name="Main")
        assert nav.get_by_role("button", name="Menu", exact=True).is_visible()
        assert nav.get_by_role("link", name="Up for Grabs home").is_visible()
        assert nav.get_by_role("link").count() == 1
    nav.get_by_role("button", name="Menu", exact=True).click()
    mobile_menu = catalog.locator("#palette")
    for destination in ("Playground", "Connect an agent", "Propose a problem", "Account"):
        assert mobile_menu.get_by_role("link", name=destination, exact=True).is_visible()
    assert not mobile_menu.get_by_role("searchbox").evaluate("el => el === document.activeElement")
    catalog.close()
    direct = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    direct.goto(url + "/p/cage-3-13")
    direct.get_by_role("link", name="Up for Grabs home").click()
    direct.wait_for_url(url + "/", wait_until="commit")
    assert direct.locator("[data-mosaic]").is_visible()
    direct.close()
    page.goto(url+"/playground")
    assert page.locator("footer").count() == 0
    assert page.locator(".tilebar-inner").get_by_role("link", name="Tour", exact=True).count() == 1
    a, b = [page.locator(selector).bounding_box()["height"] for selector in (".tilebar [data-palette]", ".tilebar a[href='/account']")]
    assert a == b, (a, b)
    page.goto(url)
    for width, height in ((1312, 850), (1081, 825), (760, 540), (630, 825), (390, 844), (320, 568), (844, 390)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function("""() => {
            const grid = document.querySelector(".mosaic");
            const tiles = [...grid.querySelectorAll(".tile")].filter(tile => tile.offsetParent);
            const columns = getComputedStyle(grid).gridTemplateColumns;
            const resized = Math.abs(parseFloat(columns) - parseFloat(grid.style.getPropertyValue("--cell-w"))) < 1;
            return resized && document.documentElement.scrollWidth === innerWidth &&
                document.documentElement.scrollHeight === innerHeight &&
                tiles.every(tile => tile.style.gridRow && tile.offsetTop + tile.offsetHeight <= innerHeight);
        }""")
        assert_pager_corner(page)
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
        assert stage.locator("svg").is_visible() and stage.locator("canvas").count() == 0
        assert page.evaluate("performance.getEntriesByType('resource').every(r => !r.name.endsWith('/scene.js'))")
        stage.get_by_role("button", name="Play animation").click()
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
    no_js.goto(url)
    assert no_js.locator(".mosaic").is_visible()
    assert no_js.locator(".problem-tile:visible").count() == every
    no_js.goto(url+"/tour")
    assert no_js.locator(".tour-step:visible").count() == 6
    assert no_js.locator("svg.tour-art").count() == 6
    reduced = browser.new_page(reduced_motion="reduce")
    reduced.goto(url+"/tour")
    assert reduced.locator(".tour-step:visible").count() == 1
    reduced.keyboard.press("ArrowRight")
    assert reduced.locator("#step-2").is_visible()
    assert reduced.locator("canvas").count() == 0
    reduced.goto(url+"/p/cage-3-13")
    assert reduced.locator('.stage[data-scene="research"] svg').is_visible()
    assert reduced.locator("html").get_attribute("data-motion") == "0"
    assert not errors, errors
    print("Desktop/mobile catalog fit and paging, tour controls, research scenes, tier-2 Canvas, reduced motion, no JS and playground morph passed.")
server.should_exit = True
thread.join(6)
