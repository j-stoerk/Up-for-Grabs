"""Use the same upstream account IDs on the web and in MCP connectors."""

import os


def connector_auth(provider, base_url, data_dir):
    from fastmcp.server.auth.providers.github import GitHubProvider
    from fastmcp.server.auth.providers.google import GoogleProvider
    from key_value.aio.stores.disk import DiskStore
    from key_value.aio.wrappers.encryption import FernetEncryptionWrapper
    from cryptography.fernet import Fernet
    import base64
    import hashlib

    classes = {"github": GitHubProvider, "google": GoogleProvider}
    if provider not in classes:
        raise ValueError("UFG_MCP_PROVIDER must be google or github.")
    prefix = f"UFG_{provider.upper()}_CLIENT_"
    secret = os.environ[prefix + "SECRET"]
    key = hashlib.sha256(("ufg/oauth/store/" + secret).encode()).digest()
    store = FernetEncryptionWrapper(
        key_value=DiskStore(directory=data_dir / "oauth" / provider),
        fernet=Fernet(base64.urlsafe_b64encode(key)),
    )
    return classes[provider](
        client_id=os.environ[prefix + "ID"], client_secret=secret,
        base_url=base_url, redirect_path="/connector/callback", client_storage=store,
    )
