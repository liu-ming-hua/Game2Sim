"""Compare two seed-zero runs that differ only in the fourth clearance check."""

import gzip
import json
from bisect import bisect_right
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw

from env.look import View
from env.sim import LOGS
from film import BONE, CORAL, GOLD, GREY, INK, MINT, font
from handover import encoder


class Passage:
    def __init__(self, plan, trace):
        with gzip.open(LOGS / f"{plan}-0.jsonl.gz") as log:
            self.rows = [json.loads(line) for line in log]
        self.times = [row["t"] for row in self.rows]
        events = [e for row in self.rows for e in row["events"]]
        if events != [json.loads(s) for s in Path(trace).read_text().splitlines()]:
            raise ValueError(f"{plan} recording differs from trace")
        self.route = next(
            e for e in events if e["event"] == "route" and e["station"] == 3
        )
        self.contact = next(
            (
                e["t"]
                for e in events
                if e["event"] == "head_contact" and e["station"] == 3
            ),
            None,
        )
        self.verdict = events[-1]

    def panel(self, view, image, x, t, title, color):
        row = self.rows[bisect_right(self.times, t) - 1]
        view.update(row["qpos"], row["damage"])
        camera = mj.MjvCamera()
        camera.lookat[:] = (
            row["qpos"][0] + 0.12,
            row["qpos"][1],
            row["qpos"][2] + 0.23,
        )
        camera.azimuth = 64
        camera.elevation = -6
        camera.distance = 2.25
        # Cut away off-lane vanes and close decorative posts for this view.
        m = view.model
        adjacent = [
            m.body(f"flap3_{j}").id for j in range(3) if j != self.route["lane"]
        ]
        mask = np.isin(m.geom_bodyid, adjacent) | (
            (m.geom_bodyid == 0)
            & (m.geom_contype == 0)
            & (m.geom_pos[:, 1] < -1.9)
            & (abs(m.geom_pos[:, 0] - row["qpos"][0]) < 3)
        )
        alpha = m.geom_rgba[mask, 3]
        m.geom_rgba[mask, 3] = 0
        view.renderer.update_scene(view.data, camera=camera)
        m.geom_rgba[mask, 3] = alpha
        image.paste(Image.fromarray(view.renderer.render()), (x, 100))
        draw = ImageDraw.Draw(image)
        draw.rectangle((x, 60, x + 612, 99), fill=color)
        draw.text((x + 14, 68), title, font=font(19), fill=INK)
        lane = self.route["lane"]
        gap, grade = self.route["rgbd"]["board"][lane]
        name = ["LEFT", "CENTER", "RIGHT"][lane]
        draw.text(
            (x + 12, 628),
            f"{name}    RGB-D GAP {gap:.2f} m    GRADE {grade:.1f}%",
            font=font(18, True),
            fill=GREY,
        )
        status = "NO HEAD CONTACT"
        if self.contact and t >= self.contact:
            status = f"HEAD CONTACT AT {self.contact:.3f} s"
        draw.text(
            (x + 12, 659),
            status,
            font=font(20),
            fill=color if self.contact and t >= self.contact else BONE,
        )
        draw.text(
            (x + 430, 660),
            f"FINAL {self.verdict['score']}/5",
            font=font(19, True),
            fill=GOLD,
        )


def main():
    a = Passage("win", "results/traces/win-0-0.jsonl")
    b = Passage("ignore_fourth", "results/ignore_fourth-0.jsonl")
    if (
        a.route["t"] != b.route["t"]
        or a.route["rgbd"] != b.route["rgbd"]
        or b.contact is None
    ):
        raise ValueError(
            "expected the same initial observation and a recorded head contact"
        )
    view = View(0, 512, 612)
    try:
        with encoder("clearance-0.mp4") as proc:
            for i in range(240):
                t = round(b.contact + (i - 140) / 40, 4)
                image = Image.new("RGB", (1280, 720), INK)
                draw = ImageDraw.Draw(image)
                draw.text(
                    (28, 17),
                    "RIDGE   V5     /     LEG 04     /     HEADROOM",
                    font=font(24),
                    fill=BONE,
                )
                draw.text(
                    (905, 19),
                    f"SEED 00    {t:06.3f} s    0.5x",
                    font=font(19, True),
                    fill=GOLD,
                )
                a.panel(view, image, 20, t, "A    WIN    /    CHECK ALL OPENINGS", MINT)
                b.panel(
                    view, image, 648, t, "B    IGNORE CLEARANCE ON LEG 04 ONLY", CORAL
                )
                proc.stdin.write(image.tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("encoding failed")
    finally:
        view.close()


if __name__ == "__main__":
    main()
