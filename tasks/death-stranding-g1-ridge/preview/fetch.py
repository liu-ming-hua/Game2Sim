"""Verify the optional Poly Haven maps used by the bridge preview."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

FILES = Path(__file__).with_name("SHA256SUMS")
OUT = Path("downloads/v5")
BASE = "https://dl.polyhaven.org/file/ph-assets/"


def url(name):
    if name.endswith(".hdr"):
        return BASE + "HDRIs/hdr/2k/" + name
    asset = name.rsplit("_", 2)[0]
    return BASE + "Textures/jpg/2k/" + asset + "/" + name


def fetch(line):
    digest, name = line.split()
    if Path(name).name != name:
        raise ValueError("Unexpected texture path")
    local = OUT / name
    if local.exists() and hashlib.sha256(local.read_bytes()).hexdigest() == digest:
        return
    request = Request(url(name), headers={"User-Agent": "Game2Sim-ridge-preview/1.0"})
    with urlopen(request, timeout=90) as response:
        contents = response.read()
    if hashlib.sha256(contents).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {name}")
    local.write_bytes(contents)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    items = FILES.read_text().splitlines()
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, items))
    print(f"Verified {len(items)} Poly Haven files.")
