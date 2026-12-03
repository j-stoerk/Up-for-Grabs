"""Browser identity and OIDC. Provider credentials and tokens stay on the server."""

import os
import re
import secrets
from pathlib import Path

from authlib.integrations.starlette_client import OAuth
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware


PROVIDERS = {"google": "Google", "github": "GitHub", "orcid": "ORCID"}
SETTINGS = {
    "google": {
        "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
        "client_kwargs": {"scope": "openid profile"},
    },
    "github": {
        "authorize_url": "https://github.com/login/oauth/authorize",
        "access_token_url": "https://github.com/login/oauth/access_token",
        "api_base_url": "https://api.github.com/",
        "client_kwargs": {"scope": "read:user"},
    },
    "orcid": {
        "authorize_url": "https://orcid.org/oauth/authorize",
        "access_token_url": "https://orcid.org/oauth/token",
        "client_kwargs": {"scope": "/authenticate"},
    },
}


def clients():
    registry = OAuth()
    enabled = []
    for name in PROVIDERS:
        prefix = "UFG_" + name.upper() + "_CLIENT_"
        client_id = os.getenv(prefix + "ID")
        secret = os.getenv(prefix + "SECRET")
        if client_id and secret:
            registry.register(name, client_id=client_id, client_secret=secret, **SETTINGS[name])
            enabled.append(name)
    return registry, enabled


class PublicCompression:
    def __init__(self, app):
        self.app = app
        self.compressed = GZipMiddleware(app, minimum_size=650)

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        public = path in {"/", "/tour", "/feed", "/leaderboard/rows"} or path.startswith(
            ("/families/", "/p/", "/u/", "/s/", "/static/")
        )
        # A Playground GET carries no secret but its CSRF token, which every response masks afresh.
        # A POST can show a claim link, so it stays uncompressed.
        public = public or (path == "/playground" and scope.get("method") == "GET")
        app = self.compressed if public and not path.endswith((".woff2", ".png")) else self.app
        await app(scope, receive, send)


def web_middleware(core):
    key = os.getenv("UFG_SESSION_SECRET")
    if not key:
        path = Path(core.data_dir) / "browser-session.key"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            tmp = path.with_suffix("." + secrets.token_hex(8))
            with open(os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
                f.write(secrets.token_urlsafe(48))
            try:
                if os.name == "nt":
                    os.rename(tmp, path)
                else:
                    os.link(tmp, path)
            except FileExistsError:
                pass
            finally:
                tmp.unlink(missing_ok=True)
        key = path.read_text().strip()
        if not key:
            raise RuntimeError("Empty browser session key")
    return [Middleware(PublicCompression), Middleware(SessionMiddleware, secret_key=key, session_cookie="ufg_browser",
                       same_site="lax", https_only=core.base_url.startswith("https://"),
                       max_age=30 * 86400)]


def return_path(value):
    if value in {"/", "/account", "/admin", "/contribute", "/playground"}:
        return value
    if re.fullmatch(r"/claim/[A-Za-z0-9_-]{1,256}", value or ""):
        return value
    return "/account"


async def verified_account(client, provider, request):
    token = await client.authorize_access_token(request)
    if provider == "google":
        # Authlib validates the OIDC ID token and nonce during token exchange.
        info = token["userinfo"]
        return str(info["sub"]), info.get("name") or "Google researcher"
    if provider == "github":
        response = await client.get("user", token=token)
        response.raise_for_status()
        info = response.json()
        return str(info["id"]), info.get("name") or info["login"]
    return str(token["orcid"]), token.get("name") or str(token["orcid"])
