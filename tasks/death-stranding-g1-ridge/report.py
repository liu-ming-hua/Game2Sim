"""Summarize every policy comparison and check the paired final judgments."""

import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent / "results"


def trace(name, seed):
    return [
        json.loads(line)
        for line in (ROOT / f"traces/{name}-{seed}-0.jsonl").read_text().splitlines()
    ]


def clearance_report(rows):
    """Compare actual scan decisions and contact events across paired layouts."""
    lines = [
        "## Fourth pass and additional layouts",
        "",
        "Lane numbers run from left (0) to right (2). Each row in [validation.csv](validation.csv) includes the five lane decisions where available, the selected fourth gap from the RGB-D scan and the name of any vane that touched the head on that leg. Seeds 4000–4015 repeat the V4 comparison set. Seeds 5000–5015 repeat the V5 set. Seeds 6000–6015 were first played after freezing the V6 renderer and policies.",
        "",
        "| Seeds | Plan | Completed | Ending | Leg 4 head contacts (trials) |",
        "|---|---|---|---|---|",
    ]
    for group, start in (
        ("baseline", 0),
        ("held_out", 4000),
        ("v5", 5000),
        ("fresh", 6000),
    ):
        plans = ["win", "lose", "ignore_fourth" if group == "baseline" else "shortcut"]
        selected = {}
        for plan in plans:
            kind = "ablation" if plan == "ignore_fourth" else group
            runs = [r for r in rows if r["experiment"] == kind and r["plan"] == plan]
            if sorted(int(r["seed"]) for r in runs) != list(range(start, start + 16)):
                raise ValueError(f"incomplete {group} group for {plan}")
            selected[plan] = {r["seed"]: r for r in runs}
            endings = Counter(r["end"] for r in runs)
            expected_end = {"lose": "condition_failed", "shortcut": "unconfirmed"}.get(
                plan, "order_complete"
            )
            if set(endings) != {expected_end} or any(
                int(r["completed"]) != (expected_end == "order_complete") for r in runs
            ):
                raise ValueError(f"unexpected ending for {plan} in {group}: {endings}")
            detail = ", ".join(f"{n} × `{end}`" for end, n in sorted(endings.items()))
            contacts = sum(bool(r["leg4_head_contact"]) for r in runs)
            done = sum(int(r["completed"]) for r in runs)
            lines.append(
                f"| {start}–{start + 15} | `{plan}` | {done}/16 | {detail} | {contacts}/16 |"
            )
        for seed, win in selected["win"].items():
            reference = win["lanes"].split("-")
            for plan in plans:
                r = selected[plan][seed]
                lanes = r["lanes"].split("-")
                expected = {
                    "win": [],
                    "lose": [1, 2, 4],
                    "ignore_fourth": [4],
                    "shortcut": [],
                }[plan]
                if (
                    len(lanes) != 5
                    or [
                        i + 1
                        for i, (a, b) in enumerate(zip(reference, lanes))
                        if a != b
                    ]
                    != expected
                ):
                    raise ValueError(f"unexpected route for {plan} on seed {seed}")
                low = plan in ("lose", "ignore_fourth")
                if (float(r["leg4_gap_m"]) < 1.41) != low or r["leg4_head_contact"] != (
                    f"flap3_{lanes[3]}" if low else ""
                ):
                    raise ValueError(
                        f"check the fourth clearance on seed {seed} for {plan}"
                    )
    return lines + [
        "",
        "Across all four groups, win and lose took different lanes on legs 1, 2 and 4. The fourth-only ablation changed just the fourth lane. At that point two cases remain below head height. The vane touched the head in every fourth-only run, yet all five cases still qualified. This isolates the effect on route choice and physical clearance. Head contact carries no direct penalty. The earlier cargo strikes account for the losing verdict.",
    ]


def main():
    with (ROOT / "validation.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (ROOT / "trials.csv").open() as f:
        official = list(csv.DictReader(f))
    halves = {
        (x["plan"], x["seed"], x["off"]): x
        for x in rows
        if x["experiment"] == "half_step"
    }
    changes = []
    lifts = []
    peak_damage = {"win": [], "lose": []}
    center_errors = []
    gap_errors = []
    from env.scene import layout

    for r in official:
        name, seed = r["condition"], r["seed"]
        check = halves[r["plan"], seed, "condition" if name == "lose_rule_off" else ""]
        events = trace(name, seed)
        if [e["link"] for e in events if e["event"] == "push_gate"] != [
            "torso_collision"
        ]:
            raise ValueError(f"unexpected entry rail contact on {name} seed {seed}")
        if check["end"] != events[-1]["event"] or check["completed"] != r["completed"]:
            raise ValueError(f"ending changed for {name} on seed {seed}")
        if int(check["accepted"]) != int(float(r["source_score"])):
            changes.append(
                f"{name} on seed {seed} ({r['source_score']} to {check['accepted']})"
            )
        if name == "lose" and events[:-1] != trace("lose_rule_off", seed)[:-1]:
            raise ValueError(f"mismatched counterfactual on seed {seed}")
        if name in peak_damage:
            peak_damage[name].append(
                max(e["damage_pct"] for e in events if e["event"] == "delivered")
            )
        if name == "win":
            if [e["station"] for e in events if e["event"] == "press"] != list(
                range(5)
            ):
                raise ValueError(f"missing terminal press on seed {seed}")
            terrain = layout(int(seed))
            lift, stow = events[:2]
            if (
                lift["event"] != "two_hand_lift"
                or stow["event"] != "stowed"
                or lift["rise_m"] < 0.085
                or lift["error_m"] > 0.009
                or lift["support_s"] < 0.2
                or min(lift["normal_n"]) < 0.5
            ):
                raise ValueError(f"unsupported pickup for seed {seed}")
            lifts.append(lift)
            routes = [e for e in events if e["event"] == "route"]
            if [e["station"] for e in routes] != list(range(5)):
                raise ValueError("missing scan")
            for i, route in enumerate(routes):
                measure = route["rgbd"]
                center_errors.append(abs(measure["center"] - terrain["bends"][i]))
                if i in terrain["portals"]:
                    actual = terrain["portals"][i][1]
                    gap_errors.extend(
                        abs(reading[0] - target)
                        for reading, target in zip(measure["board"], actual)
                    )
            deliveries = [e for e in events if e["event"] == "delivered"]
            if len(deliveries) != 5 or any(
                len({e[k] for e in deliveries}) != 5 for k in ("t", "case", "station")
            ):
                raise ValueError(f"missing independent deliveries on seed {seed}")
    columns = [
        "seconds",
        "distance_m",
        "mean_damage_pct",
        "tilt_deg",
        "sway_deg",
        "peak_filtered_m_s2",
        "positive_j_m",
    ]
    out = [
        "# Policy comparisons",
        "",
        "Each row includes all 16 formal seeds, including incomplete runs. Columns give arithmetic means of trial values. Damage is averaged over the five original cases at termination. Failure can stop exposure early. Peak values are computed per trial before averaging. Work counts positive mechanical output across the G1 and rack actuators, divided by horizontal pelvis path length after stowing. The external table is excluded. Tilt and acceleration are sampled only during gait control. A failed pickup has no gait samples or cost per meter.",
        "",
        "| Policy | Success | Falls | Time (s) | Path (m) | Damage (%) | Peak torso tilt (°) | Peak harness angle (°) | Peak filtered acceleration (m/s²) | Work (J/m) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    main_rows = [x for x in rows if x["experiment"] in ("baseline", "ablation")]
    outcomes = []
    for plan in dict.fromkeys(r["plan"] for r in main_rows):
        group = [x for x in main_rows if x["plan"] == plan]
        if sorted(int(x["seed"]) for x in group) != list(range(16)):
            raise ValueError(plan)
        ends = Counter(x["end"] for x in group)
        stats = [
            f"{mean(float(x[k]) for x in group):.3f}"
            if all(x[k] for x in group)
            else "—"
            for k in columns
        ]
        out.append(
            "| "
            + " | ".join(
                [f"`{plan}`", f"{ends['order_complete']}/16", str(ends["fall"]), *stats]
            )
            + " |"
        )
        outcomes.append(
            f"- `{plan}` produced "
            + ", ".join(f"{n} × `{event}`" for event, n in sorted(ends.items()))
            + "."
        )
    out += [
        "",
        "## Endings",
        "",
        *outcomes,
        "",
        *clearance_report(rows),
        "",
        f"On seeds 0–15 the highest delivered damage in any win was {max(peak_damage['win']):.4f}%. In each losing run at least one case had {min(peak_damage['lose']):.4f}% damage or more. The benchmark threshold is 10%.",
        "",
        "## Dispatch and perception",
        "",
        f"The torso made the first rail contact in all {len(official)} official trials. Each winning trace contains a two-palm lift, five crossings and five terminal presses.",
        "",
        f"Across {len(lifts)} winning pickups, the case rose {min(x['rise_m'] for x in lifts) * 100:.2f}–{max(x['rise_m'] for x in lifts) * 100:.2f} cm before latching. Both palms sustained more than 0.5 N each for at least {min(x['support_s'] for x in lifts):.3f} s above the lift threshold. Maximum latch error was {max(x['error_m'] for x in lifts) * 1000:.2f} mm.",
        "",
        f"Mean absolute error against the generated course was {mean(center_errors) * 100:.2f} cm for {len(center_errors)} lateral offsets and {mean(gap_errors) * 100:.2f} cm for {len(gap_errors)} clearance readings. The largest clearance error was {max(gap_errors) * 100:.2f} cm. This offline check has access to the map. The lane selector receives only measurements.",
        "",
        "## Time step",
        "",
        f"All {len(official)} endings matched at 1 ms. Changes in accepted counts included "
        + (", ".join(changes) if changes else "none")
        + ".",
        "",
    ]
    (ROOT / "comparison.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
