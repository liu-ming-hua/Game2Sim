"""Render a recorded run at 720p. No state is taken from a separate simulation."""

import argparse
import gzip
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import mujoco as mj
from PIL import Image, ImageDraw, ImageFont

from env.look import View
from env.scene import DOCK, layout
from env.sim import LOGS

FPS = 20
INK = "#10232b"
BONE = "#f1f5eb"
MINT = "#55e4c8"
GOLD = "#ffbf50"
CORAL = "#ff836b"
GREY = "#b2c6c7"


@lru_cache(None)
def font(size, mono=False):
    return ImageFont.truetype(
        "DejaVuSansMono.ttf" if mono else "DejaVuSans-Bold.ttf", size
    )


def camera(view, row, portals):
    x, y = row["qpos"][:2]
    c = mj.MjvCamera()
    c.lookat[:] = (x + 0.36, y, 0.72)
    c.distance = 3.48
    c.elevation = -11
    # Move alongside the stack while it passes each low bar.
    proximity = max(math.exp(-(((x - pos - 0.43) / 1.05) ** 2)) for pos, _ in portals)
    c.azimuth = 34 + 54 * max(proximity, min(1, max(0, (x - 24) / 1.5)))
    # Cut away the nearest cosmetic post for the external camera only.
    m = view.model
    post = (
        (m.geom_bodyid == 0)
        & (m.geom_contype == 0)
        & (abs(m.geom_pos[:, 1] + 1.945) < 0.01)
        & (abs(m.geom_pos[:, 0] - x) < 2.4)
    )
    m.geom_rgba[post, 3] = 0
    view.renderer.update_scene(view.data, camera=c)
    m.geom_rgba[post, 3] = 1
    return Image.fromarray(view.renderer.render())


def frame(main, eye, plan, seed, row, portals, speed, result, hit):
    draw = ImageDraw.Draw(main)

    def text(x, y, msg, size, color=BONE, mono=False):
        draw.text((x, y), msg, fill=color, font=font(size, mono), anchor="lm")

    draw.rounded_rectangle((22, 20, 442, 98), 9, fill=INK)
    text(38, 44, "RIDGE  /  05     G1 DELIVERY", 22)
    text(
        38,
        76,
        f"{plan.upper()}   SEED {seed:02d}   {row['t']:05.2f} s   {speed}x",
        17,
        MINT,
        True,
    )
    draw.rounded_rectangle((935, 18, 1259, 239), 8, fill=INK)
    main.paste(eye, (941, 24))
    text(954, 221, "G1   /   HEAD CAMERA", 15, MINT, True)
    draw.rectangle((0, 629, 1280, 720), fill=INK)
    distance = min(1, max(0, row["qpos"][0] / DOCK))
    draw.rectangle((0, 625, 1280, 629), fill="#47646c")
    draw.rectangle((0, 625, round(1280 * distance), 629), fill=MINT)
    for x, _ in portals:
        px = int(x / DOCK * 1280)
        draw.rectangle((px - 2, 621, px + 2, 633), fill=BONE)
    action = row["action"]
    if result:
        text(
            26,
            672,
            result.replace("_", " ").upper(),
            26,
            MINT if result == "order_complete" else CORAL,
        )
    elif hit:
        text(26, 672, "CARGO IMPACT", 26, CORAL)
    elif action.startswith("cross"):
        lane = int(action[-1])
        idx = next(
            (i for i, (x, _) in enumerate(portals) if row["qpos"][0] < x + 0.65), 3
        )
        text(
            26, 657, f"PASS  {idx + 1}    /    " + ["LEFT", "CENTER", "RIGHT"][lane], 22
        )
        heights = "    ".join(f"{value:.2f}" for value in portals[idx][1])
        text(26, 693, "GAPS (m)   " + heights, 16, GREY, True)
    else:
        text(26, 673, action.upper(), 24)
    text(474, 654, "CASES    /    BOTTOM TO TOP", 15, GREY, True)
    for i in range(5):
        color = CORAL if i in row["damaged"] else MINT
        draw.rounded_rectangle((474 + i * 56, 672, 522 + i * 56, 703), 4, fill=color)
        text(492 + i * 56, 688, str(i + 1), 16, INK)
    text(822, 657, "INTACT", 16, GREY, True)
    text(822, 689, f"{5 - len(row['damaged'])} / 5", 24)
    text(1034, 657, "DELIVERY SCORE", 16, GREY, True)
    text(1034, 689, f"{row['score']} / 5", 24, GOLD)
    return main


def render(plan, seed, seconds):
    name = f"{plan}-{seed}"
    with gzip.open(LOGS / (name + ".jsonl.gz")) as f:
        rows = [json.loads(line) for line in f]
    trace = Path(f"results/traces/{name}-0.jsonl")
    events = [e for row in rows for e in row["events"]]
    if events != [json.loads(line) for line in trace.read_text().splitlines()]:
        raise ValueError("recording does not match trial trace")
    out = LOGS / (name + ("-sample" if seconds else "") + ".mp4")
    portals = layout(seed)["portals"]
    view = View(seed, 720, 1280)
    inset = mj.Renderer(view.model, height=180, width=312, max_geom=3000)
    impacts = [e["t"] for e in events if e["event"] == "impact"]
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    try:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
            i = 0
            now = 0.0
            while True:
                while i + 1 < len(rows) and rows[i + 1]["t"] <= now:
                    i += 1
                row = rows[i]
                x = row["qpos"][0]
                speed = (
                    1
                    if x < 2.45
                    or x > 24
                    or any(-1.25 < x - p < 0.95 for p, _ in portals)
                    else 3
                )
                view.update(row["qpos"], row["damaged"])
                main = camera(view, row, portals)
                inset.update_scene(view.data, camera="eyes")
                eye = Image.fromarray(inset.render())
                result = events[-1]["event"] if i == len(rows) - 1 else ""
                img = frame(
                    main,
                    eye,
                    plan,
                    seed,
                    row,
                    portals,
                    speed,
                    result,
                    any(0 <= now - t < 1.5 for t in impacts),
                )
                writer.stdin.write(img.tobytes())
                if result:
                    for _ in range(FPS * 2):
                        writer.stdin.write(img.tobytes())
                    break
                now = round(now + speed / FPS, 4)
                if seconds and now >= seconds:
                    break
            writer.stdin.close()
            if writer.wait():
                raise RuntimeError("ffmpeg failed")
    finally:
        view.close()
        inset.close()
    print(out.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=["win", "lose", "shortcut"])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--seconds", type=int)
    args = parser.parse_args()
    render(args.plan, args.seed, args.seconds)
