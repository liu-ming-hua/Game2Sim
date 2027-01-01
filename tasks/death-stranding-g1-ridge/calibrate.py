"""Benchmark probes for the rack and landing mat, independent of the formal seeds."""

import csv
import math
from concurrent.futures import ProcessPoolExecutor
from xml.etree.ElementTree import SubElement

import mujoco as mj
import numpy as np

from env.porter import Walker, pack_xml


def walk(args):
    mass, speed, rise = args
    xml = pack_xml([mass] * 5)
    world = xml.find("worldbody")
    world.find("geom[@name='ground']").set("pos", "0 0 0")
    for sign in (-1, 1):
        angle = sign * math.atan(rise / 1.55)
        SubElement(
            world,
            "geom",
            type="box",
            size=f"{0.775 / math.cos(angle)} 2 .05",
            pos=f"{3 + 0.775 * sign + 0.05 * math.sin(angle)} 0 {rise / 2 - 0.05 * math.cos(angle)}",
            euler=f"0 {angle} 0",
        )
    w = Walker(xml, preloaded=True)
    d = w.d
    v = d.joint("parcel4").qvel[:3]
    previous = v.copy()
    smooth = np.zeros(3)
    vibration = []
    tilt = []
    for _ in range(760):
        yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
        w.drive(
            [speed, np.clip(-1.5 * d.qpos[1], -0.4, 0.4), np.clip(-2 * yaw, -0.5, 0.5)]
        )
        smooth = 0.65 * smooth + 0.35 * (v - previous) / 0.02
        previous = v.copy()
        vibration.append(np.linalg.norm(smooth))
        tilt.append(math.degrees(math.acos(np.clip(d.xmat[w.rack, 8], -1, 1))))
        if d.qpos[0] >= 6 or d.qpos[2] < 0.51:
            break
    a = np.array(vibration)
    return [
        round(5 * mass, 2),
        speed,
        rise,
        round(d.qpos[0], 2),
        round(max(tilt), 2),
        round(np.percentile(a, 95), 2),
        round(a.max(), 2),
        round(np.sum(np.maximum(a - 4, 0) ** 2) * 0.02, 3),
    ]


def drop(height):
    m = mj.MjModel.from_xml_string(f"""<mujoco><worldbody>
        <geom type="box" size=".42 .343 .035" pos="0 0 -.035" priority="1" solref=".012 1"/>
        <body pos="0 0 {0.065 + height}"><freejoint/><geom type="box" size=".084 .137 .065" mass=".40"/></body>
        </worldbody></mujoco>""")
    d = mj.MjData(m)
    impulse = 0.0
    force = np.empty(6)
    speed = None
    for _ in range(500):
        v = -d.qvel[2]
        mj.mj_step(m, d)
        if d.ncon and speed is None:
            speed = v
        if speed is not None:
            for k in range(d.ncon):
                mj.mj_contactForce(m, d, k, force)
                impulse += force[0] * m.opt.timestep
            if not d.ncon or d.qvel[2] >= 0:
                break
    return [height, round(speed, 4), round(impulse, 4)]


if __name__ == "__main__":
    with open("results/landings.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["drop_m", "touch_m_s", "arrest_impulse_ns"])
        out.writerows(drop(h) for h in [0.001, 0.005, 0.02, 0.05, 0.15, 0.35, 0.7])
    with (
        ProcessPoolExecutor(10) as pool,
        open("results/probes.csv", "w", newline="") as f,
    ):
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "load_kg",
                "speed_command_m_s",
                "rise_m",
                "forward_m",
                "peak_tilt_deg",
                "p95_m_s2",
                "peak_m_s2",
                "dose",
            ]
        )
        out.writerows(
            pool.map(
                walk,
                [
                    (m, v, h)
                    for m in (0.32, 0.46)
                    for v in (0.72, 0.91, 1.17)
                    for h in (0, 0.10, 0.21)
                ],
            )
        )
