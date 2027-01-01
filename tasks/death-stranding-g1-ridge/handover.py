"""Synchronized seed-zero close-up of the first handover with two latch timings."""

import gzip
import json
import subprocess
from bisect import bisect_right

import mujoco as mj
from PIL import Image, ImageDraw

from env.look import View
from env.sim import LOGS
from film import BONE, CORAL, GOLD, GREY, INK, MINT, font


class Run:
    def __init__(self, plan):
        with gzip.open(LOGS / f"{plan}-0.jsonl.gz") as log:
            rows = []
            for line in log:
                row = json.loads(line)
                if row["t"] > 32.0:
                    break
                rows.append(row)
        self.rows = rows
        self.times = [row["t"] for row in rows]
        events = [event for row in rows for event in row["events"]]
        self.hit = next(e for e in events if e["event"] == "landing")
        self.stop = next(e["t"] for e in events if e["event"] == "delivered")

    def frame(self, t):
        return self.rows[bisect_right(self.times, min(t, self.stop)) - 1]


def render():
    pair = Run("win"), Run("early_release")
    view = View(0, 512, 612)
    c = mj.MjvCamera()
    c.lookat[:] = (9.8, -0.42, 0.963)
    c.distance = 2.46
    c.azimuth = 19
    c.elevation = -12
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
        "20",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(LOGS / "handover-0.mp4"),
    ]
    try:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for frame in range(168):
                t = 22 + frame / 20
                image = Image.new("RGB", (1280, 720), INK)
                draw = ImageDraw.Draw(image)
                draw.text(
                    (28, 17),
                    "RIDGE   V4     /     FIRST HANDOVER",
                    font=font(24),
                    fill=BONE,
                )
                draw.text(
                    (931, 19),
                    f"SEED 00    {min(t, pair[0].stop):05.2f} s    1x",
                    font=font(19, True),
                    fill=GOLD,
                )
                for x, run, title, color in zip(
                    (20, 648),
                    pair,
                    ("A    LOWER TO CONTACT", "B    RELEASE AT HEIGHT"),
                    (MINT, CORAL),
                ):
                    row = run.frame(t)
                    view.update(row["qpos"], row["damage"])
                    view.renderer.update_scene(view.data, camera=c)
                    image.paste(Image.fromarray(view.renderer.render()), (x, 100))
                    draw.rectangle((x, 60, x + 612, 99), fill=color)
                    draw.text((x + 14, 68), title, font=font(19), fill=INK)
                    status = (
                        "HELD AT RECEIPT" if t >= run.stop else row["action"].upper()
                    )
                    draw.text((x + 397, 70), status, font=font(17, True), fill=INK)
                    draw.text(
                        (x + 9, 631), "CONTACT SPEED", font=font(17, True), fill=GREY
                    )
                    draw.text(
                        (x + 343, 631), "CASE DAMAGE", font=font(17, True), fill=GREY
                    )
                    speed = (
                        f"{run.hit['speed_m_s']:.3f} m/s" if t >= run.hit["t"] else "—"
                    )
                    draw.text((x + 9, 653), speed, font=font(31), fill=BONE)
                    draw.text(
                        (x + 343, 653),
                        f"{row['damage'][4]:.2f}%",
                        font=font(31),
                        fill=color,
                    )
                proc.stdin.write(image.tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("encoding failed")
    finally:
        view.close()


if __name__ == "__main__":
    render()
