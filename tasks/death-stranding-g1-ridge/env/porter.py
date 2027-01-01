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
    add(
        world,
        "geom",
        name="ground",
        type="plane",
        size="0 0 .1",
        pos="0 0 -1.3",
        rgba=".20 .32 .33 1",
    )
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
    # A compliant harness permits roll and pitch under dynamic loads.
    for name, axis in (("sway", "1 0 0"), ("pitch", "0 1 0")):
        add(
            pack,
            "joint",
            name=name,
            type="hinge",
            axis=axis,
            stiffness="96",
            damping="4.6",
            range="-.11 .11",
            armature=".03",
        )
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
        # Each level has a lateral rail and a vertical winch.
        slider = add(pack, "body", name=f"slide{i}", pos=f"0 0 {i * 0.144}")
        clamp = add(slider, "body", name=f"clamp{i}")
        for carrier, axis, key, limits in [
            (slider, "0 -1 0", "out", "-.015 .94"),
            (clamp, "0 0 -1", "lower", "-.065 1.09"),
        ]:
            add(
                carrier,
                "inertial",
                pos="0 0 0",
                mass=".016",
                diaginertia=".0001 .0001 .0001",
            )
            add(
                carrier,
                "joint",
                name=f"{key}{i}",
                type="slide",
                axis=axis,
                armature=".048",
                damping="48",
                range=limits,
            )
            add(
                motors,
                "position",
                joint=f"{key}{i}",
                kp="1800",
                forcerange="-45 45",
                ctrlrange=limits,
            )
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
            body1=f"clamp{i}",
            body2=f"case{i}",
            relpose="-.112 0 0 1 0 0 0",
            torquescale=".18",
            solref=".005 1",
        )
    # The top clamp extends over the operator for pickup at dispatch.
    clamp = world.find(".//body[@name='clamp4']")
    add(
        clamp,
        "joint",
        name="boom",
        type="slide",
        axis="1 0 0",
        range="-.01 .69",
        armature=".048",
        damping="48",
    )
    add(
        motors,
        "position",
        joint="boom",
        kp="1800",
        forcerange="-45 45",
        ctrlrange="0 .69",
    )
    clamp.find("joint").set("range", "-.20 1.09")
    motors.findall("position")[9].set("ctrlrange", "-.20 1.09")
    ties[4].set("active", "false")
    world.find("body[@name='case4']").set("pos", ".322 0 .872")
    table = add(world, "body", name="table", pos=".322 0 .777")
    add(
        table,
        "joint",
        name="feed",
        type="slide",
        axis="0 1 0",
        range="0 1.8",
        damping="32",
    )
    add(
        table,
        "geom",
        name="bench",
        type="box",
        size=".106 .046 .03",
        mass="1",
        rgba=".12 .27 .29 1",
    )
    add(
        motors,
        "position",
        joint="feed",
        kp="900",
        forcerange="-60 60",
        ctrlrange="0 1.8",
    )
    return xml


class Walker:
    def __init__(self, xml, dt=0.002, *, preloaded=False):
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

        if preloaded:
            # Isolated six-meter calibration track has no loading phase.
            d.eq_active[4] = 1
            d.joint("feed").qpos[0] = d.ctrl[40] = 1.8
        for i in range(5 if preloaded else 4):
            rack = d.body(f"clamp{i}")
            pose = d.joint(f"parcel{i}").qpos
            pose[:3] = rack.xpos + rack.xmat.reshape(3, 3) @ m.eq_data[i, 3:6]
            pose[3:] = rack.xquat
        mj.mj_forward(m, d)
        self.tick = 0
        self.balance = True
        self.rack = m.body("rack").id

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
        if self.balance and any(v):
            # Correct roll and pitch from the suspended rack's up vector.
            tilt = d.xmat[self.rack, 6:8]
            target[13:15] += np.clip(
                0.22 * np.array([-tilt[1], tilt[0]]), -0.045, 0.045
            )
        if reach:
            target[15:19] += reach * (np.array([-0.52, 1.03, 0, 0.72]) - target[15:19])
        for _ in range(self.substeps):
            d.ctrl[:29] = self.kp * (target - d.qpos[7:36]) - self.kd * d.qvel[6:35]
            mj.mj_step(m, d)
            if hook:
                hook()
        self.tick += 1
