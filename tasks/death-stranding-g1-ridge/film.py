"""Render a recorded run at 720p. No state is taken from a separate simulation."""

import argparse
import base64
import gzip
import json
import math
import subprocess
import zlib
from functools import lru_cache
from pathlib import Path

import mujoco as mj
from PIL import Image, ImageDraw, ImageFont

from env.look import View
from env.scene import DOCK, STOPS, layout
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


def camera(view, row, portals, side=False):
    x, y = row["qpos"][:2]
    c = mj.MjvCamera()
    near = min(abs(x - stop) for stop in STOPS)
    station = math.exp(-((near / 1.7) ** 2))
    c.lookat[:] = (
        x + 0.4 - 0.52 * station,
        y - 0.35 * station,
        0.76 + 0.75 * (row["qpos"][2] - 0.78),
    )
    c.distance = 3.72 - 0.52 * station
    c.elevation = -15 - 9 * station - 19 * math.exp(-(((x - 25) / 1.85) ** 2))
    # Move alongside the stack while it passes each low bar.
    # Stay abreast until the camera itself clears the overhead structure.
    proximity = max(
        math.exp(-((max(pos - 0.1 - x, x - pos - 1.88, 0) / 1.17) ** 2))
        for pos, _ in portals
    )
    c.azimuth = 29 + 59 * proximity - 8 * station
    if row["action"] in ("start", "lift", "scoop", "stow"):
        pullback = min(1, max(0, (row["t"] - 3.55) / 2.0))
        c.lookat[:] = (0.135, 0, 0.927 + 0.063 * pullback)
        c.azimuth = 134 - 45 * pullback
        c.elevation = -13 + 3 * pullback
        c.distance = 1.71 + 1.16 * pullback
    elif side:
        c.azimuth = -68
        c.elevation = -26
        c.distance = 4.4
    # Cut away the nearest cosmetic post for the external camera only.
    m = view.model
    post = (
        (m.geom_bodyid == 0)
        & (m.geom_contype == 0)
        & (
            (abs((abs(m.geom_pos[:, 1]) if side else -m.geom_pos[:, 1]) - 1.945) < 0.01)
            | (abs(m.geom_pos[:, 1] + 2.56) < 0.01)
        )
        & (abs(m.geom_pos[:, 0] - x) < 2.4)
    )
    if side:
        # Cut away the cosmetic bank when the walker tumbles off the span.
        post |= (m.geom_bodyid == 0) & (m.geom_contype == 0) & (m.geom_size[:, 1] > 30)
    m.geom_rgba[post, 3] = 0
    view.renderer.update_scene(view.data, camera=c)
    m.geom_rgba[post, 3] = 1
    return Image.fromarray(view.renderer.render())


def frame(main, eye, plan, seed, row, portals, speed, result, hit):
    draw = ImageDraw.Draw(main)

    def text(x, y, msg, size, color=BONE, mono=False):
        draw.text((x, y), msg, fill=color, font=font(size, mono), anchor="lm")

    draw.rounded_rectangle((22, 20, 466, 98), 9, fill=INK)
    text(38, 44, "RIDGE  V5    /    G1 RELAY", 22)
    text(
        38,
        76,
        f"{plan.upper()}   SEED {seed:02d}   {row['t']:05.2f} s   {speed}x",
        17,
        MINT,
        True,
    )
    zones = ["BASE CAMP", "SHALE CUT", "RIVER SPAN", "LOW PASS", "SUMMIT POST"]
    stop = min(4, row["station"] - int(row["action"] == "retract"))
    draw.rounded_rectangle((22, 106, 305, 145), 6, fill=INK)
    text(38, 126, f"0{stop + 1}  /  {zones[stop]}", 17, GOLD, True)
    draw.rounded_rectangle((935, 18, 1259, 239), 8, fill=INK)
    main.paste(eye, (941, 24))
    scan = row.get("scan")
    text(
        954,
        221,
        "RGB-D   /   ROUTE SAMPLE" if scan else "G1   /   HEAD CAMERA",
        15,
        MINT,
        True,
    )
    if scan:
        draw.rounded_rectangle((935, 247, 1259, 371), 7, fill=INK)
        text(951, 267, "ROUTE     GAP     GRADE", 16, GREY, True)
        for j, (gap, grade) in enumerate(scan["rgbd"]["board"]):
            name = ["LEFT", "CENTER", "RIGHT"][j]
            label = f"{gap:.2f} m" if gap < 9 else "OPEN"
            text(
                951,
                293 + j * 27,
                f"{name:8} {label:8} {grade:4.1f}%",
                17,
                GOLD if scan["lane"] == j else BONE,
                True,
            )
    if row["action"] in ("transfer", "lower", "settle", "retract"):
        draw.rounded_rectangle((935, 247, 1259, 290), 7, fill=INK)
        tilt = math.degrees(math.hypot(*row["rack_rad"]))
        text(951, 268, f"RACK TILT   {tilt:4.1f} deg", 16, GOLD, True)
    draw.rectangle((0, 629, 1280, 720), fill=INK)
    distance = min(1, max(0, row["qpos"][0] / DOCK))
    draw.rectangle((0, 625, 1280, 629), fill="#47646c")
    draw.rectangle((0, 625, round(1280 * distance), 629), fill=MINT)
    for x, _ in portals:
        px = int(x / DOCK * 1280)
        draw.rectangle((px - 2, 621, px + 2, 633), fill=BONE)
    action = row["action"]
    i = stop
    x = row["qpos"][0]
    if result:
        text(
            28,
            655,
            result.replace("_", " ").upper(),
            24,
            MINT if result == "order_complete" else CORAL,
        )
    elif hit:
        text(28, 655, hit, 24, CORAL)
    elif action in ("start", "scoop", "lift", "stow"):
        label = {
            "start": "DISPATCH",
            "scoop": "REACH UNDER CASE",
            "lift": "TWO-PALM LIFT" if plan != "one_hand" else "ONE-PALM ATTEMPT",
            "stow": "HOIST TO RACK",
        }
        text(28, 655, label[action], 22)
    elif action == "retract":
        text(28, 655, "RACK  /  RETRACT", 22)
    elif action.startswith("cross"):
        lane = int(action[-1])
        text(
            28, 655, f"RIDGE  {i + 1}    /    " + ["LEFT", "CENTER", "RIGHT"][lane], 22
        )
    else:
        text(28, 655, f"STOP  {i + 1}    /    " + action.upper(), 22)
    text(28, 691, f"{max(0, x):04.1f} m   {row['mass']:.2f} kg ON RACK", 17, GREY, True)
    text(441, 653, "DAMAGE   /   TOP TO BOTTOM", 15, GREY, True)
    for k, pct in enumerate(reversed(row["damage"])):
        color = CORAL if pct > 10 else MINT
        draw.rounded_rectangle((440 + k * 70, 672, 505 + k * 70, 703), 4, fill=color)
        text(448 + k * 70, 688, f"{pct:4.1f}%" if pct < 100 else "100%", 15, INK, True)
    text(844, 655, "DELIVERED", 16, GREY, True)
    text(844, 690, f"{row['station']} / 5", 24)
    text(1041, 655, "ACCEPTED", 16, GREY, True)
    text(1041, 690, f"{row['score']} / 5", 24, GOLD)
    return main


def render(plan, seed, seconds):
    name = f"{plan}-{seed}"
    with gzip.open(LOGS / (name + ".jsonl.gz")) as f:
        rows = [json.loads(line) for line in f]
    trace = Path(f"results/traces/{name}-0.jsonl")
    if plan in ("highest", "early_release", "one_hand"):
        trace = Path(f"results/{plan}-{seed}.jsonl")
    events = [e for row in rows for e in row["events"]]
    if events != [json.loads(line) for line in trace.read_text().splitlines()]:
        raise ValueError("recording does not match trial trace")
    out = LOGS / (name + ("-sample" if seconds else "") + ".mp4")
    plan_data = layout(seed)
    portals = plan_data["paths"]
    for sample in rows:
        sample["mass"] = sum(
            m for m, on in zip(plan_data["masses"], sample["ties"]) if on
        )
    shots = [r for r in rows if "sensor" in r]
    routes = [e for e in events if e["event"] == "route"]
    samples = []
    for r, e in zip(shots, routes, strict=True):
        assert r["t"] == e["t"]
        rgb = zlib.decompress(base64.b64decode(r["sensor"]["rgb"]))
        samples.append((e, Image.frombytes("RGB", (320, 180), rgb).resize((312, 180))))
    view = View(seed, 720, 1280)
    inset = mj.Renderer(view.model, height=180, width=312, max_geom=3000)
    impacts = [
        (e["t"], "HEAD CONTACT" if e["event"] == "head_contact" else "CARGO IMPACT")
        for e in events
        if e["event"] in ("impact", "head_contact")
        or (e["event"] == "landing" and e["speed_m_s"] > 0.5)
    ]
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
                    if plan == "highest"
                    or x < 2.45
                    or any(-1.8 < x - stop < 0.52 for stop in STOPS)
                    or any(-1.95 < x - p < 1.1 for p, _ in portals)
                    else 3
                )
                view.update(row["qpos"], row["damage"])
                main = camera(view, row, portals, plan == "highest")
                inset.update_scene(view.data, camera="eyes")
                eye = Image.fromarray(inset.render())
                for event, photo in samples:
                    if 0 <= row["t"] - event["t"] < 4.5:
                        eye = photo
                        row["scan"] = event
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
                    next(
                        (label for t, label in reversed(impacts) if 0 <= now - t < 1.5),
                        "",
                    ),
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
    parser.add_argument(
        "plan",
        choices=["win", "lose", "shortcut", "highest", "early_release", "one_hand"],
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--seconds", type=int)
    args = parser.parse_args()
    render(args.plan, args.seed, args.seconds)
