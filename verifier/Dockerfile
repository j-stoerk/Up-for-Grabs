FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
    bubblewrap ca-certificates curl git zstd util-linux gcc libc6-dev libgmp10 libuv1 \
    && rm -rf /var/lib/apt/lists/*
ARG LEAN_VERSION=4.35.0
RUN curl -fsSL --retry 4 "https://github.com/leanprover/lean4/releases/download/v${LEAN_VERSION}/lean-${LEAN_VERSION}-linux.tar.zst" -o /tmp/lean.zst \
    && echo '7289597a44543246c9227b8cae501767e095ce17f6d448b95fc4a8dc97268f6d  /tmp/lean.zst' | sha256sum -c - \
    && mkdir /opt/lean && tar --zstd -xf /tmp/lean.zst --strip-components=1 -C /opt/lean && rm /tmp/lean.zst
ENV PATH="/opt/lean/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1
WORKDIR /opt/challenges
COPY verifier/challenges/ ./
# Mathlib's post-update hook already downloads its build cache. `cache get` takes no file
# arguments here: in a downstream project it resolves them against this project, not Mathlib.
# Every frozen statement and its negation must compile, so a broken statement fails the build.
# The comparator resolves these root-owned packages with git as the checker user, inside a
# sandbox that hides home directories, so the exception goes in the system git config.
# The checker user reads the prebuilt cache but can never write it.
RUN lake update && lake exe cache get \
    && for f in *.lean; do cp "$f" Challenge.lean && lake build Challenge || exit 1; done \
    && for d in /opt/challenges/.lake/packages/*; do git config --system --add safe.directory "$d"; done \
    && chmod -R a+rX,go-w /opt/challenges
WORKDIR /app
RUN pip install --no-cache-dir wasmtime==39.0.0 starlette==1.10.0 uvicorn==0.55.0 \
    && useradd --create-home --uid 10001 checker \
    && mkdir -p /run/user/10001 && chown checker /run/user/10001
# The comparator's bwrap sandbox mounts / read-only and covers /run/user, so it must already exist.
COPY verifier/ verifier/
USER checker
CMD ["python", "-m", "uvicorn", "verifier.server:app", "--host", "0.0.0.0", "--port", "10000", "--no-access-log"]
