"""Render either the unscored full-load probe or a formal seed-zero replay."""

import argparse
import gzip
import json
from math import atan, cos, pi, radians, sin, tan
from xml.etree.ElementTree import tostring

import bpy
import mujoco as mj
import numpy as np
from mathutils import Vector

from env.scene import layout, scene
from preview.hardware import Porter, bridge
from preview.studio import OUT, matrix, scanned, setup
from preview.valley import ravine


def state(formal):
    if not formal:
        return np.load(OUT / "probe.npz")["qpos"]
    with gzip.open("recordings/v6/win-0.jsonl.gz") as log:
        return np.array([r["qpos"] for r in map(json.loads, log) if 54 <= r["t"] <= 63])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--threads", type=int, default=20)
    p.add_argument("--formal", action="store_true")
    p.add_argument("shots", nargs="+")
    args = p.parse_args()
    s = setup(args.samples, args.threads)
    m = mj.MjModel.from_xml_string(tostring(scene(0), encoding="unicode"))
    d = mj.MjData(m)
    poses = state(args.formal)
    d.qpos[:] = poses[0]
    mj.mj_forward(m, d)
    mid = layout(0)["paths"][2][0]
    rock = ravine(mid)
    wood = scanned("Timber", "weathered_planks", 1.63, (1.35, 1.36, 1.38), 0.009)
    bridge(m, d, mid, wood, rock)
    model = Porter(m)
    s.render.resolution_x = args.width
    s.render.resolution_y = round(args.width * 9 / 16)
    cam = s.camera
    for shot in args.shots:
        view, index = shot.split("-")
        pose = poses[int(index)]
        d.qpos[:] = pose
        mj.mj_forward(m, d)
        model.update(d)
        x, y = pose[:2]
        t = int(index) * (0.05 if args.formal else 0.02)
        bpy.data.objects["Stream"].location.y = -0.48 * t
        if view == "eyes":
            eye = m.camera("eyes").id
            cam.matrix_world = matrix(d.cam_xpos[eye], d.cam_xmat[eye])
            cam.data.angle = 2 * atan(tan(radians(m.cam_fovy[eye]) / 2) * 16 / 9)
        elif view == "move":
            # Smooth the filming rig only. Use the unmodified physics poses.
            j = int(index)
            x, y, z = poses[max(0, j - 13) : j + 14, :3].mean(axis=0)
            u = np.clip((x - 22) / 4.6, 0, 1)
            angle = 0.51 + 1.36 * u * u * (3 - 2 * u)
            dist = 3.87 + 0.21 * sin(u * pi)
            cam.data.lens = 37
            cam.location = (
                x - dist * cos(angle),
                y - dist * sin(angle),
                1.5 + 0.19 * cos(pi * 2 * u),
            )
            look = Vector((x + 0.51 - 0.45 * u, y + 0.25, 0.763 + z - 0.78))
            cam.rotation_euler = (
                (look - cam.location).to_track_quat("-Z", "Y").to_euler()
            )
        else:
            at, look, lens = {
                "vista": ((-3.14, -1.72, 1.07), (0.65, 0.2, 0.82), 34),
                "valley": ((-3.41, -1.57, 1.93), (0.87, 0.28, 0.67), 39),
                "bank": ((-3.03, -2.06, 1.11), (0.44, 0.33, 0.766), 38),
                "trail": ((-2.62, -2.37, 1.39), (0.53, 0.18, 0.759), 38),
                "cargo": ((-1.6, -0.9, 1.52), (-0.145, 0.0, 1.18), 39),
                "span": ((-1.57, -3.63, 1.44), (0.36, 0.31, 0.755), 38),
            }[view]
            cam.data.lens = lens
            cam.location = Vector((x, y, 0)) + Vector(at)
            cam.rotation_euler = (
                (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
            )
        prefix = "formal" if args.formal else "probe"
        folder = OUT / "frames" if view == "move" else OUT
        folder.mkdir(exist_ok=True)
        s.render.filepath = str(folder / f"{prefix}-{shot}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
