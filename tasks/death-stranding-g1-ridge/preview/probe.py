"""Unscored five-case bridge probe using the existing gait and camera."""

import math
from pathlib import Path

import numpy as np
from PIL import Image

from env.porter import Walker
from env.scene import LANES, scene
from env.sensor import capture
from policies.plans import choose
from policies.vision import estimate

OUTPUT = Path("recordings/v6/study")


def probe():
    xml = scene(0)
    # Set the initial free base before Walker initializes the five rack ties.
    pelvis = xml.find(".//body[@name='pelvis']")
    xyz = pelvis.get("pos").split()
    xyz[0] = "20.45"
    pelvis.set("pos", " ".join(xyz))
    robot = Walker(xml, preloaded=True)
    d = robot.d
    for _ in range(30):
        robot.drive([0.0, 0.0, 0.0])
    from env.look import View

    view = View(0)
    try:
        view.update(d.qpos, [0] * 5)
        frame = capture(view)
    finally:
        view.close()
    scan = estimate(frame, 2)
    if scan is None:
        raise RuntimeError("Third crossing not visible")
    lane = choose(scan["board"], 1.55, False, scan)
    target = LANES[lane] + scan["center"]
    print(scan, lane)
    poses = []
    contacts = []
    for _ in range(750):
        x, y = d.qpos[:2]
        if d.qpos[2] < 0.51 or abs(y) > 1.87 or not d.eq_active.all():
            raise RuntimeError("Lost balance or load")
        poses.append(d.qpos.copy())
        contacts.append(d.ncon)
        if x > 27:
            break
        vy = np.clip(
            1.7
            * (np.interp(x + 0.56, [20.8, 20 + scan["crest"] - 1.75], [0, target]) - y),
            -0.62,
            0.62,
        )
        vx = 0.78 if abs(x - 20 - scan["crest"]) < 2 else 0.91
        yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
        c, s = math.cos(yaw), math.sin(yaw)
        robot.drive([vx * c + vy * s, vy * c - vx * s, np.clip(-2 * yaw, -0.5, 0.5)])
    else:
        raise RuntimeError("Did not reach far bank")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUTPUT / "probe.npz",
        qpos=poses,
        contacts=contacts,
        dt=0.02,
        seed=0,
        lane=lane,
        depth=frame["depth_m"],
    )
    Image.fromarray(frame["rgb"]).save(OUTPUT / "route-sensor.png")
    print(len(poses), "samples, final base position", d.qpos[:3])


if __name__ == "__main__":
    probe()
