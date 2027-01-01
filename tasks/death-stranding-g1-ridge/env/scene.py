"""Ridge geometry. Layout generation does not require a physics installation."""

import itertools
from random import Random
from xml.etree.ElementTree import SubElement as add

LANES = (1.2, 0.0, -1.2)
DOCK = 26.0
PANEL = DOCK + 0.23
GATE = 1.8


def layout(seed):
    rng = Random(seed)
    order = [0, 2, 1, rng.choice([0, 2])]
    rng.shuffle(order)
    portals = []
    for i, free in enumerate(order):
        x = round(5.7 + 5.35 * i + rng.uniform(-0.24, 0.24), 3)
        heights = [
            round(rng.uniform(1.72, 1.88) if j == free else rng.uniform(1.365, 1.39), 3)
            for j in range(3)
        ]
        portals.append((x, heights))
    steps = [
        (
            round(2.9 + j * 1.31 + rng.uniform(-0.16, 0.16), 3),
            round(rng.uniform(0.009, 0.026), 3),
            round(rng.uniform(0.18, 0.38), 3),
        )
        for j in range(17)
    ]
    return {"version": 1, "portals": portals, "steps": steps}


def describe(seed):
    plan = layout(seed)
    problems = []
    xs = [x for x, _ in plan["portals"]]
    clearance = min(max(h) for _, h in plan["portals"])
    if min(b - a for a, b in itertools.pairwise(xs)) < 4.7:
        problems.append("too little space to change lanes")
    if clearance < 1.65 or any(
        sum(z > 1.6 for z in h) != 1 for _, h in plan["portals"]
    ):
        problems.append("bad overhead clearance")
    steps = plan["steps"]
    if any(x + w >= x2 - w2 for (x, _, w), (x2, _, w2) in itertools.pairwise(steps)):
        problems.append("overlapping stone slabs")
    return {
        "objects": 5,
        "clearance_m": clearance,
        "rise_m": max(h for _, h, _ in steps),
        "layout": plan,
        "problems": problems,
    }


def scene(seed):
    from env.porter import pack_xml

    xml = pack_xml()
    world = xml.find("worldbody")
    plan = layout(seed)
    for i, (x, h, w) in enumerate(plan["steps"]):
        add(
            world,
            "geom",
            type="box",
            name=f"rock{i}",
            size=f"{w} 1.98 .06",
            pos=f"{x} 0 {h - 0.06}",
            rgba=".46 .44 .39 1",
        )
    gate = add(world, "body", name="gate", pos=f"{GATE} -1.0 .97")
    add(
        gate,
        "joint",
        name="swing",
        type="hinge",
        axis="0 0 -1",
        range="0 1.7",
        damping=".05",
        stiffness=".08",
    )
    add(
        gate,
        "geom",
        name="rail",
        type="capsule",
        fromto="0 0 0 0 1.58 0",
        size=".026",
        mass=".18",
        rgba=".89 .31 .09 1",
    )
    for i, (x, heights) in enumerate(plan["portals"]):
        for j, (y, h) in enumerate(zip(LANES, heights)):
            name = f"flap{i}_{j}"
            body = add(world, "body", name=name, pos=f"{x} {y} 2.05")
            add(
                body,
                "joint",
                type="hinge",
                axis="0 -1 0",
                damping=".05",
                stiffness=".12",
            )
            length = 2.05 - h
            add(
                body,
                "geom",
                name=name,
                type="box",
                size=f".022 .585 {length / 2}",
                pos=f"0 0 {-length / 2}",
                mass=".26",
                rgba=".7 .36 .12 1",
            )
    panel = add(world, "body", name="terminal", pos=f"{PANEL} .2 .91")
    add(
        panel,
        "joint",
        name="switch",
        type="slide",
        axis="1 0 0",
        range="0 .29",
        damping="2",
        stiffness="15",
    )
    add(
        panel,
        "geom",
        name="receipt",
        type="box",
        size=".015 .24 .18",
        mass=".11",
        rgba=".03 .72 .68 1",
    )
    return xml
