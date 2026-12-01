"""Commit an approved specification to its own branch in the configured catalog."""

import hashlib
import re
from urllib.parse import quote

import httpx


class PublicationError(ValueError):
    pass


def _blob_sha(content):
    raw = content.encode()
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw, usedforsecurity=False).hexdigest()


def open_catalog_branch(repo, token, pid, spec, directory, *, transport=None):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+", repo or ""):
        raise PublicationError("Set UFG_CATALOG_REPO to the fixed owner/repository.")
    slug = spec.get("id")
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug):
        raise PublicationError("Provide a catalog slug using letters, numbers, hyphens or underscores.")
    domain = re.sub(r"[^a-z0-9]+", "-", str(spec.get("domain", "")).lower()).strip("-")
    if not domain or not re.fullmatch(r"proposal_[A-Za-z0-9_-]+", pid):
        raise PublicationError("Invalid catalog destination.")
    branch = f"intake/{pid}"
    prefix = f"problems/{domain}/{slug}/"
    # Read exactly the two reviewed documents. Sources, prepared rounds, state
    # and prediction inputs stay on the private disk.
    files = {prefix + name: (directory / name).read_text(encoding="utf-8")
             for name in ("problem.yaml", "statement.md")}
    url = f"https://github.com/{repo}/tree/{branch}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}
    with httpx.Client(base_url=f"https://api.github.com/repos/{repo}/", headers=headers, timeout=15,
                      trust_env=False, follow_redirects=False, transport=transport) as client:
        def verify_existing():
            ref = client.get("git/ref/heads/" + branch)
            if ref.status_code == 404:
                return False
            ref.raise_for_status()
            commit = ref.json()["object"]["sha"]
            for path, content in files.items():
                item = client.get("contents/" + path, params={"ref": commit})
                item.raise_for_status()
                if item.json()["sha"] != _blob_sha(content):
                    raise PublicationError("An existing intake branch differs from the reviewed content.")
            return True

        def fetch(method, path, **kwargs):
            res = client.request(method, path, **kwargs)
            res.raise_for_status()
            return res.json()

        try:
            if verify_existing():
                return url
            default = fetch("GET", "")["default_branch"]
            head = fetch("GET", "git/ref/heads/" + quote(default, safe="/"))["object"]["sha"]
            base = fetch("GET", "git/commits/" + head)["tree"]["sha"]
            entries = [{"path": path, "mode": "100644", "type": "blob", "content": content}
                       for path, content in files.items()]
            tree = fetch("POST", "git/trees", json={"base_tree": base, "tree": entries})["sha"]
            commit = fetch("POST", "git/commits", json={
                "message": f"Curate {slug} from {pid}", "parents": [head], "tree": tree})["sha"]
            created = client.post("git/refs", json={"ref": "refs/heads/" + branch, "sha": commit})
            if created.status_code == 422 and verify_existing():
                return url
            created.raise_for_status()
        except (httpx.HTTPError, KeyError) as exc:
            raise PublicationError("Catalog branch creation failed. Check repository access and retry approval.") from exc
    return url
