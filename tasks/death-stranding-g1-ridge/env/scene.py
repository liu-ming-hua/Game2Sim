"""A five-stop ridge. Layout generation needs only the standard library."""

from math import atan, cos, sin
from random import Random
from xml.etree.ElementTree import SubElement as add

LANES = (1.16, 0.0, -1.16)
STOPS = (10.0, 20.0, 30.0, 40.0, 50.0)
DOCK = STOPS[-1]
GATE = 1.2
RUN = 1.55


def layout(seed):
    rng = Random(seed)
    masses = [round(rng.uniform(0.32, 0.46), 3) for _ in STOPS]
    paths = []
    portals = []
    for i, stop in enumerate(STOPS):
        x = round(stop - 5 + rng.uniform(-0.15, 0.15), 3)
        safe = rng.choice([0, 2])
        # A steep exposed path, a gentler switchback and a direct trail.
        rises = [round(rng.uniform(0.36, 0.51), 3)] * 3
        rises[1] = round(rng.uniform(0.055, 0.085) + i * 0.012, 3)
        rises[safe] = round(rng.uniform(0.065, 0.095) + i * 0.014, 3)
        if i >= 2:
            rises[1] = round(rng.uniform(0.38, 0.53), 3)
            rises[2 - safe] = round(rng.uniform(0.17, 0.25), 3)
        if i < 2:
            heights = [1.91] * 3
            heights[1] = round(rng.uniform(1.362, 1.375), 3)
            heights[safe] = round(rng.uniform(1.66, 1.78), 3)
            portals.append((x, heights))
        paths.append((x, rises))
    # Move the easiest pass into the middle on some of the open ridges.
    for i, (_, rises) in enumerate(paths[2:], 2):
        if rng.random() < 0.38 and i != 3:
            easiest = rises.index(min(rises))
            rises[1], rises[easiest] = rises[easiest], rises[1]
    banks = [0, 0] + [
        round(rng.choice([-1, 1]) * rng.uniform(0.022, 0.052), 4) for _ in range(3)
    ]
    fourth = paths[3]
    # On leg four the direct approach is easiest but too low for the head.
    # Keep the original moderate side ramp and move the rocks to the other side.
    rises = fourth[1]
    open_lane = rises.index(min(rises))
    rises[2 - open_lane] = rises[1]
    rises[1] = round(rises[open_lane] - 0.052, 3)
    late_gaps = [round(rng.uniform(1.19, 1.26), 3) for _ in range(3)]
    late_gaps[open_lane] = round(rng.uniform(1.64, 1.8), 3)
    ports = dict(enumerate(portals))
    ports[3] = (fourth[0], late_gaps)
    gravel = [[round(rng.uniform(0.009, 0.022), 4) for _ in range(4)] for _ in LANES]
    return {
        "version": 5,
        "bends": [round(rng.uniform(-0.18, 0.18), 3) for _ in STOPS],
        "gravel": gravel,
        "paths": paths,
        "portals": ports,
        "masses": masses,
        "banks": banks,
    }


def describe(seed):
    plan = layout(seed)
    problems = []
    for i, (x, rises) in enumerate(plan["paths"]):
        if abs(STOPS[i] - 5 - x) > 0.25:
            problems.append("short approach")
        if not any(
            r <= 0.16 and (i not in plan["portals"] or plan["portals"][i][1][j] >= 1.6)
            for j, r in enumerate(rises)
        ):
            problems.append("no gentle full-height route")
    rises = plan["paths"][3][1]
    gaps = plan["portals"][3][1]
    if gaps[rises.index(min(rises))] >= 1.34:
        problems.append("gentlest lane lacks a low opening on leg four")
    return {
        "objects": 5,
        "load_kg": round(sum(plan["masses"]), 3),
        "max_bank": max(map(abs, plan["banks"])),
        "max_rise_m": max(max(r) for _, r in plan["paths"]),
        "layout": plan,
        "problems": problems,
    }


def scene(seed):
    from env.porter import pack_xml

    plan = layout(seed)
    xml = pack_xml(plan["masses"])
    world = xml.find("worldbody")
    # The gap under the third crossing is real. Three narrow spans bridge it.
    mid = plan["paths"][2][0]
    for k, (left, right) in enumerate([(-6, mid - 1.31), (mid + 1.31, 57)]):
        add(
            world,
            "geom",
            name=f"road{k}",
            type="box",
            pos=f"{(left + right) / 2} 0 -.21",
            size=f"{(right - left) / 2} 2.02 .21",
            rgba=".43 .42 .34 1",
        )
    for i, (x, rises) in enumerate(plan["paths"]):
        for j, (y, h) in enumerate(zip(LANES, rises)):
            y += plan["bends"][i]
            for sign in [-1, 1]:
                add(
                    world,
                    "geom",
                    name=f"stripe{i}_{j}_{sign}",
                    type="box",
                    size=".025 .035 .095",
                    pos=f"{x} {y + sign * 0.35} {h + 0.08}",
                    rgba=".08 .78 .85 1",
                    contype="0",
                    conaffinity="0",
                )
            for s in (-1, 1):
                span = RUN if i != 4 else RUN + s * 0.23
                angle = s * atan(h / span)
                width = 0.37 if i == 2 else 0.579
                add(
                    world,
                    "geom",
                    type="box",
                    name=f"hill{i}_{j}_{s}",
                    size=f"{span / 2 / cos(angle)} {width} .045",
                    pos=f"{x + s * span / 2 + 0.045 * sin(angle)} {y} {h / 2 - 0.045 * cos(angle)}",
                    euler=f"{plan['banks'][i]} {angle} 0",
                    rgba=".44 .43 .38 1",
                )
            if i == 1:
                for k, rise in enumerate(plan["gravel"][j]):
                    dx = (k - 1.5) * 0.66
                    z = h * (1 - abs(dx) / RUN)
                    add(
                        world,
                        "geom",
                        name=f"shale{j}_{k}",
                        type="box",
                        pos=f"{x + dx} {y + (-1) ** k * 0.075} {z + rise - 0.033}",
                        size=".145 .36 .033",
                        euler=f".016 {atan(h / RUN) * (1 if dx > 0 else -1)} {(-1) ** k * 0.10}",
                        rgba=".33 .36 .36 1",
                    )
            if h > 0.3:
                for k in (-1, 1):
                    add(
                        world,
                        "geom",
                        name=f"stone{i}_{j}_{k}",
                        type="box",
                        size=".23 .42 .12",
                        pos=f"{x + k * 0.71} {y - k * 0.09} {h * 0.5}",
                        euler=f".08 {k * 0.22} .16",
                        rgba=".32 .37 .36 1",
                    )
    gate = add(world, "body", name="gate", pos=f"{GATE} -1 .97")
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
    for i, (x, heights) in plan["portals"].items():
        for j, (y, h) in enumerate(zip(LANES, heights)):
            y += plan["bends"][i]
            name = f"flap{i}_{j}"
            pivot = 2.12 + plan["paths"][i][1][j]
            body = add(world, "body", name=name, pos=f"{x} {y} {pivot}")
            add(
                body,
                "joint",
                type="hinge",
                axis="0 -1 0",
                damping=".05",
                stiffness=".12",
            )
            half = (2.12 - h) / 2
            add(
                body,
                "geom",
                name=name,
                type="box",
                size=f".022 .56 {half}",
                pos=f"0 0 {-half}",
                mass=".26",
                rgba=".7 .36 .12 1",
            )
    for i, x in enumerate(STOPS):
        add(
            world,
            "geom",
            name=f"mat{i}",
            type="box",
            size=".42 .343 .035",
            pos=f"{x - 0.36} -.80 .485",
            rgba=".07 .39 .42 1",
            priority="1",
            solref=".012 1",
        )
        panel = add(world, "body", name=f"terminal{i}", pos=f"{x + 0.11} .329 .78")
        add(
            panel,
            "joint",
            name=f"switch{i}",
            type="slide",
            axis="0 1 0",
            range="0 .32",
            damping="2",
            stiffness="15",
        )
        add(
            panel,
            "geom",
            name=f"receipt{i}",
            type="box",
            size=".22 .015 .19",
            mass=".11",
            rgba=".03 .72 .68 1",
        )
    return xml
