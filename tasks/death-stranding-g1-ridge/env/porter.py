"""G1 with five strapped cases. All torques are applied at articulated joints."""

import xml.etree.ElementTree as ET
from functools import lru_cache
from math import cos, pi, sin

import mujoco as mj
import numpy as np
import onnxruntime as ort

from env.fetch import MODEL, POLICY

add = ET.SubElement
LIMIT = (
    [88, 88, 88, 139, 50, 50] * 2
    + [88, 50, 50]
    + [25] * 5
    + [5] * 2
    + [25] * 5
    + [5] * 2
)


@lru_cache(None)
def controller():
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = opts.inter_op_num_threads = 1
    s = ort.InferenceSession(str(POLICY), opts, providers=["CPUExecutionProvider"])
    meta = s.get_modelmeta().custom_metadata_map
    names = meta["joint_names"].split(",")
    arrays = [
        np.fromstring(meta[k], sep=",")
        for k in (
            "default_joint_pos",
            "joint_stiffness",
            "joint_damping",
            "action_scale",
        )
    ]
    return (s, names, *arrays)


def pack_xml(masses):
    xml = ET.parse(MODEL).getroot()
    xml.find("compiler").set("meshdir", str(MODEL.parent / "assets"))
    world = xml.find("worldbody")
    add(world, "geom", name="ground", type="plane", size="0 0 .1", rgba=".41 .39 .33 1")
    motors = add(xml, "actuator")
    for joint, limit in zip(world.iter("joint"), LIMIT):
        add(motors, "motor", joint=joint.get("name"), ctrlrange=f"{-limit} {limit}")
    torso = world.find(".//body[@name='torso_link']")
    add(
        torso,
        "camera",
        name="eyes",
        pos=".1 0 .44",
        xyaxes="0 -1 0 .19 0 .98",
        fovy="79",
    )
    pack = add(torso, "body", name="rack", pos="-.125 0 .075")
    add(
        pack,
        "geom",
        name="frame",
        type="box",
        size=".012 .122 .235",
        pos="0 0 .19",
        mass=".28",
        rgba=".10 .16 .18 1",
    )
    ties = add(xml, "equality")
    for i, mass in enumerate(masses):
        # Each payload is a free body. Opening a tie removes only its constraint.
        case = add(world, "body", name=f"case{i}")
        add(case, "freejoint", name=f"parcel{i}")
        add(
            case,
            "geom",
            name=f"box{i}",
            type="box",
            size=".084 .137 .065",
            mass=str(mass),
            rgba=".89 .48 .06 1",
            friction="1 .01 .005",
        )
        add(
            ties,
            "weld",
            name=f"tie{i}",
            body1="rack",
            body2=f"case{i}",
            relpose=f"-.112 0 {i * 0.144} 1 0 0 0",
            torquescale=".18",
            solref=".005 1",
        )
    return xml


class Walker:
    def __init__(self, xml, dt=0.002):
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))
        self.d = d = mj.MjData(m)
        self.net, names, self.home, self.kp, self.kd, self.scale = controller()
        assert [m.joint(i).name for i in range(1, 30)] == names
        m.opt.timestep = dt
        m.dof_armature[6:35] = self.kp / (20 * pi) ** 2
        self.substeps = round(0.02 / dt)
        self.last = np.zeros(29)
        d.qpos[7:36] = self.home
        mj.mj_forward(m, d)
        feet = [m.body(s + "_ankle_roll_link").id for s in ("left", "right")]
        sole = np.isin(m.geom_bodyid, feet) & (m.geom_type == mj.mjtGeom.mjGEOM_CAPSULE)
        d.qpos[2] -= (d.geom_xpos[sole, 2] - m.geom_size[sole, 0]).min()
        mj.mj_forward(m, d)
        rack = d.body("rack")
        for i in range(5):
            pose = d.joint(f"parcel{i}").qpos
            pose[:3] = rack.xpos + rack.xmat.reshape(3, 3) @ m.eq_data[i, 3:6]
            pose[3:] = rack.xquat
        mj.mj_forward(m, d)
        self.tick = 0

    def drive(self, v, hook=None, reach=0.0):
        m, d = self.m, self.d
        phase = 2 * pi * (self.tick % 30) / 30
        gait = [sin(phase), cos(phase)] if any(v) else [0.0, 0.0]
        obs = np.concatenate(
            (
                d.qvel[3:6],
                -d.xmat[1, 6:9],
                v,
                gait,
                d.qpos[7:36] - self.home,
                d.qvel[6:35],
                self.last,
            )
        )
        self.last = self.net.run(None, {"obs": obs[None].astype(np.float32)})[0].ravel()
        target = self.home + self.scale * self.last
        if reach:
            target[15:19] += reach * (np.array([-0.52, 1.03, 0, 0.72]) - target[15:19])
        for _ in range(self.substeps):
            d.ctrl[:] = self.kp * (target - d.qpos[7:36]) - self.kd * d.qvel[6:35]
            mj.mj_step(m, d)
            if hook:
                hook()
        self.tick += 1
