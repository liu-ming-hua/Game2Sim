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
    for r in official:
        name, seed = r["condition"], r["seed"]
        check = halves[r["plan"], seed, "condition" if name == "lose_rule_off" else ""]
        events = trace(name, seed)
        if check["end"] != events[-1]["event"] or check["completed"] != r["completed"]:
            raise ValueError(f"ending changed for {name} on seed {seed}")
        if int(check["accepted"]) != int(float(r["source_score"])):
            changes.append(
                f"{name} on seed {seed} ({r['source_score']} to {check['accepted']})"
            )
        if name == "lose" and events[:-1] != trace("lose_rule_off", seed)[:-1]:
            raise ValueError(f"mismatched counterfactual on seed {seed}")
        if name == "win":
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
        "Each row includes all 16 formal seeds, including incomplete runs. Columns give arithmetic means of trial values. Damage is averaged over the five original cases at termination. Failure can stop exposure early. Peak values are computed per trial before averaging. Work counts positive mechanical output across the G1 and rack actuators, divided by horizontal pelvis path length.",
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
        stats = [f"{mean(float(x[k]) for x in group):.3f}" for k in columns]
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
