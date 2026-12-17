"""Initialize the pinned Nightshade source and apply the consolidated integration patch."""
from pathlib import Path
import argparse
import subprocess

ROOT = Path(__file__).resolve().parents[1]
NIGHTSHADE_REVISION = "630c74c973f1f1e047123f2fb3090be5a26ba6b9"


def prepare(verify_only=False):
    checkout = ROOT / "upstream/nightshade"
    if not (checkout / "Cargo.toml").is_file():
        if verify_only:
            raise SystemExit("Nightshade source is not initialized")
        subprocess.run(
            ["git", "submodule", "update", "--init", "--depth", "1", "--", "upstream/nightshade"],
            cwd=ROOT, check=True,
        )
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    if revision != NIGHTSHADE_REVISION:
        raise SystemExit(f"Wrong Nightshade revision: {revision}")
    patch = ROOT / "patches/nightshade/combined.patch"
    check = subprocess.run(["git", "apply", "--check", str(patch)], cwd=checkout, capture_output=True)
    if check.returncode == 0:
        if verify_only:
            raise SystemExit("Nightshade integration patch has not been applied")
        subprocess.run(["git", "apply", str(patch)], cwd=checkout, check=True)
    else:
        reverse = subprocess.run(
            ["git", "apply", "--reverse", "--check", str(patch)], cwd=checkout, capture_output=True,
        )
        if reverse.returncode:
            raise SystemExit("Nightshade integration patch conflicts with local source changes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    prepare(parser.parse_args().verify_only)
