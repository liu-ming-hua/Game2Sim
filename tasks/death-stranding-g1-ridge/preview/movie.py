"""Render 8.24 seconds of the bridge probe at normal speed without interpolation."""

import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path("recordings/v6/study")
STEPS = range(126, 537, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--threads", type=int, default=12)
    parser.add_argument(
        "--encode-only", action="store_true", help="Reuse all rendered frames"
    )
    args = parser.parse_args()
    if not 1 <= args.jobs <= len(STEPS):
        parser.error("invalid job count")

    def render(part):
        shots = [f"move-{n}" for n in STEPS[part :: args.jobs]]
        subprocess.run(
            [
                sys.executable,
                "-m",
                "preview.render",
                "--width",
                "1280",
                "--samples",
                "5",
                "--threads",
                str(args.threads),
                *shots,
            ],
            check=True,
        )

    if not args.encode_only:
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(render, range(args.jobs)))
    temp = OUT / "bridge-probe.partial.mp4"
    # Filenames are simulation ticks. Feed frames in simulation order.
    with subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            "25",
            "-c:v",
            "png",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(temp),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        for n in STEPS:
            proc.stdin.write((OUT / "frames" / f"probe-move-{n}.png").read_bytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
    temp.replace(OUT / "bridge-probe.mp4")


if __name__ == "__main__":
    main()
