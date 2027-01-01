"""Shared scenery for the live RGB-D sensor and recorded pose playback."""

from math import cos, sin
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
    table = world.find("body[@name='table']")
    part(table, (0, 0, -0.405), (0.066, 0.04, 0.372), INK)
    part(table, (0, 0, -0.70), (0.10, 0.046, 0.07), AMBER)
    part(table, (0, 0, -0.067), (0.10, 0.047, 0.012), TEAL)
    mechanism(xml, world)
    for i in range(5):
        case = world.find(f".//body[@name='case{i}']")
        # Matching lid gasket, webbing, corner bumpers and side plates.
        for side in [-1, 1]:
            part(case, (0, side * 0.094, 0), (0.086, 0.009, 0.066), INK)
            part(case, (0, 0, 0.036), (0.0845, 0.1375, 0.003), INK)
            part(case, (0, side * 0.138, -0.006), (0.052, 0.002, 0.024), INK)
            part(case, (0, side * 0.141, 0.027), (0.034, 0.002, 0.004), METAL)
            part(case, (-0.087, side * 0.094, 0), (0.003, 0.012, 0.017), METAL)
            part(case, (-0.091, side * 0.094, 0), (0.002, 0.008, 0.011), INK)
            for y in [-1, 1]:
                for z in [-0.052, 0.054]:
                    part(case, (side * 0.069, y * 0.123, z), (0.016, 0.015, 0.011), INK)
            for j in range(5 - i):
                part(
                    case,
                    (-0.025 + j * 0.012, side * 0.141, -0.005),
                    (0.003, 0.001, 0.011),
                    WHITE,
                )
        part(case, (-0.085, 0, -0.008), (0.002, 0.072, 0.031), INK)
        part(case, (-0.088, 0.018, -0.008), (0.001, 0.042, 0.023), WHITE)
        for j in range(16):
            part(
                case,
                (-0.09, 0.049 - j * 0.004, -0.011),
                (0.001, 0.0007 + (j % 3) * 0.00027, 0.012),
                INK,
            )
        part(
            case,
            (-0.088, -0.046, -0.009),
            (0.002, 0.014, 0.011),
            TEAL,
            name=f"indicator{i}",
        )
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
                if i != 2:
                    # Back the exposed slope with earth down to the valley floor.
                    a, b, c = map(float, hill.get("pos").split())
                    bank, angle, _ = map(float, hill.get("euler").split())
                    part(
                        world,
                        (a - 0.29 * sin(angle), b, c - 0.29 * cos(angle)),
                        (half_length - 0.012, 0.575, 0.255),
                        ".52 .49 .38",
                        euler=hill.get("euler"),
                    )
                # Separate sill and cross ties beneath the banked timber spans.
                if i == 2:
                    a, b, c = map(float, hill.get("pos").split())
                    bank, angle, _ = map(float, hill.get("euler").split())
                    for edge in (-1, 1):
                        part(
                            world,
                            (
                                a - 0.085 * sin(angle),
                                b + edge * 0.29,
                                c - 0.085 * cos(angle) + bank * edge * 0.29,
                            ),
                            (half_length, 0.036, 0.048),
                            INK,
                            euler=hill.get("euler"),
                        )
                    for k in range(7):
                        dx = (k - 3) * half_length / 3.6
                        part(
                            world,
                            (
                                a + dx * cos(angle) - 0.135 * sin(angle),
                                b,
                                c - dx * sin(angle) - 0.135 * cos(angle),
                            ),
                            (0.035, 0.36, 0.022),
                            METAL,
                            euler=hill.get("euler"),
                        )
                # Edge paint follows the bank and the grade.
                for edge in (-1, 1) if i == 2 else ():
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
                        AMBER,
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
            y += plan["bends"][i]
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
            flap.find("geom").set("rgba", ".72 .31 .085 1")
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
    landscape(world, plan)
    depot(world)
    return xml


def mechanism(xml, world):
    # These segments connect real rail and clamp links. They exert no forces.
    rack = world.find(".//body[@name='rack']")
    part(rack, (0, 0, 0.43), (0.012, 0.065, 0.16), INK)
    tendons = add(xml, "tendon")
    for side in (-1, 1):
        part(
            rack,
            (0.047, side * 0.079, -0.069),
            (0.053, 0.017, 0.025),
            INK,
            euler="0 -.6 0",
        )
        part(
            rack,
            (0.035, side * 0.084, 0.025),
            (0.051, 0.017, 0.016),
            INK,
            euler="0 .21 0",
        )
        part(rack, (0.004, side * 0.09, 0.19), (0.018, 0.013, 0.25), METAL)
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
        if i == 4:
            add(
                slider, "site", name="tip4", pos="0 0 .043", size=".001", rgba="0 0 0 0"
            )
        for a, b, w, color in [
            ("base", "rail", 0.016, AMBER),
            ("winch", "latch", 0.010, INK),
        ]:
            segment = add(tendons, "spatial", width=str(w), rgba=color + " 1")
            add(segment, "site", site=f"{a}{i}")
            if a == "winch" and i == 4:
                add(segment, "site", site="tip4")
            add(segment, "site", site=f"{b}{i}")


def landscape(world, plan):
    mid = plan["paths"][2][0]
    for y in LANES:
        y += plan["bends"][2]
        part(world, (mid, y, -0.63), (0.13, 0.31, 0.59), METAL)
        part(world, (mid, y, -0.055), (0.2, 0.34, 0.05), INK)
    for x, width in [(-3.15, 1.66), (52.4, 1.43)]:
        sign = 1 if x < 0 else -1
        for side in [-1, 1]:
            y = side * (2.1 if x < 0 else 2.4)
            for j in range(24):
                off = (j / 23 - 0.5) * width * 2
                part(
                    world,
                    (x + sign * 0.009, y + off, 0.46),
                    (0.021, 0.018, 0.47),
                    METAL,
                )
            for z in (0.17, 0.93, 2.13):
                part(world, (x + sign * 0.06, y, z), (0.06, width, 0.034), METAL)
            for j in (-1, 1):
                part(
                    world,
                    (x + sign * 0.072, y + j * (width - 0.03), 1.24),
                    (0.069, 0.054, 1.28),
                    METAL,
                )
                part(
                    world,
                    (x + sign * 0.085, y + j * 0.73, 2.23),
                    (0.087, 0.24, 0.04),
                    WHITE,
                )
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
    # Dispatch shelter on the west end of the trail.
    for y in (-2.1, 2.1):
        part(world, (-4.4, y, 1.21), (1.25, 1.66, 1.32), INK)
        part(world, (-4.4, y, 2.54), (1.47, 1.86, 0.092), METAL)
        part(world, (-3.11, y, 1.95), (0.042, 1.59, 0.049), AMBER)
        for j in range(5):
            part(
                world,
                (-3.12, y + 0.54 * (j - 2), 1.37),
                (0.037, 0.229, 0.35),
                ".26 .49 .54",
            )


def depot(world):
    # A separate illuminated station and receiver mat per parcel.
    for i, x in enumerate(STOPS):
        accent = [AMBER, ".87 .29 .14", TEAL, ".39 .61 .92", ".89 .79 .56"][i]
        for j in range(1 + i % 3):
            part(world, (x - 0.58 + j * 0.58, 2.8, 0.44), (0.26, 0.42, 0.49), METAL)
            part(world, (x - 0.58 + j * 0.58, 2.8, 0.91), (0.28, 0.44, 0.08), accent)
        if i in (0, 2, 4):
            part(world, (x + 0.65, 2.23, 1.32), (0.028, 1.42), METAL, "cylinder")
            part(world, (x + 0.92, 2.23, 2.51), (0.28, 0.009, 0.124), accent)
        if i in (1, 4):
            part(world, (x, 3.91, 0.94), (1.49, 1.17, 1.03), INK)
            part(world, (x, 3.91, 2.03), (1.63, 1.32, 0.065), accent)
            for j in range(4):
                part(
                    world,
                    (x - 0.83 + j * 0.53, 2.72, 1.48),
                    (0.235, 0.013, 0.243),
                    ".48 .68 .72",
                )
        part(world, (x + 0.11, 0.87, 0.56), (0.29, 0.18, 0.56), INK)
        part(world, (x + 0.11, 0.87, 0.19), (0.35, 0.23, 0.19), METAL)
        part(world, (x + 0.11, 0.87, 1.14), (0.31, 0.19, 0.032), accent)
        button = world.find(f"body[@name='terminal{i}']")
        part(button, (0, 0.20, 0), (0.16, 0.19, 0.115), METAL)
        part(button, (0, -0.017, 0), (0.066, 0.003, 0.066), WHITE, euler="0 .785 0")
        # Vent slots, corner rails and switch surround.
        for j in range(7):
            part(
                world, (x + 0.11, 0.685, 0.43 + j * 0.029), (0.131, 0.012, 0.007), METAL
            )
        for side in (-1, 1):
            part(
                world,
                (x + 0.11 + side * 0.273, 0.68, 0.76),
                (0.021, 0.025, 0.33),
                METAL,
            )
            part(
                world,
                (x + 0.11 + side * 0.175, 0.68, 0.76),
                (0.008, 0.021, 0.28),
                accent,
            )
            part(button, (side * 0.194, -0.017, 0), (0.008, 0.004, 0.152), WHITE)
            part(button, (0, -0.017, side * 0.159), (0.197, 0.004, 0.009), WHITE)
        # Open steel canopy, with the stop number facing the chase camera.
        for dx in [-0.54, 0.54]:
            part(world, (x + dx, 1.18, 1.01), (0.054, 0.055, 1.01), INK)
            part(world, (x + dx, 1.18, 0.34), (0.059, 0.06, 0.20), AMBER)
        part(world, (x, 1.18, 1.64), (0.55, 0.065, 0.36), INK)
        part(world, (x, 1.16, 2.04), (0.79, 0.42, 0.045), METAL)
        part(world, (x, 0.74, 2.04), (0.79, 0.012, 0.04), accent)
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
            for j in [-1, 1]:
                part(
                    world,
                    (cx + sign * 0.361, cy + j * 0.277, 0.255),
                    (0.027, 0.035, 0.165),
                    METAL,
                )
                part(
                    world,
                    (cx + sign * 0.361, cy + j * 0.277, 0.377),
                    (0.029, 0.037, 0.024),
                    INK,
                )
            for j in range(5):
                part(
                    world,
                    (cx - 0.16 + j * 0.078, cy + sign * 0.295, 0.182),
                    (0.027, 0.009, 0.011),
                    METAL,
                )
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
        from env.raster import Renderer

        self.data = mj.MjData(self.model)
        self.renderer = Renderer(self.model, layout(seed)["paths"][2][0], width, height)

    def update(self, qpos, damage):
        import mujoco as mj

        self.data.qpos[:] = qpos
        self.model.site("tip4").pos[0] = self.data.joint("boom").qpos[0]
        mj.mj_forward(self.model, self.data)
        for i in range(5):
            color = (1, 0.05, 0.01, 1) if damage[i] > 10 else (0.03, 0.92, 0.8, 1)
            self.model.geom(f"indicator{i}").rgba[:] = color
            self.model.geom(f"box{i}").rgba[:3] = (
                (0.76, 0.11, 0.04) if damage[i] > 10 else (0.89, 0.48, 0.06)
            )

        self.renderer.update(self.data)

    def eyes(self, size=(640, 360)):
        return self.renderer.draw(self.data, size=size)

    def depth(self):
        return self.renderer.depth()

    def external(self, camera):
        return self.renderer.draw(self.data, camera)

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
