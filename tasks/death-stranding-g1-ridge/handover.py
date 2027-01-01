"""Synchronized seed-zero comparisons for intake and the first delivery."""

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
    def __init__(self, plan, intake):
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
        if intake:
            self.stop = 4.9
            return
        self.hit = next(e for e in events if e["event"] == "landing")
        self.stop = next(e["t"] for e in events if e["event"] == "delivered")

    def frame(self, t):
        return self.rows[bisect_right(self.times, min(t, self.stop)) - 1]


def encoder(filename):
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
        str(LOGS / filename),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def render(intake):
    pair = Run("win", intake), Run("one_hand" if intake else "early_release", intake)
    title = "BIMANUAL PICKUP" if intake else "FIRST HANDOVER"
    rate = "0.5x" if intake else "1x"
    labels = (
        ("A    BOTH PALMS", "B    LEFT PALM ONLY")
        if intake
        else ("A    LOWER TO CONTACT", "B    RELEASE AT HEIGHT")
    )
    filename = "pickup-0.mp4" if intake else "handover-0.mp4"
    view = View(0, 512, 612)
    c = mj.MjvCamera()
    c.lookat[:] = (9.8, -0.42, 0.963)
    c.distance = 2.46
    c.azimuth = 19
    c.elevation = -12
    if intake:
        # Contact IDs refer to the undecorated model used to write the log.
        from xml.etree.ElementTree import tostring

        from env.scene import scene

        m = mj.MjModel.from_xml_string(tostring(scene(0), encoding="unicode"))
        c.lookat[:] = (0.264, 0, 0.88)
        c.distance = 1.02
        c.elevation = -6
        c.azimuth = 180
    try:
        with encoder(filename) as proc:
            for frame in range(225 if intake else 168):
                t = min(4.9, frame / 40) if intake else 22 + frame / 20
                image = Image.new("RGB", (1280, 720), INK)
                draw = ImageDraw.Draw(image)
                draw.text(
                    (28, 17),
                    f"RIDGE   V5     /     {title}",
                    font=font(24),
                    fill=BONE,
                )
                draw.text(
                    (931, 19),
                    f"SEED 00    {min(t, pair[0].stop):05.2f} s    {rate}",
                    font=font(19, True),
                    fill=GOLD,
                )
                for x, run, tag, color in zip(
                    (20, 648),
                    pair,
                    labels,
                    (MINT, CORAL),
                ):
                    row = run.frame(t)
                    view.update(row["qpos"], row["damage"])
                    if intake:
                        z = view.data.body("case4").xpos[2]
                        c.lookat[2] = max(0.32, 0.88 + 0.86 * (z - 0.872))
                        c.distance = 1.02 + 0.47 * abs(z - 0.872)
                        c.elevation = -6 - 21 * max(0, 0.88 - z)
                    view.renderer.update_scene(view.data, camera=c)
                    image.paste(Image.fromarray(view.renderer.render()), (x, 100))
                    draw.rectangle((x, 60, x + 612, 99), fill=color)
                    draw.text((x + 14, 68), tag, font=font(19), fill=INK)
                    status = (
                        "HELD AT RECEIPT" if t >= run.stop else row["action"].upper()
                    )
                    if intake:
                        status = row["action"].upper()
                        if t >= run.stop:
                            status = "ON HOIST" if row["ties"][4] else "MISSED LOAD"
                    draw.text((x + 397, 70), status, font=font(17, True), fill=INK)
                    if intake:
                        d = view.data
                        box = m.geom("box4").id
                        count = sum(
                            any(
                                {m.geom(side + "_hand_collision").id, box} == set(pair)
                                for pair in row["contacts"]
                            )
                            for side in ["left", "right"]
                        )
                        z = d.body("case4").xpos[2]
                        for dx, caption, value in [
                            (10, "CASE HEIGHT", f"{100 * z:.1f} cm"),
                            (323, "PALMS IN CONTACT", str(count)),
                        ]:
                            draw.text(
                                (x + dx, 631), caption, font=font(17, True), fill=GREY
                            )
                            draw.text((x + dx, 653), value, font=font(31), fill=color)
                        continue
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
    render(True)
    render(False)
