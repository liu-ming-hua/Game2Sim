"""Offscreen-only alpine relay station. Physics never imports this module."""

from math import cos, sin
from random import Random
from xml.etree.ElementTree import SubElement as add

from env.scene import GATE, LANES, STOPS, layout

INK = ".10 .15 .19"
METAL = ".34 .42 .45"
WHITE = ".87 .90 .83"
TEAL = ".05 .65 .64"
AMBER = ".98 .54 .07"
RED = ".86 .24 .09"


def vec(seq):
    return " ".join(map(str, seq))


def part(body, pos, size, color, kind="box", **attrs):
    return add(
        body,
        "geom",
        pos=vec(pos),
        size=vec(size),
        type=kind,
        rgba=color + " 1",
        mass="0",
        contype="0",
        conaffinity="0",
        **attrs,
    )


def decorate(xml, seed):
    world = xml.find("worldbody")
    asset = xml.find("asset")
    visual = add(xml, "visual")
    add(visual, "global", offwidth="1280", offheight="720", fovy="43")
    add(visual, "quality", offsamples="2", shadowsize="2048")
    add(
        visual,
        "map",
        znear=".001",
        zfar="8",
        fogstart=".08",
        fogend=".53",
        shadowclip=".34",
    )
    add(visual, "rgba", fog=".75 .84 .86 1")
    add(
        visual,
        "headlight",
        ambient=".37 .39 .40",
        diffuse=".22 .22 .22",
        specular=".1 .1 .1",
    )
    add(
        asset,
        "texture",
        type="skybox",
        builtin="gradient",
        rgb1=".29 .57 .76",
        rgb2=".87 .91 .88",
        width="384",
        height="2304",
    )
    add(
        world,
        "light",
        pos="0 0 6",
        dir=".52 .38 -1",
        directional="true",
        diffuse=".76 .7 .58",
        specular=".24 .25 .25",
        castshadow="true",
    )
    pelvis = world.find(".//body[@name='pelvis']")
    pelvis.remove(pelvis.find("light"))
    mechanism(xml, world)
    for i in range(5):
        case = world.find(f".//body[@name='case{i}']")
        for side in [-1, 1]:
            part(case, (0, side * 0.102, 0), (0.086, 0.012, 0.067), INK)
            part(case, (0, 0, side * 0.06), (0.086, 0.139, 0.006), INK)
            part(case, (0, side * 0.139, 0), (0.053, 0.003, 0.026), WHITE)
            part(case, (0, side * 0.143, 0), (0.022, 0.002, 0.009), INK)
        part(case, (-0.086, 0, 0), (0.003, 0.054, 0.025), INK)
        part(case, (-0.09, 0, 0), (0.002, 0.034, 0.009), TEAL, name=f"indicator{i}")
    # Shoulder posts, overhead impact vanes and a mechanical entry rail.
    part(world, (GATE, -1, 0.55), (0.064, 0.55), INK, "cylinder")
    for z in (0.7, 0.8, 1.1):
        part(world, (GATE, -1, z), (0.067, 0.019), AMBER, "cylinder")
    gate = world.find("body[@name='gate']")
    for j in range(6):
        part(
            gate,
            (0, j * 0.25 + 0.13, 0),
            (0.028, 0.06),
            WHITE,
            "cylinder",
            euler="1.5708 0 0",
        )
    plan = layout(seed)
    for i, (x, rises) in enumerate(plan["paths"]):
        for j, rise in enumerate(rises):
            for side in (-1, 1):
                hill = world.find(f"geom[@name='hill{i}_{j}_{side}']")
                hill.set(
                    "rgba", (".42 .42 .36" if rise < 0.3 else ".34 .34 .29") + " 1"
                )
                edge_offset = 0.33 if i == 2 else 0.532
                half_length = float(hill.get("size").split()[0])
                if i == 2:
                    hill.set("rgba", ".27 .34 .36 1")
                # Edge paint follows the bank and the grade.
                for edge in (-1, 1):
                    a, b, c = map(float, hill.get("pos").split())
                    bank, angle, _ = map(float, hill.get("euler").split())
                    part(
                        world,
                        (
                            a + 0.046 * sin(angle),
                            b
                            + edge * edge_offset * cos(bank)
                            - 0.046 * sin(bank) * cos(angle),
                            c
                            + edge * edge_offset * sin(bank)
                            + 0.046 * cos(bank) * cos(angle),
                        ),
                        (half_length - 0.024, 0.015, 0.001),
                        ".78 .72 .54",
                        euler=hill.get("euler"),
                    )
        if i not in plan["portals"]:
            continue
        heights = plan["portals"][i][1]
        for sign in (-1, 1):
            y = 1.945 * sign
            part(world, (x, y, 1.33), (0.081, 0.079, 1.33), INK)
            part(world, (x, y, 0.13), (0.16, 0.13, 0.13), METAL)
            for z in (0.68, 1.93):
                part(world, (x, y, z), (0.083, 0.081, 0.09), AMBER)
        part(world, (x, 0, 2.68), (0.075, 2.04, 0.078), INK)
        for j, (y, h) in enumerate(zip(LANES, heights)):
            flap = world.find(f"body[@name='flap{i}_{j}']")
            length = 2.12 - h
            pivot = 2.12 + rises[j]
            for sign in (-1, 1):
                part(
                    world,
                    (x, y + sign * 0.46, (pivot + 2.68) / 2),
                    (0.024, 0.024, (2.68 - pivot) / 2),
                    INK,
                )
            part(world, (x, y, pivot), (0.047, 0.557, 0.032), METAL)
            flap.find("geom").set("rgba", METAL + " 1")
            part(flap, (0, 0, -length + 0.037), (0.025, 0.585, 0.037), AMBER)
            for k in range(-4, 5):
                part(
                    flap,
                    (-0.026, 0.131 * k, -length + 0.037),
                    (0.002, 0.028, 0.037),
                    INK,
                    euler=".46 0 0",
                )
            for s in (-1, 1):
                part(flap, (0, 0.48 * s, -length / 2), (0.026, 0.019, length / 2), INK)
            part(flap, (-0.024, 0, -0.071), (0.003, 0.181, 0.024), WHITE)
            part(world, (x - 0.076, y, 2.685), (0.006, 0.49, 0.018), WHITE)
    for i in range(5):
        # Upper hold points and guides on the moving backpack.
        rack = world.find(".//body[@name='rack']")
        for s in (-1, 1):
            part(rack, (-0.019, s * 0.097, i * 0.113), (0.009, 0.013, 0.048), METAL)
    landscape(world, asset, plan)
    depot(world)
    return xml


def mechanism(xml, world):
    # These segments connect real rail and clamp links. They exert no forces.
    rack = world.find(".//body[@name='rack']")
    part(rack, (0, 0, 0.43), (0.012, 0.065, 0.16), INK)
    tendons = add(xml, "tendon")
    for i in range(5):
        slider = world.find(f".//body[@name='slide{i}']")
        clamp = world.find(f".//body[@name='clamp{i}']")
        part(slider, (0, 0, 0), (0.025, 0.036, 0.025), METAL)
        part(clamp, (-0.016, 0, 0), (0.014, 0.053, 0.023), TEAL)
        for tag, body, pos in [
            ("base", rack, (0, 0.034, 0.144 * i)),
            ("rail", slider, (0, 0, 0)),
            ("winch", slider, (0, 0, 0.043)),
            ("latch", clamp, (0, 0, 0)),
        ]:
            add(
                body,
                "site",
                name=f"{tag}{i}",
                pos=vec(pos),
                size=".001",
                rgba="0 0 0 0",
            )
        for a, b, w, color in [
            ("base", "rail", 0.016, AMBER),
            ("winch", "latch", 0.010, INK),
        ]:
            segment = add(tendons, "spatial", width=str(w), rgba=color + " 1")
            add(segment, "site", site=f"{a}{i}")
            add(segment, "site", site=f"{b}{i}")


def landscape(world, asset, plan):
    # Low-poly rock outcrops and fir trees on both shoulders.
    rng = Random(230)
    mid = plan["paths"][2][0]
    for left, right in [(-6, mid - 1.31), (mid + 1.31, 57)]:
        length = (right - left) / 2
        center = (right + left) / 2
        part(world, (center, 0, -0.67), (length, 31, 0.605), ".21 .32 .26")
        for sign in [-1, 1]:
            part(world, (center, 1.935 * sign, 0.002), (length, 0.023, 0.002), WHITE)
            for x in range(int(left) + 1, int(right), 2):
                part(world, (x, 2.17 * sign, 0.13), (0.045, 0.045, 0.20), INK)
                part(world, (x, 2.17 * sign, 0.29), (0.053, 0.053, 0.047), AMBER)
    # Glacial stream underneath the exposed spans.
    part(world, (mid, 0, -0.87), (1.307, 25, 0.04), ".08 .43 .53")
    for j in range(55):
        part(
            world,
            (mid + rng.uniform(-1.1, 1.1), rng.uniform(-12, 12), -0.825),
            (0.013, rng.uniform(0.07, 0.36), 0.004),
            ".54 .78 .75",
            euler="0 0 .18",
        )
    for y in LANES:
        part(world, (mid, y, -0.63), (0.13, 0.31, 0.59), METAL)
        part(world, (mid, y, -0.055), (0.2, 0.34, 0.05), INK)
    for side in [-1, 1]:
        # The final outpost stands on the far bank.
        y = side * 2.4
        part(world, (54, y, 1.33), (1.6, 1.43, 1.4), INK)
        part(world, (54, y, 2.75), (1.68, 1.59, 0.056), METAL)
        for j in range(6):
            part(
                world,
                (52.38, y + (j - 2.5) * 0.44, 1.51),
                (0.021, 0.17, 0.45),
                ".31 .60 .64",
            )
        part(world, (52.35, y, 2.35), (0.045, 1.4, 0.072), AMBER)
        for j in range(2):
            part(world, (34 + j * 1.9, side * 2.56, 1.28), (0.16, 0.21, 1.32), METAL)
    for x in [34, 35.9]:
        part(world, (x, 0, 2.79), (0.21, 2.77, 0.15), INK)
        part(world, (x - 0.22, 0, 2.79), (0.018, 2.36, 0.04), AMBER)
    for sign in [-1, 1]:
        part(world, (34.95, sign * 2.52, 2.67), (1.06, 0.11, 0.095), METAL)
    part(world, (34.96, 0, 3.06), (1.33, 2.79, 0.065), METAL)
    for i in range(3):
        add(
            asset,
            "mesh",
            name=f"fir{i}",
            vertex="-1 -1 0  1 -1 0  1 1 0  -1 1 0  0 0 1",
            scale=vec([0.49 - i * 0.09, 0.49 - i * 0.09, 1.1 - 0.11 * i]),
        )
    for side in (-1, 1):
        for i in range(-2, 30):
            x = i * 2.0 + rng.random()
            y = side * rng.uniform(4.4, 8.6)
            if abs(x - mid) < 1.38:
                continue
            part(world, (x, y, 0), (0.078, 0.79), INK, "cylinder")
            for j in range(3):
                part(
                    world,
                    (x, y, 0.38 + j * 0.47),
                    (0.1,),
                    [".07 .22 .19", ".11 .30 .26", ".16 .4 .32"][j],
                    "mesh",
                    mesh=f"fir{j}",
                    euler="0 0 .74",
                )
        for j in range(60):
            x = rng.uniform(-2, 54)
            if abs(x - mid) < 1.38:
                continue
            y = side * rng.uniform(3.2, 6.7)
            part(
                world,
                (x, y, -0.16),
                (
                    rng.uniform(0.25, 0.72),
                    rng.uniform(0.21, 0.61),
                    rng.uniform(0.28, 0.74),
                ),
                rng.choice([".30 .37 .38", ".49 .54 .54", ".22 .29 .29"]),
                euler=vec([rng.uniform(0, 0.44), rng.uniform(0, 0.64), rng.random()]),
            )
    for i in range(38):
        x = rng.uniform(-7, 62)
        y = rng.choice([-1, 1]) * rng.uniform(12, 17)
        if i > 28:
            x, y = rng.uniform(57, 63), rng.uniform(-16, 16)
        h = rng.uniform(3, 9)
        for n, (fraction, rgb) in enumerate(
            [(1.0, ".31 .46 .54"), (0.29, ".85 .9 .91")]
        ):
            name = f"summit{i}_{n}"
            # Same summit, shorter snow cap.
            add(
                asset,
                "mesh",
                name=name,
                vertex="-1 -1 0  1 -1 0  1 1 0  -1 1 0  0 0 1",
                scale=vec([fraction * 6, fraction * 6, h * fraction]),
            )
            part(
                world,
                (x, y, h * (1 - fraction) + n * 0.055),
                (0.1,),
                rgb,
                "mesh",
                mesh=name,
                euler=f"0 0 {i * 0.37}",
            )


def depot(world):
    # A separate illuminated station and receiver mat per parcel.
    for i, x in enumerate(STOPS):
        part(world, (x + 0.11, 0.87, 0.56), (0.29, 0.18, 0.56), INK)
        part(world, (x + 0.11, 0.87, 0.19), (0.35, 0.23, 0.19), METAL)
        part(world, (x + 0.11, 0.87, 1.14), (0.31, 0.19, 0.032), TEAL)
        button = world.find(f"body[@name='terminal{i}']")
        part(button, (0, 0.20, 0), (0.16, 0.19, 0.115), METAL)
        part(button, (0, -0.017, 0), (0.066, 0.003, 0.066), WHITE, euler="0 .785 0")
        # Open steel canopy, with the stop number facing the chase camera.
        for dx in [-0.54, 0.54]:
            part(world, (x + dx, 1.18, 1.01), (0.054, 0.055, 1.01), INK)
            part(world, (x + dx, 1.18, 0.34), (0.059, 0.06, 0.20), AMBER)
        part(world, (x, 1.18, 1.64), (0.55, 0.065, 0.36), INK)
        part(world, (x, 1.16, 2.04), (0.79, 0.42, 0.045), METAL)
        part(world, (x, 0.74, 2.04), (0.79, 0.012, 0.04), AMBER)
        part(world, (x - 0.29, 1.10, 1.64), (0.016, 0.012, 0.205), TEAL)
        for j in range(5):
            part(
                world,
                (x - 0.19 + j * 0.098, 1.10, 1.36),
                (0.036, 0.01, 0.019),
                AMBER if j <= i else METAL,
            )
        segments = [
            (0, 0.2),
            (0.11, 0.1),
            (0.11, -0.1),
            (0, -0.2),
            (-0.11, -0.1),
            (-0.11, 0.1),
            (0, 0),
        ]
        for k in ("12", "01643", "01623", "5612", "05623")[i]:
            dx, dz = segments[int(k)]
            part(
                world,
                (x + 0.06 + dx, 1.10, 1.67 + dz),
                (0.111 if dx == 0 else 0.018, 0.012, 0.018 if dx == 0 else 0.091),
                WHITE,
            )
        cx = x - 0.36
        cy = -0.80
        part(world, (cx, cy, 0.23), (0.34, 0.29, 0.23), INK)
        part(world, (cx, cy, 0.088), (0.418, 0.343, 0.088), METAL)
        part(world, (cx, cy, 0.438), (0.415, 0.34, 0.018), AMBER)
        for sign in (-1, 1):
            part(world, (cx, cy + sign * 0.323, 0.521), (0.41, 0.012, 0.001), WHITE)
            part(world, (cx + sign * 0.393, cy, 0.521), (0.012, 0.326, 0.001), WHITE)
            part(world, (cx, cy + sign * 0.29, 0.315), (0.22, 0.005, 0.028), TEAL)
        part(world, (cx, cy, 0.522), (0.13, 0.001), WHITE, "cylinder")
        part(world, (cx, cy, 0.524), (0.10, 0.001), TEAL, "cylinder")
        part(world, (x, 0, 0.003), (0.035, 0.22, 0.002), WHITE)


class View:
    """A separate render model keeps cosmetic geometry out of the physics world."""

    def __init__(self, seed, height=360, width=640):
        from xml.etree.ElementTree import tostring

        import mujoco as mj

        from env.scene import scene

        self.model = mj.MjModel.from_xml_string(
            tostring(decorate(scene(seed), seed), encoding="unicode")
        )
        self.data = mj.MjData(self.model)
        self.renderer = mj.Renderer(
            self.model, height=height, width=width, max_geom=3000
        )

    def update(self, qpos, damage):
        import mujoco as mj

        self.data.qpos[:] = qpos
        self.model.light_pos[0, :2] = (qpos[0] - 3.12, qpos[1] - 2.28)
        mj.mj_forward(self.model, self.data)
        for i in range(5):
            color = (1, 0.05, 0.01, 1) if damage[i] > 10 else (0.03, 0.92, 0.8, 1)
            self.model.geom(f"indicator{i}").rgba[:] = color
            self.model.geom(f"box{i}").rgba[:3] = (
                (0.76, 0.11, 0.04) if damage[i] > 10 else (0.89, 0.48, 0.06)
            )

    def eyes(self):
        self.renderer.update_scene(self.data, camera="eyes")
        return self.renderer.render()

    def depth(self):
        self.renderer.enable_depth_rendering()
        try:
            return self.renderer.render()
        finally:
            self.renderer.disable_depth_rendering()

    def slopes(self, depth):
        """Local grade estimates from head depth and an IMU gravity reference."""
        import numpy as np

        rows, cols = depth.shape
        f = (
            0.5
            * rows
            / np.tan(np.deg2rad(self.model.cam_fovy[self.model.camera("eyes").id] / 2))
        )
        y, x = np.mgrid[:rows, :cols]
        z = depth
        cloud = np.stack(
            ((x + 0.5 - cols / 2) * z / f, (rows / 2 - y - 0.5) * z / f, -z), axis=-1
        )
        up = self.data.cam_xmat[self.model.camera("eyes").id].reshape(3, 3)[2]
        right = np.cross([0, 0, -1], up)
        if np.linalg.norm(right) < 1e-5:
            return [None] * 3
        right /= np.linalg.norm(right)
        forward = np.cross(up, right)
        height = cloud @ up
        distance = cloud @ forward
        side = cloud @ right
        values = []
        for offset in reversed(LANES):
            mask = (
                (distance > 3.6)
                & (distance < 4.65)
                & (height < -0.64)
                & (height > -1.65)
                & (abs(side - offset) < 0.32)
            )
            if mask.sum() < 12 or np.ptp(distance[mask]) < 0.48:
                values.append(None)
            else:
                matrix = np.column_stack(
                    (distance[mask], side[mask], np.ones(mask.sum()))
                )
                grade = np.linalg.lstsq(matrix, height[mask], rcond=None)[0][0]
                values.append(round(float(np.degrees(np.arctan(grade))), 1))
        return values

    def close(self):
        self.renderer.close()
