"""V4 reference pictures of the full-load probe with the same framing as V5."""

from math import atan, atan2, degrees
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from env.look import View


def reference():
    out = Path("recordings/v5")
    pose = np.load(out / "probe.npz")["qpos"][195]
    view = View(0, 720, 1280)
    try:
        view.update(pose, [0.0] * 5)
        Image.fromarray(view.eyes()).save(out / "reference-eyes-195.png")
        c = mj.MjvCamera()
        c.lookat[:] = (pose[0] + 0.53, pose[1] + 0.18, 0.759)
        offset = np.array([3.15, 2.55, 0.759 - 1.39])
        c.distance = np.linalg.norm(offset)
        c.azimuth = degrees(atan2(offset[1], offset[0]))
        c.elevation = degrees(atan2(offset[2], np.linalg.norm(offset[:2])))
        view.model.vis.global_.fovy = degrees(2 * atan(36 * 9 / (16 * 2 * 38)))
        view.renderer.update_scene(view.data, camera=c)
        Image.fromarray(view.renderer.render()).save(out / "reference-trail-195.png")
    finally:
        view.close()


if __name__ == "__main__":
    reference()
