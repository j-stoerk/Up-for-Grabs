"""Nightly encrypted hidden-round snapshots beside the Litestream replica."""

import argparse
import asyncio
import base64
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import tarfile
import tempfile

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def _cipher():
    key = base64.urlsafe_b64decode(os.environ["UFG_BACKUP_KEY"])
    if len(key) != 32:
        raise ValueError("UFG_BACKUP_KEY must encode 32 bytes.")
    return algorithms.AES(key)


def _copy(source, dest, transform, size):
    while size > 0:
        block = source.read(min(size, 1024 * 1024))
        if not block:
            raise ValueError("Truncated snapshot")
        dest.write(transform.update(block))
        size -= len(block)
    dest.write(transform.finalize())


def snapshot(state, output):
    with tempfile.TemporaryFile(dir=state) as archive:
        with tarfile.open(fileobj=archive, mode="w:gz") as tar:
            for name in ("hidden", "split.key", "intake"):
                if (state / name).exists():
                    tar.add(state / name, arcname=name)
        size = archive.tell()
        archive.seek(0)
        nonce = os.urandom(12)
        encryptor = Cipher(_cipher(), modes.GCM(nonce)).encryptor()
        with output.open("wb") as target:
            target.write(nonce)
            _copy(archive, target, encryptor, size)
            target.write(encryptor.tag)


def restore(source, dest):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Restore into an empty directory.")
    dest.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as encrypted, tempfile.TemporaryFile(dir=dest.parent) as archive:
        nonce = encrypted.read(12)
        encrypted.seek(-16, 2)
        tag = encrypted.read(16)
        encrypted.seek(12)
        decoder = Cipher(_cipher(), modes.GCM(nonce, tag)).decryptor()
        _copy(encrypted, archive, decoder, source.stat().st_size - 28)
        archive.seek(0)
        with tarfile.open(fileobj=archive, mode="r:gz") as tar:
            tar.extractall(dest, filter="data")


def upload(state, day):
    import boto3
    with tempfile.TemporaryDirectory(dir=state) as folder:
        output = Path(folder) / "snapshot.aes"
        snapshot(state, output)
        client = boto3.client("s3", endpoint_url=os.environ.get("UFG_S3_ENDPOINT") or None)
        client.upload_file(str(output), os.environ["UFG_BACKUP_BUCKET"], f"hidden/{day}.tar.gz.aes")
    (state / "backup-day").write_text(day, encoding="ascii")


async def nightly(state):
    if not os.environ.get("UFG_BACKUP_BUCKET"):
        return
    mark = state / "backup-day"
    while True:
        day = datetime.now(timezone.utc).date().isoformat()
        try:
            if not mark.exists() or mark.read_text(encoding="ascii") != day:
                await asyncio.to_thread(upload, state, day)
        except Exception:
            logging.getLogger(__name__).exception("Hidden-round backup failed")
        await asyncio.sleep(3600)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Restore a downloaded, encrypted hidden-round snapshot.")
    cli.add_argument("snapshot", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    restore(args.snapshot, args.destination)
