"""Compare recorded policy inputs with head-camera playback at the same pose."""

import argparse
import base64
import csv
import gzip
import json
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from env.look import View
from env.scene import layout
from env.sensor import capture
from env.sim import LOGS
from film import BONE, INK, MINT, camera, font
from policies.vision import estimate


def unpack(sensor):
    height, width, channels = sensor["shape"]

    def array(key, dtype):
        raw = zlib.decompress(base64.b64decode(sensor[key]))
        return np.frombuffer(raw, dtype=dtype)

    return {
        "rgb": array("rgb", "u1").reshape(height, width, channels),
        "depth_m": array("depth_m", "<f8").reshape(height, width),
        "focal": sensor["focal"],
        "rotation": np.array(sensor["rotation"]),
        "origin": np.array(sensor["origin"]),
    }


def check(seed):
    view = View(seed, 720, 1280)
    routes = []
    images = []
    results = []
    try:
        with gzip.open(LOGS / f"win-{seed}.jsonl.gz") as source:
            for row in map(json.loads, source):
                routes.extend(e for e in row["events"] if e["event"] == "route")
                if "sensor" not in row:
                    continue
                frame = unpack(row["sensor"])
                view.update(row["qpos"], row["damage"])
                replay = capture(view)
                index = len(results)
                rgb = frame["rgb"]
                results.append(
                    {
                        "seed": seed,
                        "leg": index + 1,
                        "seconds": row["t"],
                        "different_pixels": int(
                            np.any(rgb != replay["rgb"], axis=2).sum()
                        ),
                        "max_depth_error_m": float(
                            abs(frame["depth_m"] - replay["depth_m"]).max()
                        ),
                        "sky_fraction": round(
                            float((frame["depth_m"] == 120).mean()), 4
                        ),
                    }
                )
                images.append((frame, estimate(frame, index)))
                if seed == 0:
                    Image.fromarray(rgb).save(LOGS / f"input-{index + 1}.png")
                    camera(view, row, layout(seed)["paths"]).save(
                        LOGS / f"chase-{index + 1}.jpg", quality=96
                    )
        if len(results) != 5 or len(routes) != 5:
            raise ValueError(f"missing decision on seed {seed}")
        for (frame, reading), event, result in zip(
            images, routes, results, strict=True
        ):
            if event["t"] != result["seconds"] or reading != event["rgbd"]:
                raise ValueError(
                    f"recorded sample differs from policy estimate on seed {seed}"
                )
            result["lane"] = event["lane"]
    finally:
        view.close()
    return results


def gallery(results):
    image = Image.new("RGB", (1280, 5 * 405), INK)
    draw = ImageDraw.Draw(image)
    for r in results:
        i = r["leg"]
        y = (i - 1) * 405
        draw.text(
            (16, y + 10),
            f"LEG {i}   /   SEED 00   /   {r['seconds']:.2f} s     CHASE",
            font=font(19, True),
            fill=BONE,
        )
        draw.text(
            (656, y + 10),
            "RECORDED POLICY INPUT    /    G1 RGB-D",
            font=font(19, True),
            fill=MINT,
        )
        with (
            Image.open(LOGS / f"chase-{i}.jpg") as chase,
            Image.open(LOGS / f"input-{i}.png") as head,
        ):
            image.paste(chase.resize((640, 360)), (0, y + 43))
            image.paste(head, (640, y + 43))
    image.save(LOGS / "five-passes.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        groups = list(pool.map(check, range(16)))
    gallery(groups[0])
    rows = [row for group in groups for row in group]
    with Path("results/camera.csv").open("w", newline="") as out:
        table = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    print(
        len(rows),
        "decisions, different RGB pixels",
        sum(r["different_pixels"] for r in rows),
        "max depth difference in meters",
        max(r["max_depth_error_m"] for r in rows),
    )
