"""The application service used by both the HTTP pages and MCP."""

import hashlib
import hmac
import json
import math
import os
import re
import secrets
import tempfile
import time
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from .db import Database


MONTH = 30 * 24 * 3600
MAX_ATTEMPTS = 3
HASHER = PasswordHasher()


class CoreError(ValueError):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class Actor:
    session_id: str
    client: str
    ip: str
    account_id: int | None
    handle: str
    display_name: str
    scope: str


def _id(prefix):
    return prefix + "_" + secrets.token_urlsafe(12)


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _contains_private_fields(value):
    if isinstance(value, dict):
        return any(str(k).lower() in {"hidden", "hidden_public", "hidden_private", "hidden_targets", "hidden_instances"}
                   or _contains_private_fields(v) for k, v in value.items())
    return isinstance(value, list) and any(_contains_private_fields(v) for v in value)


def _now():
    return int(time.time())


def _date(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def _text(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise CoreError(f"{label} must contain 1–{limit} characters.")
    return value.strip()


def _json(value, limit):
    try:
        packed = json.dumps(value, separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError, RecursionError) as exc:
        raise CoreError("Expected finite JSON data.") from exc
    if len(packed) > limit:
        raise CoreError("Payload too large.", 413)
    return packed


def _event(con, kind, message, problem_id=None, submission_id=None, target_id=None):
    con.execute("INSERT INTO events(kind,message,problem_id,submission_id,target_id,created_at) VALUES(?,?,?,?,?,?)",
                (kind, message, problem_id, submission_id, target_id, _now()))


def _signed(actor):
    if actor.account_id is None:
        raise CoreError("Sign in to contribute. Open the sign_in_url from whoami().", 401)


def _scope(provider, subject):
    if provider == "service":
        return "agent"
    admins = {item.strip() for item in os.getenv("UFG_MAINTAINERS", "").split(",")}
    return "admin" if f"{provider}:{subject}" in admins else "user"


def _handle(display_name):
    ascii_name = unicodedata.normalize("NFKD", display_name).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "-", ascii_name.lower()).strip("-")[:48] or "solver"


SUMMARY_QUERY = """
    SELECT s.rowid AS sequence,s.id,s.problem_id,s.version,s.status,s.score,s.complexity,s.private_pass,s.solved,
        s.excluded,s.created_at,s.account_id,s.client,a.show_agent,
        coalesce(a.display_name,t.handle) AS display_name,coalesce(a.handle,t.handle) AS handle,
        CASE WHEN coalesce(a.show_agent,1) THEN s.agent_label END AS agent_label,
        CASE WHEN coalesce(a.show_agent,1) THEN s.model END AS model
    FROM submissions s JOIN sessions t ON s.session_id=t.id LEFT JOIN accounts a ON s.account_id=a.id
"""


class Core:
    def __init__(self, data_dir: Path, base_url: str, catalog=None):
        self.data_dir = Path(data_dir)
        self.base_url = base_url.rstrip("/")
        self.db = Database(self.data_dir)
        if catalog is None:
            from .catalog import Catalog
            catalog = Catalog(self.data_dir)
        self.catalog = catalog

    def _account(self, provider, subject, display_name):
        subject = _text(subject, "Provider subject", 512)
        name = _text(display_name, "Display name", 100)
        with self.db.transaction(write=True) as con:
            row = con.execute("SELECT id FROM accounts WHERE provider=? AND subject=?", (provider, subject)).fetchone()
            if row:
                return row["id"]
            handle = _handle(name)
            if handle.startswith("anonymous-") or con.execute("SELECT 1 FROM accounts WHERE handle=?", (handle,)).fetchone():
                handle += "-" + secrets.token_hex(4)
            return con.execute("INSERT INTO accounts(provider,subject,display_name,handle) VALUES(?,?,?,?)",
                               (provider, subject, name, handle)).lastrowid

    def login(self, provider, subject, display_name):
        if provider not in {"google", "github", "orcid"}:
            raise CoreError("Unknown identity provider.", 401)
        return self._account(provider, subject, display_name)

    def web_identity(self, session_id, account_id=None, ip="", client="browser"):
        sid = _digest(_text(session_id, "Session identifier", 512))
        client = str(client or "MCP")[:100]
        with self.db.transaction() as con:
            session = con.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
        if not session:
            with self.db.transaction(write=True) as con:
                animal = secrets.choice(("otter", "lynx", "tern", "ibis", "finch", "wren"))
                handle = f"anonymous-{animal}-{secrets.token_hex(5)}"
                con.execute("INSERT INTO sessions(id,handle,client) VALUES(?,?,?) ON CONFLICT(id) DO NOTHING",
                            (sid, handle, client))
                session = con.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
        if account_id is None:
            return Actor(sid, session["client"], ip, None, session["handle"], session["handle"], "anonymous")
        with self.db.transaction() as con:
            row = con.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
        if not row:
            raise CoreError("Sign in again.", 401)
        return Actor(sid, session["client"], ip, account_id, row["handle"], row["display_name"],
                     _scope(row["provider"], row["subject"]))

    def identity(self, session_id, client="", ip="", token=None):
        account_id = None
        if token is not None:
            service_token = os.getenv("UFG_AGENT_TOKEN")
            if service_token and hmac.compare_digest(token.encode(), service_token.encode()):
                account_id = self._account("service", "dispatcher", "Up for Grabs agents")
            else:
                prefix, _, secret = token.partition(".")
                if not prefix.startswith("ufg_") or len(prefix) > 40 or len(secret) != 43:
                    raise CoreError("Invalid personal token.", 401)
                with self.db.transaction() as con:
                    row = con.execute("SELECT * FROM tokens WHERE selector=?", (prefix,)).fetchone()
                try:
                    valid = row and HASHER.verify(row["digest"], secret)
                except VerificationError:
                    valid = False
                if not valid:
                    raise CoreError("Invalid personal token.", 401)
                account_id = row["account_id"]
        return self.web_identity(session_id, account_id, ip, client or "MCP")

    def personal_token(self, actor):
        _signed(actor)
        if actor.scope == "agent":
            raise CoreError("Personal tokens require a human account.", 403)
        self._limit(actor, "tokens", 5)
        selector, secret = "ufg_" + secrets.token_urlsafe(9), secrets.token_urlsafe(32)
        digest = HASHER.hash(secret)
        with self.db.transaction(write=True) as con:
            con.execute("INSERT INTO tokens VALUES(?,?,?)", (selector, digest, actor.account_id))
        return selector + "." + secret

    def whoami(self, actor):
        return {"display_name": actor.display_name, "handle": actor.handle, "scope": actor.scope,
                "client": actor.client, "anonymous": actor.account_id is None,
                "sign_in_url": self.base_url + "/login"}

    def _limit(self, actor, action, limit):
        hour = _now() // 3600
        keys = [f"session:{actor.session_id}"]
        if actor.account_id:
            keys.append(f"account:{actor.account_id}")
        if actor.ip:
            keys.append("ip:" + _digest(actor.ip))
        with self.db.transaction(write=True) as con:
            con.execute("DELETE FROM limits WHERE hour<?", (hour - 1,))
            for key in keys:
                count, = con.execute("""
                    INSERT INTO limits VALUES(?,?,1)
                    ON CONFLICT(scope,hour) DO UPDATE SET uses=uses+1 RETURNING uses
                """, (action + ":" + key, hour)).fetchone()
                if count > limit:
                    raise CoreError("Hourly rate limit reached. Try again next hour.", 429)

    def problems(self, query=None, domain=None, answer=None, status=None, category=None, *, compact=False):
        filters = dict(query=query, domain=domain, answer=answer, status=status)
        if category:
            filters["category"] = category
        if compact:
            filters["compact"] = True
        return self.catalog.problems(**filters)

    def problem(self, id):
        try:
            return self.catalog.problem(id)
        except KeyError:
            raise CoreError("Unknown problem.", 404) from None

    def submit(self, actor, problem_id, answer, explanation, agent_label=None, model=None):
        spec = self.problem(problem_id)
        problem_id = spec["id"]
        explanation = _text(explanation, "Explanation", 8000)
        packed = _json(answer, 4_000_000)
        label = _text(agent_label, "Agent label", 100) if agent_label else None
        model = _text(model, "Model", 100) if model else None
        self._limit(actor, "submit", 120 if actor.account_id else 20)
        remote = spec["answer"] in ("proof", "optimize")
        if remote:
            outcome = {}
            status = "queued"
        else:
            try:
                outcome = self.catalog.verify(problem_id, answer)
            except ValueError as exc:
                raise CoreError(str(exc)) from exc
            status = "verified" if outcome["passed"] else "rejected"
        now = _now()
        sid = _id("sub")
        token = secrets.token_urlsafe(32) if actor.account_id is None else None
        job_id = _id("job") if remote else None
        with self.db.transaction(write=True) as con:
            if actor.account_id is None:
                con.execute("DELETE FROM claims WHERE expires<=?", (now,))
            excluded = self._curator(con, spec, actor.account_id)
            con.execute("""
                INSERT INTO submissions(id,problem_id,version,session_id,account_id,client,agent_label,
                    model,answer,explanation,status,score,complexity,private_pass,solved,checks,excluded,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (sid, problem_id, str(spec.get("version", "1")), actor.session_id, actor.account_id, actor.client,
                  label, model, packed, explanation, status, outcome.get("score"), outcome.get("complexity", 0),
                  bool(outcome.get("private_pass")), bool(outcome.get("solved")), _json(outcome.get("checks", []), 8000),
                  excluded, now))
            if token:
                con.execute("INSERT INTO claims VALUES(?,?,?,?)", (_digest(token), sid, actor.session_id, now + MONTH))
            if remote:
                con.execute("INSERT INTO jobs(id,submission_id,state,ready_at) VALUES(?,?,?,?)", (job_id, sid, "queued", now))
            self._private_score(con, sid, str(spec["version"]), outcome)
            self._submission_event(con, sid, problem_id, status)
        result = self.result(sid)
        result["would_be_rank"] = result["rank"]
        if token:
            result["claim_url"] = f"{self.base_url}/claim/{token}"
        return result

    def _curator(self, con, spec, account_id):
        if account_id is None:
            return False
        user = con.execute("SELECT handle,provider,subject FROM accounts WHERE id=?", (account_id,)).fetchone()
        references = spec.get("credits", {}).get("curators", [])
        return user["handle"] in references or f"{user['provider']}:{user['subject']}" in references

    def _submission_event(self, con, sid, problem_id, status):
        kind = "submission"
        if status == "verified":
            spec = self.problem(problem_id)
            eligible = [r for r in self._eligible(con, problem_id) if r["version"] == str(spec["version"])]
            baselines = self._baselines(spec)
            best = min(eligible + baselines, key=self._order, default=None)
            if best and best["id"] == sid:
                kind = "record"
        message = f"New record on {problem_id}." if kind == "record" else f"Submission {status} on {problem_id}."
        _event(con, kind, message, problem_id, sid)

    @staticmethod
    def _order(row):
        complexity = row["complexity"] if row["complexity"] is not None else math.inf
        return (row["score"], complexity, row["created_at"], row.get("sequence", 0), row["id"])

    def _eligible(self, con, problem_id=None):
        query = SUMMARY_QUERY + """
            WHERE s.status='verified' AND s.excluded=0 AND s.score IS NOT NULL
            AND (s.account_id IS NOT NULL OR s.created_at>?)
        """
        args = [_now() - MONTH]
        if problem_id is not None:
            query += " AND s.problem_id=?"
            args.append(problem_id)
        return [dict(row) for row in con.execute(query + " ORDER BY s.rowid", args)]

    def _baselines(self, spec):
        records = []
        for i, baseline in enumerate(spec.get("baselines", [])):
            score = baseline.get("score")
            if type(score) not in (int, float) or not math.isfinite(score):
                continue
            name = baseline["name"]
            records.append(dict(id=f"baseline-{spec['id']}-{i}", problem_id=spec["id"],
                                version=str(spec.get("version", "1")), score=score,
                                complexity=baseline.get("complexity", None if spec["answer"] == "law" else 0),
                                created_at=0,
                                account_id=-1, display_name=name, handle=None, agent_label=None,
                                model=None, solved=False, client="baseline", baseline=True))
        return records

    def result(self, submission_id):
        with self.db.transaction() as con:
            if submission_id.startswith("proposal_"):
                return self._proposal(con, submission_id)
            row = con.execute(SUMMARY_QUERY + " WHERE s.id=? OR s.id=(SELECT submission_id FROM jobs WHERE id=?)",
                              (submission_id, submission_id)).fetchone()
            if not row:
                raise CoreError("Unknown submission.", 404)
            record = dict(row)
            detail = con.execute("SELECT answer,explanation,checks FROM submissions WHERE id=?", (row["id"],)).fetchone()
            record.update(dict(detail))
            record["answer"] = json.loads(record["answer"])
            record["checks"] = json.loads(record["checks"])
            record["reviews"] = self._reviews(con, row["id"])
            job = con.execute("SELECT id FROM jobs WHERE submission_id=?", (row["id"],)).fetchone()
            if job:
                record["job_id"] = job["id"]
            record["previous_rounds"] = [dict(r) for r in con.execute("""
                SELECT r.version,r.status,r.score,r.complexity,r.private_pass,r.solved,
                       CASE WHEN p.released THEN p.score END AS checkpoint_score
                FROM round_scores r LEFT JOIN private_scores p ON r.submission_id=p.submission_id AND r.version=p.version
                WHERE r.submission_id=? ORDER BY r.rowid
            """, (row["id"],))]
            release = con.execute("SELECT score FROM private_scores WHERE submission_id=? AND version=? AND released=1",
                                  (row["id"], row["version"])).fetchone()
            if release:
                record["checkpoint_score"] = release["score"]
            spec = self.problem(record["problem_id"])
            records = [r for r in self._eligible(con, record["problem_id"]) + self._baselines(spec)
                       if r["version"] == record["version"]]
        ordered = sorted(records, key=self._order)
        rank = next((i for i, r in enumerate(ordered, 1) if r["id"] == row["id"]), None)
        record["rank"] = rank
        record["submission_id"] = record["id"]
        record["pareto_rank"] = self._pareto_rank(ordered, record) if rank is not None else None
        record["created_at"] = _date(record["created_at"])
        record["private_pass"] = bool(record["private_pass"])
        record["solved"] = bool(record["solved"])
        record["unclaimed"] = record.pop("account_id") is None
        if record.pop("show_agent") == 0:
            record["client"] = None
        return record

    @staticmethod
    def _pareto_rank(ordered, record):
        # Each point's layer is one deeper than its deepest strict dominator.
        # Prefix maxima over compressed complexity values keep this O(n log n).
        ordered = [r for r in ordered if r["complexity"] is not None]
        costs = sorted({r["complexity"] for r in ordered})
        position = {cost: i for i, cost in enumerate(costs, 1)}
        tree = [0] * (len(costs) + 1)
        last, layer = None, 0
        for r in ordered:
            point = (r["score"], r["complexity"])
            if point != last:
                i = position[point[1]]
                deepest = 0
                while i:
                    deepest = max(deepest, tree[i])
                    i -= i & -i
                layer = deepest + 1
                i = position[point[1]]
                while i < len(tree):
                    tree[i] = max(tree[i], layer)
                    i += i & -i
                last = point
            if r["id"] == record["id"]:
                return layer

    def submissions(self, problem_id):
        self.problem(problem_id)
        with self.db.transaction() as con:
            ids = con.execute("SELECT id FROM submissions WHERE problem_id=? ORDER BY rowid DESC LIMIT 50",
                              (problem_id,)).fetchall()
        return [self.result(r["id"]) for r in ids]

    def best_law(self, problem_id):
        spec = self.problem(problem_id)
        if spec["answer"] != "law":
            return None
        candidates = []
        for i, baseline in enumerate(spec.get("baselines", [])):
            if baseline.get("formula") and type(baseline.get("score")) in (float, int):
                key = (baseline["score"], baseline.get("complexity", math.inf), 0, i)
                candidates.append((key, baseline["formula"]))
        with self.db.transaction() as con:
            row = con.execute("""
                SELECT answer,score,complexity,created_at,rowid FROM submissions
                WHERE problem_id=? AND version=? AND status='verified' AND excluded=0 AND score IS NOT NULL
                    AND (account_id IS NOT NULL OR created_at>?)
                ORDER BY score,complexity,created_at,rowid LIMIT 1
            """, (spec["id"], str(spec["version"]), _now() - MONTH)).fetchone()
        if row:
            answer = json.loads(row["answer"])
            formula = answer if isinstance(answer, str) else answer.get("formula")
            if formula:
                candidates.append(((row["score"], row["complexity"], row["created_at"], row["rowid"]), formula))
        return min(candidates, default=(None, None))[1]

    @staticmethod
    def _points_scale(spec, baselines):
        """0 points at the best existing baseline, 100 at the solved threshold. Higher is better,
        and points measure progress beyond what is already known."""
        target = (spec.get("solved_when") or {}).get("at_most")
        best = min((b["score"] for b in baselines), default=None)
        return best, target if type(target) in (int, float) else None

    @staticmethod
    def _points(score, scale):
        reference, target = scale
        if type(score) not in (int, float) or not math.isfinite(score) or target is None:
            return 0.0
        if reference is None or reference <= target:
            return 100.0 if score <= target else 0.0
        return round(100 * min(1.0, max(0.0, (reference - score) / (reference - target))), 1)

    def leaderboard(self, scope="global", tab="agents", limit=None):
        tab = (tab or "agents").lower().replace(" ", "-")
        if tab == "closest":
            tab = "closest-to-solved"
        if tab not in {"agents", "humans", "teams", "records", "closest-to-solved"}:
            raise CoreError("Unknown leaderboard tab.")
        with self.db.transaction() as con:
            active = self._eligible(con, None if scope == "global" else scope)
            samples = con.execute("SELECT * FROM samples WHERE tab=? ORDER BY name", (tab,)).fetchall()
        if scope != "global":
            problems = [self.problem(scope)]
        elif tab in {"records", "closest-to-solved"}:
            problems = self.problems()
        else:
            # Contributor boards only need baselines for problems with entries.
            active_problems = {row["problem_id"] for row in active}
            problems = [self.problem(slug) for slug in self.catalog.specs if slug in active_problems]
        specs = {spec["id"]: spec for spec in problems}
        groups = defaultdict(list)
        for r in active:
            spec = specs.get(r["problem_id"])
            if spec and str(spec.get("version", "1")) == r["version"]:
                groups[r["problem_id"]].append(r)
        winners, scales = set(), {}
        for spec in specs.values():
            entries = groups[spec["id"]]
            baselines = self._baselines(spec)
            scales[spec["id"]] = self._points_scale(spec, baselines)
            entries.extend(baselines)
            if entries:
                winners.add(min(entries, key=self._order)["id"])

        def category(r):
            if r.get("baseline"):
                return "baseline"
            return "human" if r["client"] == "browser" and not r["agent_label"] else "agent"

        buckets = defaultdict(list)
        for problem_id, entries in groups.items():
            for r in entries:
                kind = category(r)
                if tab == "agents" and kind == "human" or tab == "humans" and kind != "human" or tab == "teams":
                    continue
                if tab in {"records", "closest-to-solved"} and r["id"] not in winners:
                    continue
                # Baselines are reference rows on a problem's own board, not contributors overall.
                if kind == "baseline" and scope == "global" and tab not in {"records", "closest-to-solved"}:
                    continue
                # A baseline belongs to exactly one problem. Named agents are grouped by operator.
                key = (problem_id,) if tab in {"records", "closest-to-solved"} else (
                    r["handle"] or r["id"], (r["agent_label"] or r["model"]) if kind == "agent" else None)
                buckets[key].append(r)
        board = []
        for entries in buckets.values():
            recs = sum(r["id"] in winners for r in entries)
            latest = max(entries, key=lambda r: (r["created_at"], r.get("sequence", 0)))
            best = min(entries, key=self._order) if scope != "global" else latest
            kind = category(best)
            # Points: the best submission on each problem counts, summed across problems.
            per_problem, history = {}, []
            for r in sorted(entries, key=lambda r: (r["created_at"], r.get("sequence", 0))):
                gained = self._points(r["score"], scales[r["problem_id"]])
                if gained > per_problem.get(r["problem_id"], -1):
                    per_problem[r["problem_id"]] = gained
                    history.append(round(sum(per_problem.values()), 1))
            points = round(sum(per_problem.values()), 1)
            floor = specs[best["problem_id"]].get("noise_floor")
            score = best["score"]
            gap = max(0, score - floor) if type(floor) in (float, int) else None
            # Only dimensionless relative gaps can be compared across problems.
            relative_gap = gap / abs(floor) if gap is not None and floor != 0 else None
            board.append(dict(name=best["display_name"], handle=best["handle"], kind=kind,
                              agent_label=best["agent_label"], model=best["model"], records=recs,
                              solves=len({r["problem_id"] for r in entries if r["solved"]}),
                              submissions=sum(not r.get("baseline", False) for r in entries), score=score,
                              points=points, baseline=kind == "baseline",
                              problem_id=best["problem_id"], unclaimed=best["account_id"] is None,
                              is_sample=False, latest=_date(latest["created_at"]) if latest["created_at"] else None,
                              history=history[-20:], gap=gap, relative_gap=relative_gap,
                              record_ids=[r["id"] for r in entries if r["id"] in winners],
                              order=self._order(best)))
        if tab == "closest-to-solved":
            board = sorted((row for row in board if row["relative_gap"] is not None), key=lambda r: r["relative_gap"])
        elif scope == "global":
            board.sort(key=lambda r: (-r["points"], -r["records"], -r["solves"], -r["submissions"], r["name"]))
        else:
            board.sort(key=lambda r: r["order"])
        for rank, row in enumerate(board, 1):
            row["rank"] = rank
            del row["order"]
        if scope == "global" and len(board) < 10:
            for sample in samples:
                board.append(dict(rank=None, name=sample["name"], handle=None, kind=tab.rstrip("s"),
                                  agent_label=None, model=None, records=0, solves=0, submissions=0,
                                  score=None, points=None, baseline=False, problem_id=None, unclaimed=False, is_sample=True,
                                  latest=None, history=[], gap=None, relative_gap=None))
        return board[:limit] if limit else board

    def feed(self, since=0):
        try:
            cursor = max(0, int(since or 0))
        except (ValueError, TypeError):
            raise CoreError("Feed cursor must be an event ID.") from None
        with self.db.transaction() as con:
            if cursor:
                rows = con.execute("SELECT * FROM events WHERE id>? ORDER BY id LIMIT 100", (cursor,)).fetchall()
            else:
                rows = list(reversed(con.execute("SELECT * FROM events ORDER BY id DESC LIMIT 100").fetchall()))
        return [dict(dict(row), created_at=_date(row["created_at"])) for row in rows]

    def _active_claim(self, con, token):
        row = con.execute("SELECT * FROM claims WHERE digest=? AND expires>?", (_digest(token), _now())).fetchone()
        if not row:
            raise CoreError("This claim link has expired or has already been used.", 410)
        return row

    def claim_info(self, token):
        with self.db.transaction() as con:
            row = self._active_claim(con, token)
            count, = con.execute("SELECT count(*) FROM submissions WHERE session_id=? AND account_id IS NULL",
                                 (row["session_id"],)).fetchone()
        return {"submission": self.result(row["submission_id"]), "count": count, "expires": _date(row["expires"])}

    def claim(self, token, actor, display_name=None, show_agent=True):
        _signed(actor)
        if actor.scope == "agent":
            raise CoreError("Claims require a personal account.", 403)
        name = _text(display_name if display_name is not None else actor.display_name, "Display name", 100)
        with self.db.transaction(write=True) as con:
            row = self._active_claim(con, token)
            con.execute("UPDATE accounts SET display_name=?,show_agent=? WHERE id=?", (name, bool(show_agent), actor.account_id))
            problems = con.execute("SELECT DISTINCT problem_id FROM submissions WHERE session_id=? AND account_id IS NULL",
                                   (row["session_id"],)).fetchall()
            count = 0
            for entry in problems:
                spec = self.problem(entry["problem_id"])
                count += con.execute("""
                    UPDATE submissions SET account_id=?,excluded=?
                    WHERE session_id=? AND account_id IS NULL AND problem_id=?
                """, (actor.account_id, self._curator(con, spec, actor.account_id), row["session_id"], spec["id"])).rowcount
            con.execute("DELETE FROM claims WHERE session_id=?", (row["session_id"],))
            _event(con, "claim", f"{name} claimed {count} submission{'s' if count != 1 else ''}.",
                   submission_id=row["submission_id"])
        return {"count": count, "display_name": name, "handle": actor.handle, "submission": self.result(row["submission_id"])}

    def profile(self, handle):
        with self.db.transaction() as con:
            account = con.execute("SELECT * FROM accounts WHERE handle=?", (handle,)).fetchone()
            if account:
                rows = con.execute("SELECT id FROM submissions WHERE account_id=? ORDER BY rowid DESC LIMIT 50",
                                   (account["id"],)).fetchall()
                name = account["display_name"]
                roles = dict(con.execute("SELECT kind,count(*) FROM proposals WHERE author=? GROUP BY kind", (account["id"],)))
                roles["reviews"] = con.execute("SELECT count(*) FROM reviews WHERE author=?", (account["id"],)).fetchone()[0]
            else:
                session = con.execute("SELECT id FROM sessions WHERE handle=?", (handle,)).fetchone()
                if not session:
                    raise CoreError("Unknown profile.", 404)
                rows = con.execute("SELECT id FROM submissions WHERE session_id=? AND account_id IS NULL ORDER BY rowid DESC LIMIT 50",
                                   (session["id"],)).fetchall()
                name, roles = handle, {}
        return {"handle": handle, "display_name": name, "unclaimed": account is None, "roles": roles,
                "submissions": [self.result(row["id"]) for row in rows]}

    def propose(self, actor, kind, payload):
        if actor.account_id is None:
            raise CoreError(f"Sign in to propose at {self.base_url}/login.", 401)
        if kind not in {"problem", "dataset", "statement", "issue"} or not isinstance(payload, dict) or not payload:
            raise CoreError("Provide a proposal kind and a non-empty object.")
        packed = _json(payload, 100000)
        if not (kind == "dataset" and payload.get("embargo")) and _contains_private_fields(payload):
            raise CoreError("Submit held-out material as an embargoed dataset.")
        if source := payload.get("source_url"):
            source = _text(source, "Source URL", 2000)
            parsed = urlsplit(source)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                raise CoreError("Include an HTTP(S) source URL.")
        self._limit(actor, "propose", 30)
        pid = _id("proposal")
        with self.db.transaction(write=True) as con:
            if kind == "dataset" and payload.get("embargo"):
                self._write_file(self.data_dir / "hidden" / "partners" / pid / "proposal.json", packed)
                packed = _json({"embargo": True, "title": "Embargoed dataset"}, 1000)
            con.execute("INSERT INTO proposals(id,kind,author,payload,created_at) VALUES(?,?,?,?,?)",
                        (pid, kind, actor.account_id, packed, _now()))
            _event(con, "proposal", f"{actor.display_name} proposed a {kind}.", target_id=pid)
        return {"id": pid, "kind": kind, "status": "proposed"}

    def _reviews(self, con, target_id):
        return [dict(dict(row), created_at=_date(row["created_at"])) for row in con.execute("""
            SELECT a.handle,a.display_name,r.verdict,r.comment,r.created_at
            FROM reviews r JOIN accounts a ON r.author=a.id WHERE target=? ORDER BY r.created_at
        """, (target_id,))]

    def review(self, actor, target_id, verdict, comment):
        if actor.account_id is None:
            raise CoreError(f"Sign in to review at {self.base_url}/login.", 401)
        if verdict not in {"approve", "reject", "revise"}:
            raise CoreError("Use approve, reject or revise.")
        comment = _text(comment, "Review comment", 4000)
        self._limit(actor, "review", 60)
        with self.db.transaction(write=True) as con:
            target = con.execute("SELECT author,status FROM proposals WHERE id=?", (target_id,)).fetchone()
            if target and target["status"] in {"approved", "published"}:
                raise CoreError("This review is closed.", 409)
            if not target:
                target = con.execute("SELECT account_id AS author FROM submissions WHERE id=?", (target_id,)).fetchone()
            if not target:
                raise CoreError("Unknown review target.", 404)
            if target["author"] == actor.account_id:
                raise CoreError("Independent review required.", 403)
            con.execute("""
                INSERT INTO reviews VALUES(?,?,?,?,?) ON CONFLICT(target,author) DO UPDATE SET
                verdict=excluded.verdict,comment=excluded.comment,created_at=excluded.created_at
            """, (target_id, actor.account_id, verdict, comment, _now()))
            _event(con, "review", f"{actor.display_name} reviewed a contribution.", target_id=target_id)
        return {"target_id": target_id, "verdict": verdict, "comment": comment}

    def _proposal(self, con, pid):
        row = con.execute("""
            SELECT p.*,a.handle AS author_handle FROM proposals p JOIN accounts a ON p.author=a.id
            WHERE p.id=?
        """, (pid,)).fetchone()
        if not row:
            raise CoreError("Unknown proposal.", 404)
        payload = json.loads(row["payload"])
        public = {key: payload[key] for key in ("title", "source_url", "summary", "problem_id", "embargo",
                  "statement", "spec", "recipe", "license", "credits", "references",
                  "category", "answer", "verification", "best_known") if key in payload}
        public.update(id=pid, kind=row["kind"], status=row["status"], author=row["author_handle"],
                      reviews=self._reviews(con, pid), created_at=_date(row["created_at"]))
        return public

    @staticmethod
    def _write_file(path, contents):
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
            f.write(contents)
        name = Path(f.name)
        try:
            name.replace(path)
        finally:
            name.unlink(missing_ok=True)

    def _decision(self, actor, action, pid):
        with self.db.transaction(write=True) as con:
            entry = self._proposal(con, pid)
            row = con.execute("SELECT payload FROM proposals WHERE id=?", (pid,)).fetchone()
            payload = json.loads(row["payload"])
            if action == "approve":
                if entry["status"] in {"approved", "published"}:
                    return entry
                reviews = con.execute("""
                    SELECT r.verdict,a.provider,a.subject FROM reviews r
                    JOIN accounts a ON r.author=a.id WHERE r.target=?
                """, (pid,)).fetchall()
                if len(reviews) < 2 or any(r["verdict"] != "approve" for r in reviews):
                    raise CoreError("Approval requires two independent reviewers and all outstanding objections resolved.", 409)
                spec = payload.get("spec") or {}
                if not isinstance(spec, dict):
                    raise CoreError("A catalog spec must be an object.")
                if entry["kind"] == "statement" or spec.get("answer") == "proof":
                    math_reviewers = {v.strip() for v in os.getenv("UFG_MATH_REVIEWERS", "").split(",")}
                    if not any(f"{r['provider']}:{r['subject']}" in math_reviewers for r in reviews):
                        raise CoreError("A designated mathematician must sign off on the formal statement.", 409)
                if spec:
                    import yaml

                    # The draft is private and inert until included in the repository by its maintainer.
                    directory = self.data_dir / "intake" / pid
                    statement = _text(payload.get("statement"), "Statement", 80000)
                    if spec.get("answer") in {"law", "predict"} and not payload.get("embargo"):
                        from .data.intake import prepare_reviewed
                        import httpx

                        try:
                            prepare_reviewed(spec, statement, directory, self.data_dir)
                        except (ValueError, KeyError, TypeError, OSError, httpx.HTTPError):
                            raise CoreError("The approved recipe could not be prepared. Check its fields, redistribution terms and pinned source.", 422) from None
                    else:
                        self._write_file(directory / "statement.md", statement)
                        self._write_file(directory / "problem.yaml", yaml.safe_dump(spec, allow_unicode=True))
                state = "approved"
            else:
                if entry["status"] == "published":
                    return entry
                if entry["status"] != "approved" or payload.get("embargo"):
                    raise CoreError("Only approved public contributions can be published.", 409)
                if entry["kind"] != "issue":
                    proposed = payload.get("spec") or {}
                    problem_id = proposed.get("id") or payload.get("problem_id")
                    if not problem_id:
                        raise CoreError("Publish after installing the reviewed catalog version.", 409)
                    spec = self.problem(problem_id)
                    if str(spec["version"]) != str(proposed.get("version", payload.get("version", spec["version"]))):
                        raise CoreError("The installed catalog version differs from the reviewed version.", 409)
                    current = self.catalog.specs[spec["id"]] if proposed else {}
                    if proposed and (any(current.get(k) != v for k, v in proposed.items())
                                     or spec["statement"].strip() != payload["statement"].strip()):
                        raise CoreError("Installed spec or statement differs from the approved proposal.", 409)
                state = "published"
            con.execute("UPDATE proposals SET status=? WHERE id=?", (state, pid))
            _event(con, state, f"{actor.display_name} {state} a {entry['kind']}.", target_id=pid)
            return self._proposal(con, pid)

    def featured(self):
        with self.db.transaction() as con:
            row = con.execute("SELECT value FROM settings WHERE key='featured'").fetchone()
        return row[0] if row else None

    def admin(self, actor, action, **params):
        _signed(actor)
        if actor.scope not in {"admin", "agent"}:
            raise CoreError("Maintainer scope required.", 403)
        if actor.scope == "agent" and action not in {"list", "outreach_list", "outreach_draft", "live_update"}:
            raise CoreError("This action requires a human maintainer.", 403)
        if action in {"list", "outreach_list"}:
            with self.db.transaction() as con:
                contacts = [dict(r) for r in con.execute("SELECT * FROM contacts ORDER BY rowid DESC LIMIT 200")]
                if action == "outreach_list":
                    return {"contacts": contacts}
                ids = con.execute("SELECT id FROM proposals ORDER BY rowid DESC LIMIT 200").fetchall()
                return {"proposals": [self._proposal(con, r["id"]) for r in ids],
                        "contacts": contacts, "featured": self.featured()}
        if action in {"approve", "publish"}:
            pid = params.get("proposal_id") or params.get("target_id") or params.get("id")
            entry = self._decision(actor, action, pid)
            token = os.environ.get("UFG_CATALOG_TOKEN")
            if action == "approve" and entry.get("spec") and not entry.get("embargo") and token:
                from .publication import open_catalog_branch, PublicationError

                try:
                    entry["catalog_branch"] = open_catalog_branch(os.environ.get("UFG_CATALOG_REPO"),
                        token, pid, entry["spec"], self.data_dir / "intake" / pid)
                except PublicationError as exc:
                    raise CoreError(str(exc), 502) from None
            return entry
        if action.startswith("outreach_"):
            return self._outreach(action.removeprefix("outreach_"), params)
        if action == "live_update":
            return self._live_update(params.get("problem_id"))
        if action == "checkpoint":
            spec = self.problem(params.get("problem_id"))
            pid, version = spec["id"], str(spec["version"])
            with self.db.transaction(write=True) as con:
                count = con.execute("""UPDATE private_scores SET released=1 WHERE version=? AND released=0
                    AND submission_id IN (SELECT id FROM submissions WHERE problem_id=?)""", (version, pid)).rowcount
                if count:
                    _event(con, "checkpoint", f"Private aggregate scores released for round {version}.", pid)
                return {"problem_id": pid, "version": version, "released": count}
        if action == "feature":
            problem = self.problem(params.get("problem_id"))
            with self.db.transaction(write=True) as con:
                con.execute("INSERT OR REPLACE INTO settings VALUES('featured',?)", (problem["id"],))
                _event(con, "feature", f"Featured {problem['title']}.", problem["id"])
            return {"featured": problem["id"]}
        raise CoreError("Unknown administration action.")

    def _outreach(self, action, data):
        with self.db.transaction(write=True) as con:
            if action == "draft":
                email = _text(data.get("email"), "Professional email", 254).casefold()
                if not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", email):
                    raise CoreError("A professional email address is required.")
                if con.execute("SELECT 1 FROM suppression WHERE digest=?", (_digest(email),)).fetchone():
                    raise CoreError("This address has opted out.", 409)
                source = _text(data.get("source_url"), "Public source URL", 2000)
                if urlsplit(source).scheme not in {"http", "https"} or not urlsplit(source).hostname:
                    raise CoreError("Provide the URL listing this person's professional address.")
                name = _text(data.get("name"), "Name", 100)
                role = _text(data.get("role"), "Role", 120)
                affiliation = _text(data.get("affiliation"), "Affiliation", 250)
                hook = _text(data.get("hook"), "Paper or dataset and its open question", 2000)
                ask = _text(data.get("ask"), "Request", 1000)
                spec = self.problem(data.get("problem_id"))
                pid = spec["id"]
                if con.execute("SELECT 1 FROM contacts WHERE email=? AND problem_id=?", (email, pid)).fetchone():
                    raise CoreError("A contact already exists for this address and problem.", 409)
                subject = _text(data.get("subject") or f"Invitation to review {spec['title']}", "Subject", 250)
                method = {"proof": "the pinned Lean kernel", "construct": "an exact certificate checker",
                          "optimize": "correctness checks on hidden instances"}.get(spec["answer"], "scoring on held-out observations")
                body = (f"Dear {name},\n\n{hook}\n\nWe verify submissions using {method}. We would credit you by name "
                        f"as {role} on the problem page, results and any DOI write-up.\n\n{ask}\n\n"
                        f"{self.base_url}/p/{pid}\nWatch the tour: {self.base_url}/tour\n\n"
                        "To opt out of future invitations, reply with 'opt out'.")
                cid = _id("contact")
                con.execute("INSERT INTO contacts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                            (cid, name, email, source, affiliation, role, pid, hook, ask, subject, body, "drafted"))
                return {"id": cid, "subject": subject, "body": body, "status": "drafted"}
            cid = data.get("contact_id") or data.get("id")
            row = con.execute("SELECT * FROM contacts WHERE id=?", (cid,)).fetchone()
            if not row:
                raise CoreError("Unknown outreach contact.", 404)
            if action in {"opt_out", "delete"}:
                # Erase personal details on either request; retain only the suppression digest.
                con.execute("INSERT OR IGNORE INTO suppression VALUES(?)", (_digest(row["email"]),))
                con.execute("DELETE FROM contacts WHERE email=?", (row["email"],))
                return {"status": "opted-out" if action == "opt_out" else "deleted"}
            transitions = {"approve": ("drafted", "approved"), "mark_sent": ("approved", "sent"),
                           "replied": ("sent", "replied"), "joined": ("replied", "joined"),
                           "declined": ("replied", "declined")}
            if action not in transitions:
                raise CoreError("Unknown outreach action.")
            before, after = transitions[action]
            if row["status"] != before:
                raise CoreError(f"The contact must be {before} first.", 409)
            con.execute("UPDATE contacts SET status=? WHERE id=?", (after, cid))
            return {"id": cid, "status": after}

    def next_job(self):
        now = _now()
        with self.db.transaction(write=True) as con:
            exhausted = con.execute("""
                SELECT id,submission_id FROM jobs WHERE state IN ('running','queued') AND
                ready_at<=? AND attempts>=?
            """, (now, MAX_ATTEMPTS)).fetchall()
            for job in exhausted:
                self._unavailable(con, job["id"], job["submission_id"])
            job = con.execute("""
                SELECT j.id,j.submission_id,s.problem_id,s.answer FROM jobs j JOIN submissions s ON s.id=j.submission_id
                WHERE j.state IN ('queued','running') AND j.ready_at<=?
                ORDER BY j.ready_at,j.rowid LIMIT 1
            """, (now,)).fetchone()
            if not job:
                return None
            lease = secrets.token_urlsafe(24)
            con.execute("UPDATE jobs SET state='running',lease=?,ready_at=?,attempts=attempts+1 WHERE id=?",
                        (lease, now + 300, job["id"]))
            con.execute("UPDATE submissions SET status='running' WHERE id=?", (job["submission_id"],))
            return {"job_id": job["id"], "problem_id": job["problem_id"],
                    "answer": json.loads(job["answer"]), "lease": lease}

    def _leased(self, con, job_id, lease):
        return con.execute("""
            SELECT j.submission_id,j.attempts,s.problem_id FROM jobs j JOIN submissions s ON s.id=j.submission_id
            WHERE j.id=? AND j.lease=? AND j.state='running' AND j.ready_at>?
        """, (job_id, lease, _now())).fetchone()

    @staticmethod
    def _unavailable(con, job_id, sid):
        con.execute("UPDATE jobs SET state='failed',lease=NULL WHERE id=?", (job_id,))
        con.execute("""UPDATE submissions SET status='failed',score=NULL,private_pass=0,solved=0,
                    checks='["Verification service unavailable"]' WHERE id=?""", (sid,))
        _event(con, "verification", "Verification service unavailable.", submission_id=sid)

    def retry_job(self, job_id, lease):
        with self.db.transaction(write=True) as con:
            row = self._leased(con, job_id, lease)
            if not row:
                return False
            if row["attempts"] >= MAX_ATTEMPTS:
                self._unavailable(con, job_id, row["submission_id"])
            else:
                con.execute("UPDATE jobs SET state='queued',lease=NULL,ready_at=? WHERE id=?",
                            (_now() + 10 * row["attempts"], job_id))
                con.execute("UPDATE submissions SET status='queued' WHERE id=?", (row["submission_id"],))
        return True

    @staticmethod
    def _outcome(outcome):
        if not isinstance(outcome, dict) or type(outcome.get("passed")) is not bool:
            raise CoreError("Invalid verifier response.")
        score = outcome.get("score")
        passed = outcome["passed"]
        private, solved = outcome.get("private_pass"), outcome.get("solved")
        checks = outcome.get("checks")
        complexity = outcome.get("complexity", 0)
        if (type(complexity) is not int or not 0 <= complexity < 2**31 or type(private) is not bool
                or type(solved) is not bool or solved and not (passed and private)
                or not isinstance(checks, list) or not all(isinstance(s, str) and len(s) <= 200 for s in checks)
                or passed and (type(score) not in (int, float) or not math.isfinite(score))):
            raise CoreError("Invalid verifier response.")
        return ("verified" if passed else "rejected", score if passed else None, complexity,
                private and passed, solved, _json(checks, 8000))

    @staticmethod
    def _private_score(con, sid, version, outcome):
        private = outcome.get("private_score")
        if private is None:
            return
        if type(private) not in (int, float) or not math.isfinite(private):
            raise CoreError("Invalid verifier response.")
        con.execute("INSERT INTO private_scores(submission_id,version,score) VALUES(?,?,?)", (sid, version, private))

    def finish_job(self, job_id, outcome, lease):
        values = self._outcome(outcome)
        with self.db.transaction(write=True) as con:
            row = self._leased(con, job_id, lease)
            if not row:
                return False
            con.execute("UPDATE jobs SET state='done',lease=NULL WHERE id=?", (job_id,))
            con.execute("""UPDATE submissions SET status=?,score=?,complexity=?,private_pass=?,solved=?,checks=?
                        WHERE id=?""", (*values, row["submission_id"]))
            version, = con.execute("SELECT version FROM submissions WHERE id=?", (row["submission_id"],)).fetchone()
            self._private_score(con, row["submission_id"], version, outcome)
            self._submission_event(con, row["submission_id"], row["problem_id"], values[0])
        return True

    def _live_update(self, problem_id):
        # A catalog release pins a new version before it can create a scoring round.
        specs = self.problems() if problem_id is None else [self.problem(problem_id)]
        updated = 0
        for spec in specs:
            pid, version = spec["id"], str(spec["version"])
            with self.db.transaction() as con:
                rows = con.execute("SELECT id,version,answer FROM submissions WHERE problem_id=? AND version<>?",
                                   (pid, version)).fetchall()
            for row in rows:
                remote = spec["answer"] in {"proof", "optimize"}
                outcome = {}
                if remote:
                    values = ("queued", None, 0, False, False, "[]")
                else:
                    try:
                        outcome = self.catalog.verify(pid, json.loads(row["answer"]))
                        values = self._outcome(outcome)
                    except ValueError:
                        values = ("rejected", None, 0, False, False, '["Answer does not fit the new round"]')
                with self.db.transaction(write=True) as con:
                    archived = con.execute("""
                        INSERT OR IGNORE INTO round_scores SELECT id,version,status,score,complexity,private_pass,solved,checks
                        FROM submissions WHERE id=? AND version=?
                    """, (row["id"], row["version"])).rowcount
                    if not archived:
                        continue
                    con.execute("""UPDATE submissions SET version=?,status=?,score=?,complexity=?,private_pass=?,solved=?,checks=?
                                WHERE id=?""", (version, *values, row["id"]))
                    self._private_score(con, row["id"], version, outcome)
                    if remote:
                        con.execute("""
                            INSERT INTO jobs(id,submission_id,state,ready_at) VALUES(?,?,'queued',?)
                            ON CONFLICT(submission_id) DO UPDATE SET state='queued',attempts=0,lease=NULL,ready_at=excluded.ready_at
                        """, (_id("job"), row["id"], _now()))
                    _event(con, "round", f"Submission entered scoring round {version}.", pid, row["id"])
                    updated += 1
        return {"rescored_or_queued": updated}
