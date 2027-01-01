"""Fetch the public robot assets and a pinned velocity controller."""

import hashlib
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "downloads"
MODEL = ROOT / "g1.xml"
WHEEL = ROOT / "mjlab-1.6.2-py3-none-any.whl"
SHA256 = "90782574a093d928ec3716188957cfaa43bc222820207caeb9a831a5947c2bba"
FOLDER = "mjlab/asset_zoo/robots/unitree_g1/xmls/"


POLICY = ROOT / "policy.onnx"
REV = "5f79b5520040d193b3e8471188cc8e54ccd64942"
WEIGHTS = "2ee446c8d7fb718d9479db0f82fe5659d382158d347fdacd5ffc35831e1d642c"


def fetch():
    ROOT.mkdir(exist_ok=True)
    if not WHEEL.exists():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--no-deps",
                "--only-binary=:all:",
                "-d",
                str(ROOT),
                "mjlab==1.6.2",
            ],
            check=True,
        )
    if hashlib.sha256(WHEEL.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected mjlab wheel digest")
    with ZipFile(WHEEL) as archive:
        for name in archive.namelist():
            if name.startswith(FOLDER) and name.endswith((".xml", ".STL")):
                dest = ROOT / name[len(FOLDER) :]
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(archive.read(name))
    if not POLICY.exists():
        url = f"https://huggingface.co/kramp/unitree-g1-29dof-velocity-mjlab/resolve/{REV}/exported/policy.onnx"
        with urlopen(url, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != WEIGHTS:
            raise ValueError("Bad download")
        POLICY.write_bytes(data)
    if hashlib.sha256(POLICY.read_bytes()).hexdigest() != WEIGHTS:
        raise ValueError("Unexpected controller digest")
    print("G1 ready")


if __name__ == "__main__":
    fetch()
