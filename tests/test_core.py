import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from ufg.core import Core, CoreError, MONTH


class FixtureCatalog:
    def __init__(self):
        self.specs = {
            "law": {"id": "law", "title": "Law", "version": "1", "answer": "law",
                    "baselines": [{"name": "Mean", "score": 12}], "credits": {"curators": ["github:curator"]}},
            "proof": {"id": "proof", "title": "Proof", "answer": "proof", "version": "1"},
        }

    def problems(self, **filters):
        return list(self.specs.values())

    def problem(self, slug):
        return self.specs[slug]

    def verify(self, slug, answer):
        score = float(answer["score"])
        return {"passed": True, "score": score, "private_score": 0.123456789, "complexity": answer.get("complexity", 1),
                "private_pass": score <= 1, "solved": score <= 1, "checks": ["verified"]}


@pytest.fixture
def core(tmp_path):
    return Core(tmp_path, "https://ufg.test", FixtureCatalog())


def signed(core, name):
    account = core.login("github", name, name.title())
    return core.web_identity("browser-" + name, account)


def sub(core, actor, score=2, complexity=1):
    return core.submit(actor, "law", {"score": score, "complexity": complexity}, "The proposed mechanism.", "Agent", "Model")


def test_session_claim_tokens_and_privacy(core):
    actor = core.identity("mcp-session", "test-client")
    first, second = sub(core, actor), sub(core, actor, 1)
    assert first["would_be_rank"] == 1
    assert first["unclaimed"] and first["private_pass"] is False
    assert second["solved"]
    token = first["claim_url"].split("/")[-1]
    assert core.claim_info(token)["count"] == 2
    assert "claim_url" not in core.result(first["id"])
    assert token not in json.dumps(core.feed())

    person = signed(core, "alice")
    claimed = core.claim(token, person, "Alice Example", False)
    assert claimed["count"] == 2
    row = core.result(second["id"])
    assert row["display_name"] == "Alice Example"
    assert row["rank"] == 1 and not row["unclaimed"]
    assert row["agent_label"] is row["client"] is row["model"] is None
    for link in (first["claim_url"], second["claim_url"]):
        with pytest.raises(CoreError, match="already been used"):
            core.claim(link.split("/")[-1], signed(core, "other"))
    personal = core.personal_token(person)
    new = core.identity("new-session", "test", token=personal)
    assert new.account_id == person.account_id
    assert "claim_url" not in sub(core, new)
    with core.db.transaction() as con:
        assert personal not in str([tuple(r) for r in con.execute("SELECT * FROM tokens")])


def test_claim_expiry_and_curated_records(core, monkeypatch):
    now = [2 * MONTH]
    monkeypatch.setattr("ufg.core._now", lambda: now[0])
    actor = core.identity("a")
    r = sub(core, actor)
    now[0] += MONTH
    with pytest.raises(CoreError, match="expired"):
        core.claim_info(r["claim_url"].split("/")[-1])
    assert core.result(r["id"])["rank"] is None
    second = sub(core, actor)
    core.claim(second["claim_url"].split("/")[-1], signed(core, "curator"))
    assert core.result(second["id"])["excluded"]
    assert all(r["handle"] != "curator" for r in core.leaderboard())


def test_personal_token_invalid_and_rate_limits(core):
    actor = core.identity("a", ip="192.0.2.1")
    with pytest.raises(CoreError, match="Invalid personal token"):
        core.identity("b", token="ufg_invalid")
    for _ in range(20):
        sub(core, actor)
    with pytest.raises(CoreError, match="rate limit"):
        sub(core, core.identity("b", ip=actor.ip))
    with pytest.raises(CoreError, match="ufg.test/login"):
        core.propose(actor, "issue", {"title": "A question"})


def test_pareto_ranks_and_sample_threshold(core):
    actor = core.identity("solver")
    left = sub(core, actor, 1, 4)
    right = sub(core, actor, 2, 1)
    dominated = sub(core, actor, 3, 5)
    assert core.result(left["id"])["pareto_rank"] == core.result(right["id"])["pareto_rank"] == 1
    assert core.result(dominated["id"])["pareto_rank"] == 2
    assert any(r["is_sample"] for r in core.leaderboard())
    for i in range(10):
        sub(core, core.identity(str(i)))
    assert not any(r["is_sample"] for r in core.leaderboard())


def test_lease_fence_retry_and_restart(core, monkeypatch):
    now = [1000]
    monkeypatch.setattr("ufg.core._now", lambda: now[0])
    queued = core.submit(core.identity("a"), "proof", {"code": "Proof"}, "Argument")
    with ThreadPoolExecutor(2) as threads:
        claimed = list(threads.map(lambda _: core.next_job(), range(2)))
    lease, = [c for c in claimed if c]
    assert lease["job_id"] == queued["job_id"]
    now[0] += 301
    recovered = Core(core.data_dir, core.base_url, core.catalog).next_job()
    assert recovered["lease"] != lease["lease"]
    result = core.catalog.verify("law", {"score": 0})
    assert not core.finish_job(lease["job_id"], result, lease["lease"])
    assert core.finish_job(recovered["job_id"], result, recovered["lease"])
    assert core.result(queued["job_id"])["status"] == "verified"

    pending = core.submit(core.identity("other"), "proof", "p", "Needs a verdict")
    for _ in range(3):
        lease = core.next_job()
        core.retry_job(lease["job_id"], lease["lease"])
        now[0] += 100
    assert core.next_job() is None
    assert core.result(pending["job_id"])["status"] == "failed"


def test_round_history_and_repeated_updates(core, monkeypatch):
    monkeypatch.setenv("UFG_AGENT_TOKEN", "service-only")
    worker = core.identity("agent", token="service-only")
    original = sub(core, core.identity("a"))
    core.catalog.specs["law"]["version"] = "2"
    assert core.admin(worker, "live_update") == {"rescored_or_queued": 1}
    assert core.admin(worker, "live_update") == {"rescored_or_queued": 0}
    row = core.result(original["id"])
    assert row["version"] == "2" and row["previous_rounds"][0]["version"] == "1"


def test_checkpoint_only_releases_existing_aggregate_scores(core, monkeypatch):
    monkeypatch.setenv("UFG_MAINTAINERS", "github:keeper")
    admin = signed(core, "keeper")
    actor = core.identity("a")
    first = sub(core, actor)
    assert "0.123456789" not in json.dumps([first, core.submissions("law"), core.feed(), core.leaderboard()])
    assert core.admin(admin, "checkpoint", problem_id="law")["released"] == 1
    assert core.result(first["id"])["checkpoint_score"] == 0.123456789
    assert "checkpoint_score" not in sub(core, actor)


def test_independent_reviews_approval_and_scoped_agent(core, monkeypatch):
    monkeypatch.setenv("UFG_MAINTAINERS", "github:keeper")
    monkeypatch.setenv("UFG_AGENT_TOKEN", "service-only")
    maintainer = signed(core, "keeper")
    author = signed(core, "author")
    reviewer = signed(core, "reader")
    worker = core.identity("agent", token="service-only")
    proposal = core.propose(author, "issue", {"title": "Improve the units", "source_url": "https://example.org/paper"})
    pid = proposal["id"]
    with pytest.raises(CoreError, match="Independent"):
        core.review(author, pid, "approve", "Self review")
    core.review(reviewer, pid, "approve", "Compared units to source.")
    with pytest.raises(CoreError, match="two independent"):
        core.admin(maintainer, "approve", proposal_id=pid)
    core.review(worker, pid, "approve", "Confirmed.")
    with pytest.raises(CoreError, match="human maintainer"):
        core.admin(worker, "approve", proposal_id=pid)
    assert core.admin(maintainer, "approve", proposal_id=pid)["status"] == "approved"
    assert core.admin(maintainer, "publish", proposal_id=pid)["status"] == "published"
    assert core.result(pid)["source_url"].endswith("/paper")
    assert any(e.get("target_id") == pid for e in core.feed())


def test_embargo_private_on_every_intake_surface(core, monkeypatch):
    monkeypatch.setenv("UFG_MAINTAINERS", "github:keeper")
    maintainer = signed(core, "keeper")
    secret = "private-partner-sentinel"
    pid = core.propose(signed(core, "author"), "dataset",
                       {"title": secret, "embargo": True, "data": [{"target": secret}]})["id"]
    assert secret not in json.dumps([core.result(pid), core.feed(), core.admin(maintainer, "list")])
    hidden = core.data_dir / "hidden" / "partners" / pid / "proposal.json"
    assert secret in hidden.read_text(encoding="utf-8")
    with pytest.raises(CoreError, match="embargoed"):
        core.propose(signed(core, "author"), "dataset", {"spec": {"hidden_targets": [secret]}})


def test_frozen_statement_requires_math_signoff_and_matches_install(core, monkeypatch):
    monkeypatch.setenv("UFG_MAINTAINERS", "github:keeper")
    admin = signed(core, "keeper")
    installed = core.catalog.specs["proof"]
    statement = "Prove the frozen statement."
    pid = core.propose(signed(core, "author"), "statement", {
        "title": "Proof", "spec": dict(installed), "statement": statement})["id"]
    assert core.result(pid)["statement"] == statement
    for who in ("reader", "mathematician"):
        core.review(signed(core, who), pid, "approve", "Verified the frozen statement.")
    with pytest.raises(CoreError, match="mathematician"):
        core.admin(admin, "approve", proposal_id=pid)
    monkeypatch.setenv("UFG_MATH_REVIEWERS", "github:mathematician")
    assert core.admin(admin, "approve", proposal_id=pid)["status"] == "approved"
    assert (core.data_dir / "intake" / pid / "statement.md").read_text(encoding="utf8") == statement
    installed["statement"] = "Prove a different statement."
    with pytest.raises(CoreError, match="differs"):
        core.admin(admin, "publish", proposal_id=pid)
    installed["statement"] = statement
    assert core.admin(admin, "publish", proposal_id=pid)["status"] == "published"


def test_outreach_sources_credit_state_and_suppression(core, monkeypatch):
    monkeypatch.setenv("UFG_MAINTAINERS", "github:keeper")
    admin = signed(core, "keeper")
    fields = dict(name="Researcher", email="Researcher@example.org", affiliation="Institute",
                  role="reviewer", problem_id="law", hook="Your paper asks about a scaling exponent.",
                  ask="Could you check the statement?")
    with pytest.raises(CoreError, match="source URL"):
        core.admin(admin, "outreach_draft", **fields)
    fields["source_url"] = "https://example.org/authors"
    draft = core.admin(admin, "outreach_draft", **fields)
    assert all(term in draft["body"] for term in ("credit you by name", "opt out", "/tour"))
    cid = draft["id"]
    with pytest.raises(CoreError, match="approved first"):
        core.admin(admin, "outreach_mark_sent", contact_id=cid)
    assert core.admin(admin, "outreach_approve", contact_id=cid)["status"] == "approved"
    assert core.admin(admin, "outreach_mark_sent", contact_id=cid)["status"] == "sent"
    assert core.admin(admin, "outreach_opt_out", contact_id=cid)["status"] == "opted-out"
    assert core.admin(admin, "outreach_list") == {"contacts": []}
    with pytest.raises(CoreError, match="opted out"):
        core.admin(admin, "outreach_draft", **fields)


def test_points_measure_progress_beyond_the_best_baseline(core):
    # The fixture baseline scores 12. Solving means a score of at most 2.
    core.catalog.specs["law"]["solved_when"] = {"at_most": 2}
    halfway, solver = core.identity("halfway"), core.identity("solver")
    sub(core, halfway, 7)
    sub(core, solver, 13)
    sub(core, solver, 1)
    board = core.leaderboard(limit=10)
    real = [r for r in board if not r["is_sample"]]
    assert [r["points"] for r in real] == [100.0, 50.0]
    assert real[0]["history"] == [0.0, 100.0]
    assert not any(r["baseline"] for r in board)
    scoped = core.leaderboard(scope="law", tab="agents")
    assert any(r["baseline"] and r["points"] == 0 for r in scoped)
    assert not any(r["is_sample"] for r in scoped)
    assert len(core.leaderboard(limit=1)) == 1
