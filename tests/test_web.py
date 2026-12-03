import gzip
from html import escape
import re
from urllib.parse import urlparse
from xml.etree import ElementTree

import pytest
from starlette.applications import Starlette
from starlette.testclient import TestClient

from ufg.core import Core
from ufg.web import web_middleware, web_routes


@pytest.fixture(scope="module")
def core(tmp_path_factory):
    return Core(tmp_path_factory.mktemp("web"), "https://ufg.test")


def browser(core):
    app = Starlette(routes=web_routes(core), middleware=web_middleware(core))
    return TestClient(app, base_url=core.base_url)


def csrf(response):
    return re.search(r'name="csrf" value="([^"]+)"', response.text).group(1)


@pytest.mark.slow
def test_public_pages_and_performance_budget(core):
    with browser(core) as client:
        for path, marker in [
            ("/", "Leaderboard"), ("/?tab=records", "Records"),
            ("/?tab=teams", "Teams"), ("/p/sparc", "Credits"), ("/p/hadamard-668", "Verification"),
            ("/playground", "Score on hidden data"), ("/tour", "Name the people."),
            ("/feed", "Activity feed"), ("/contribute", "Connect an agent"), ("/account", "Continue with"),
            ("/p/solar-flux", "Public observations"), ("/p/kissing-5", "D₅"),
            ("/p/logic-minimization", "majority"), ("/p/lifespan", "AnAge"),
            ("/p/cardinality", "Public training observations"), ("/p/hidden-tsp", "illustrative route"),
            ("/p/hidden-sat", "Target 0 unsatisfied"),
        ]:
            response = client.get(path)
            assert response.status_code == 200, path
            assert marker in response.text, path
        card = client.get("/og/sparc.png")
        assert card.headers["content-type"] == "image/png"
        assert card.content.startswith(b"\x89PNG")

    with browser(core) as client:
        page = client.get("/")
        assert {"s-maxage=10", "max-age=120"} <= set(page.headers["cache-control"].split(", "))
        html = page.text
        # The homepage is one grid of tiles: no masthead or footer, every destination is a tile.
        assert 'class="tile nav t-action t-propose" href="/contribute#propose"' in html and "Submit your first result" in html and "Top 10" not in html and "↗" not in html
        assert '<footer' not in html and '<header class="mast"' not in html
        assert 'type="speculationrules"' in html and '.problem-tile:not([hidden])' in html
        for name in {p["category"] for p in core.problems()}:
            assert f'data-category="{escape(name)}"' in html
        chemistry = client.get("/?category=Chemistry").text
        hidden = re.findall(r'class="tile problem-tile"[^>]*data-category="([^"]+)"[^>]* hidden[ >]', chemistry)
        assert hidden and "Chemistry" not in hidden
        assert client.get("/?category=Astrology").status_code == 400
        # Every page shares as a large card with a title, description and absolute image URL.
        for tag in ('property="og:description"', 'name="twitter:card" content="summary_large_image"',
                    f'property="og:image" content="{core.base_url}/og/site.png"', f'property="og:url" content="{core.base_url}/"'):
            assert tag in html, tag
        problem_page = client.get("/p/qt-interval").text
        assert f'content="{core.base_url}/og/qt-interval.png"' in problem_page and "heart rate, age and sex" in problem_page
        assert "<style>.certificate-cell" in problem_page and "problem-scenes.css" not in problem_page
        site = client.get("/og/site.png")
        assert site.headers["content-type"] == "image/png" and site.content[16:24] == (1200).to_bytes(4, "big") + (630).to_bytes(4, "big")
        inner = client.get("/playground").text
        # Inner pages are tiles too: a bar of tiles instead of a masthead, and no footer.
        assert '<footer' not in inner
        assert re.search(r'<nav class="wrap tilebar-inner" aria-label="Main">.*?<a class="tile nav nav-tile" href="/tour"[^>]*>Tour</a>', inner, re.S)
        # The site's own tiles are scattered among the problems, and every one of them is there.
        for marker in ('class="tile t-board"', 'class="tile nav t-connect"', 'href="/playground"', 'href="/feed"',
                       'href="/tour"', 'href="/account"', 'data-palette'):
            assert marker in html, marker
        static = set(re.findall(r"/static/[a-f0-9]+/[a-zA-Z0-9.-]+", html))
        total = len(gzip.compress(page.content))
        for url in static:
            response = client.get(url)
            assert response.status_code == 200
            assert "immutable" in response.headers["cache-control"]
            if url.endswith("scene.js"):
                assert len(gzip.compress(response.content)) <= 8192
            else:
                total += min(len(response.content), len(gzip.compress(response.content)))
            if url.endswith("site.js"):
                assert len(gzip.compress(response.content)) <= 15_000
        # The tile homepage carries every problem in the catalog, so its budget is 75 KB.
        assert total <= 75_000, total


def test_catalog_cards_do_not_prepare_full_problem_descriptions(tmp_path, monkeypatch):
    core = Core(tmp_path, "https://ufg.test")

    def unexpected_description(_slug):
        raise AssertionError("Rendering catalog cards requested a full problem description")

    monkeypatch.setattr(core.catalog, "_describe", unexpected_description)
    with browser(core) as client:
        response = client.get("/")
        assert response.status_code == 200 and 'href="/p/sparc"' in response.text


def test_sitemap_lists_public_catalog_urls(core, monkeypatch):
    def unexpected_description(_slug):
        raise AssertionError("Rendering the sitemap requested a full problem description")

    monkeypatch.setattr(core.catalog, "_describe", unexpected_description)
    with browser(core) as client:
        sitemap = client.get("/sitemap.xml", headers={"Host": "alias.test"})
        assert sitemap.status_code == 200
        assert sitemap.headers["content-type"] == "application/xml"
        root = ElementTree.fromstring(sitemap.content)
        urls = [loc.text for loc in root.findall("{*}url/{*}loc")]
        assert root.tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset"
        assert len(urls) == len(set(urls))
        assert set(urls) == {
            f"{core.base_url}{path}" for path in (
                "/", "/playground", "/tour", "/contribute", "/families/constant-weight-codes",
                "/families/ramsey-numbers", "/families/cage-graphs", "/families/strongly-regular-graphs",
                *(f"/p/{slug}" for slug in core.catalog.specs),
            )
        }
        robots = client.get("/robots.txt")
        assert robots.status_code == 200 and robots.headers["content-type"].startswith("text/plain")
        assert f"Sitemap: {core.base_url}/sitemap.xml" in robots.text.splitlines()


def test_artificial_intelligence_category_filters_catalog(core):
    slugs = {"llm-confidence", "transformer-shape", "lstm-memory", "alignment-disagreement"}
    assert {problem["id"] for problem in core.problems(category="Artificial Intelligence")} == slugs
    with browser(core) as client:
        page = client.get("/?category=Artificial%20Intelligence")
        assert page.status_code == 200
        assert 'data-category="Artificial Intelligence" aria-current="true"' in page.text
        visible = re.findall(r'href="/p/([^"]+)" data-category="Artificial Intelligence"\s*>', page.text)
        assert set(visible) == slugs
        assert re.search(r'href="/p/sparc"[^>]* hidden[ >]', page.text)


def test_catalog_groups_variants_without_losing_round_links(core):
    groups = {
        "constant-weight-codes": {"constant_weight"},
        "ramsey-numbers": {"ramsey", "ramsey_lower"},
        "cage-graphs": {"cage"},
        "strongly-regular-graphs": {"strongly_regular"},
    }
    with browser(core) as client:
        html = client.get("/").text
        cards = set(re.findall(r'class="tile problem-tile[^"]*" href="([^"]+)"', html))
        expected_cards = {f"/p/{slug}" for slug in core.catalog.specs}
        for family, checkers in groups.items():
            path = f"/families/{family}"
            rounds = {f"/p/{slug}" for slug, spec in core.catalog.specs.items()
                      if spec["verify"].get("checker") in checkers}
            expected_cards.difference_update(rounds)
            expected_cards.add(path)
            response = client.get(path)
            assert response.status_code == 200
            assert set(re.findall(r'href="(/p/[^"/]+)"', response.text)) == rounds
            assert f'<span class="count">{len(rounds)}</span>' in response.text
        assert cards == expected_cards
        assert html.count('class="tile problem-tile') == len(expected_cards)
        assert client.get("/families/unknown").status_code == 404
        codes = client.get("/families/constant-weight-codes").text
        assert 'href="/p/code-a16-6-7">A(16, 6, 7)</a>' in codes
        round_page = client.get("/p/code-a16-6-7").text
        assert "Verification" in round_page and 'href="/families/constant-weight-codes"' in round_page


def test_problem_chart_is_reused_until_the_formula_changes(core, monkeypatch):
    formulas = iter(("gbar", "gbar", "2 * gbar"))
    monkeypatch.setattr(core, "best_law", lambda problem_id: next(formulas))
    story = core.catalog.story
    requests = []

    def tracked_story(problem_id, formula):
        requests.append((problem_id, formula))
        return story(problem_id, formula)

    monkeypatch.setattr(core.catalog, "story", tracked_story)
    with browser(core) as client:
        for formula in ("gbar", "gbar", "2 * gbar"):
            response = client.get("/p/sparc")
            assert response.status_code == 200 and f"<code>{formula}</code>" in response.text
    assert requests == [("sparc", "gbar"), ("sparc", "2 * gbar")]


def test_playground_claim_and_token(core, monkeypatch):
    monkeypatch.setenv("UFG_GITHUB_CLIENT_ID", "test-client")
    monkeypatch.setenv("UFG_GITHUB_CLIENT_SECRET", "test-secret")

    async def verified_provider_identity(client, provider, request):
        assert provider == "github"
        return "web-integration", "Test Researcher"

    monkeypatch.setattr("ufg.web.verified_account", verified_provider_identity)
    with browser(core) as client:
        fields = {"csrf": csrf(client.get("/playground")), "problem_id": "sparc",
                  "formula": "gbar", "explanation": "The visible baryons set the acceleration.", "action": "submit"}
        response = client.post("/playground", data=fields)
        assert response.status_code == 200
        claim = urlparse(re.search(r'href="(https://ufg.test/claim/[^"]+)"', response.text).group(1)).path
        assert core.claim_info(claim.rsplit("/", 1)[1])["submission"]["score"] == core.catalog.verify("sparc", "gbar")["score"]
        page = client.get(claim)
        assert "Put your name on it" in page.text
        assert "private, no-store" in page.headers["cache-control"]
        # A real form without the CSRF field. (An empty dict sends no form content type at all.)
        assert client.post(claim, data={"display_name": "Forged"}).status_code == 403
        assert client.get("/auth/github/callback", follow_redirects=False).status_code == 303
        response = client.post(claim, data={"csrf": csrf(client.get(claim)), "display_name": "A. Solver", "show_agent": "yes"})
        assert "Your session has been claimed." in response.text
        assert client.get(claim).status_code == 410
        account = client.get("/account")
        token = client.post("/account", data={"action":"token","csrf":csrf(account)})
        assert "Authorization: Bearer ufg_" in token.text
        assert "private, no-store" in token.headers["cache-control"]
        home = client.get("/?tab=humans")
        assert "A. Solver" in home.text and home.headers["cache-control"] == "private, no-store"
        assert 'type="speculationrules"' not in home.text


def test_signed_in_problem_proposal(core, monkeypatch):
    subject = "proposal-browser-test"
    monkeypatch.setenv("UFG_GITHUB_CLIENT_ID", "test-client")
    monkeypatch.setenv("UFG_GITHUB_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv("UFG_MAINTAINERS", f"github:{subject}")

    async def verified_provider_identity(client, provider, request):
        assert provider == "github"
        return subject, "Proposal Reviewer"

    monkeypatch.setattr("ufg.web.verified_account", verified_provider_identity)
    with browser(core) as client:
        assert 'class="proposal-form"' not in client.get("/contribute").text
        client.get("/auth/github/callback", follow_redirects=False)
        page = client.get("/contribute")
        assert 'class="proposal-form"' in page.text

        required = {"title": "Does the decay rate depend on the initial amplitude?",
                    "source_url": "https://example.org/measurements"}
        optional = {"category": "Physics", "answer": "law", "verification": "Score against held-out trials.",
                    "best_known": "Inverse-time baseline", "license": "CC BY 4.0"}

        for details in ({}, optional):
            response = client.post("/contribute/propose", data={**required, **details, "csrf": csrf(page)})
            assert response.status_code == 200
            proposal_id = re.search(r"Proposal (proposal_[\w-]+) is in the review queue", response.text)[1]
            record = core.result(proposal_id)
            assert all(record[key] == value for key, value in (required | details).items())
            assert set(record) & set(optional) == set(details)

        admin = client.get("/admin")
        assert admin.status_code == 200
        assert optional["verification"] in admin.text


def test_private_boundaries(core):
    with browser(core) as client:
        assert client.get("/admin").status_code in (401, 403)
        assert client.get("/p/sparc/data/train.csv").status_code == 200
        for path in ["/p/sparc/data/hidden.json", "/p/sparc/data/Rotmod_LTG.zip",
                     "/.ufg/ufg.sqlite3", "/static/000/scene.js"]:
            assert client.get(path).status_code == 404
        response = client.post("/playground", data={"formula":"gbar","action":"submit","problem_id":"sparc"})
        assert response.status_code == 403
        assert client.get("/auth/unknown").status_code == 503
