"""Offscreen-only alpine relay station. Physics never imports this module."""

from random import Random
from xml.etree.ElementTree import SubElement as add

from env.scene import GATE, LANES, layout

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
    add(visual, "quality", offsamples="2", shadowsize="1536")
    add(
        visual,
        "map",
        znear=".001",
        zfar="8",
        fogstart=".24",
        fogend="1.3",
        shadowscale="1",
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
        dir=".65 .5 -1",
        directional="true",
        diffuse=".76 .7 .58",
        specular=".24 .25 .25",
        castshadow="false",
    )
    pelvis = world.find(".//body[@name='pelvis']")
    pelvis.remove(pelvis.find("light"))
    world.find("geom[@name='ground']").set("rgba", ".26 .36 .32 1")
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
    for i, (x, heights) in enumerate(layout(seed)["portals"]):
        for sign in (-1, 1):
            y = 1.945 * sign
            part(world, (x, y, 1.04), (0.081, 0.079, 1.04), INK)
            part(world, (x, y, 0.13), (0.16, 0.13, 0.13), METAL)
            for z in (0.68, 1.93):
                part(world, (x, y, z), (0.083, 0.081, 0.09), AMBER)
        part(world, (x, 0, 2.11), (0.075, 2.04, 0.078), INK)
        for j, (y, h) in enumerate(zip(LANES, heights)):
            flap = world.find(f"body[@name='flap{i}_{j}']")
            length = 2.05 - h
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
            part(world, (x - 0.076, y, 2.115), (0.006, 0.49, 0.018), WHITE)
    landscape(world, asset)
    depot(world)
    return xml


def landscape(world, asset):
    # Low-poly rock outcrops and fir trees on both shoulders.
    rng = Random(230)
    for i in range(3):
        add(
            asset,
            "mesh",
            name=f"fir{i}",
            vertex="-1 -1 0  1 -1 0  1 1 0  -1 1 0  0 0 1",
            scale=vec([0.49 - i * 0.09, 0.49 - i * 0.09, 1.1 - 0.11 * i]),
        )
    for side in (-1, 1):
        for i in range(-2, 18):
            x = i * 2.0 + rng.random()
            y = side * rng.uniform(4.4, 8.6)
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
        for j in range(38):
            x = rng.uniform(-2, 30)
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
    for i in range(26):
        x = rng.uniform(-7, 42)
        y = rng.choice([-1, 1]) * rng.uniform(12, 17)
        if i > 17:
            x, y = rng.uniform(33, 40), rng.uniform(-16, 16)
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
                (x, y, h * (1 - fraction)),
                (0.1,),
                rgb,
                "mesh",
                mesh=name,
                euler=f"0 0 {i * 0.37}",
            )
    part(world, (13, 0, -0.041), (16, 2.01, 0.042), ".47 .46 .39")
    for sign in [-1, 1]:
        part(world, (13, sign * 1.935, 0.002), (16, 0.023, 0.002), WHITE)
        for i in range(14):
            part(world, (i * 2, sign * 2.17, 0.16), (0.047, 0.047, 0.16), INK)
            part(world, (i * 2, sign * 2.17, 0.29), (0.052, 0.052, 0.044), AMBER)


def depot(world):
    part(world, (27.62, 0, 1.39), (0.76, 2.51, 1.39), INK)
    for i in range(-11, 12):
        part(
            world,
            (26.85, i * 0.21, 1.31),
            (0.018, 0.092, 1.25),
            METAL if abs(i) > 4 else INK,
        )
    for y in (-2.42, 2.42):
        part(world, (26.79, y, 1.34), (0.08, 0.095, 1.32), AMBER)
        part(world, (26.7, y, 1.5), (0.018, 0.091, 0.48), WHITE)
    part(world, (26.91, 0, 2.78), (0.99, 2.65, 0.09), METAL)
    part(world, (25.92, 0, 2.77), (0.021, 2.65, 0.04), TEAL)
    part(world, (26.72, 0.2, 0.91), (0.106, 0.47, 0.79), INK)
    part(world, (26.59, 0.2, 1.46), (0.024, 0.38, 0.096), TEAL)
    part(world, (26.59, 0.2, 0.91), (0.024, 0.31, 0.25), METAL)
    button = world.find("body[@name='terminal']")
    part(button, (0.173, 0, 0), (0.146, 0.17, 0.115), METAL)
    part(button, (-0.017, 0, 0), (0.004, 0.054, 0.054), WHITE, euler=".785 0 0")
    for y in (-0.65, 0.65):
        part(world, (25.81, y, 0.006), (0.72, 0.026, 0.004), TEAL)
    part(world, (25.09, 0, 0.006), (0.026, 0.676, 0.004), TEAL)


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

    def update(self, qpos, damaged):
        import mujoco as mj

        self.data.qpos[:] = qpos
        mj.mj_forward(self.model, self.data)
        for i in range(5):
            color = (1, 0.05, 0.01, 1) if i in damaged else (0.03, 0.92, 0.8, 1)
            self.model.geom(f"indicator{i}").rgba[:] = color
            self.model.geom(f"box{i}").rgba[:3] = (
                (0.76, 0.11, 0.04) if i in damaged else (0.89, 0.48, 0.06)
            )

    def eyes(self):
        self.renderer.update_scene(self.data, camera="eyes")
        return self.renderer.render()

    def close(self):
        self.renderer.close()
