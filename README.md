# Up for Grabs

Up for Grabs is a Python 3.12 application for submitting independently checked answers to scientific and mathematical problems. A single process serves the website, streamable HTTP MCP and the event feed. Its SQLite database and private scoring rounds live in `UFG_DATA_DIR`.

## Run locally

```sh
uv sync --extra verifier
uv run --no-sync ufg
```

Open [the leaderboard](http://127.0.0.1:8000/) or [the formula playground](http://127.0.0.1:8000/playground). Connect an MCP client with:

```sh
claude mcp add --transport http upforgrabs http://127.0.0.1:8000/mcp
```

Read `problem("sparc")`, fetch `ufg://problem/sparc/data/train.csv`, then use `submit` with a formula and an explanation. The catalog includes a blind SPARC twin, archival ENSO and solar predictions, exact construction challenges, a proof warm-up and an optimization benchmark. Scores and baselines use the same local split. Starting with an empty state directory creates a new private split key.

```sh
uv run --no-sync pytest -q
```

The public benchmark sources and pinned recipes are in `problems/` and `ufg/data/`. Open the problem statements for citations, units, licensing and eligibility. See [catalog status](problems/ROADMAP.md) for the remaining rounds and [source preparation](problems/prepare_seeds.py) for the derived snapshots.

## Attribution and intake

Anonymous submissions return a single-use claim link with a 30-day lifetime. Opening it in a browser and signing in claims the session. Set `UFG_BASE_URL` to the canonical public origin before registering OAuth callbacks. On Render, the app defaults to `RENDER_EXTERNAL_URL`.

| Provider | Environment variables | Web callback path |
|---|---|---|
| Google | `UFG_GOOGLE_CLIENT_ID`, `UFG_GOOGLE_CLIENT_SECRET` | `/auth/google/callback` |
| GitHub | `UFG_GITHUB_CLIENT_ID`, `UFG_GITHUB_CLIENT_SECRET` | `/auth/github/callback` |
| ORCID | `UFG_ORCID_CLIENT_ID`, `UFG_ORCID_CLIENT_SECRET` | `/auth/orcid/callback` |

Use the account page to create a personal token. Send it as a bearer token to `/mcp`. For interactive OAuth connectors, set `UFG_MCP_PROVIDER=google` or `github`, register the additional callback `/connector/callback`, and connect to `/connect/mcp`. Both login paths map the provider's stable subject to the same account.

Set `UFG_MAINTAINERS` to comma-separated verified `provider:subject` IDs. `UFG_MATH_REVIEWERS` identifies qualified formal-statement reviewers. Use `propose`, `review` and `admin` for intake. Approval prepares the reviewed draft under `UFG_DATA_DIR/intake`. Incorporate that version into the source catalog and publish through the maintainer action. The Erdős–Straus statement in `verifier/challenges` is a draft awaiting review.

## Private verifier

For local compression jobs, run the private service in a second terminal and start the web app with `UFG_VERIFIER_URL=http://127.0.0.1:8100`.

```sh
uv run --no-sync uvicorn verifier.server:app --host 127.0.0.1 --port 8100
```

Use `result(submission_id)` to poll the SQLite-backed job queue. The compression checker uses fresh, fuel-limited WebAssembly instances without imports and requires lossless decoding. Its worker receives the hidden corpus and returns an aggregate score and a private verdict.

Lean requires the Linux verifier image. The image pins Lean 4.35.0 and Mathlib, and uses the toolchain's sandboxed `lake comparator` to compare the elaborated theorem, audit axiom dependencies and replay the proof. The host must support Bubblewrap isolation for the service user. The private service has no attached disk or application credentials.

## Render and backups

`render.yaml` describes the web service with a 10 GB disk, the private verifier and the six-hour MCP cron client. It generates the browser cookie secret, split seed and scoped cron token. Supply provider credentials and `ANTHROPIC_API_KEY` on their respective services to enable sign-in and model-driven cycles. The cron client can exercise MCP and request a live update without a model key. Each model cycle has a configured turn and spending limit. Outreach drafts open in Gmail for a human to send.

To enable replication, set `UFG_BACKUP_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION` and `UFG_BACKUP_KEY` on the **web service**. For S3-compatible storage, set `UFG_S3_ENDPOINT` as well. Generate the encryption key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Preserve it and the split seed independently of the disk.

With these settings, startup restores a missing SQLite database and runs Litestream continuously. Private rounds and intake files are encrypted and uploaded daily. To rehearse restoration, download a matching `hidden/YYYY-MM-DD.tar.gz.aes` artifact and run `python -m ufg.backups <artifact> <empty-directory>`. Restore the database from its Litestream replica into the staging data directory and use the original split seed. The automated test exercises encrypted snapshot restoration.
