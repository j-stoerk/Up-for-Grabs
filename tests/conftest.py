import os
from pathlib import Path

# One split key for the whole session lets every catalog the tests build reuse the same
# splits and baseline fits instead of refitting them per module.
os.environ.setdefault("UFG_SPLIT_SEED", "ufg-test-suite")
# Baseline descriptions persist between runs, so repeat runs skip the slow model fits.
os.environ.setdefault("UFG_DESCRIBE_CACHE", str(Path(__file__).resolve().parents[1] / ".pytest_cache" / "ufg-describe"))


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: exhaustive checks over the whole catalog; CI runs them, local runs skip them")
