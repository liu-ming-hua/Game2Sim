"""Extra trials and physical measurements outside the official table."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.sim import play
from policies import plans

EXTRA = (
    "ignore_fourth",
    "one_hand",
    "fastest",
    "no_slowdown",
    "no_balance",
    "v2_policy",
    "early_release",
    "highest",
)
FILMED = ("early_release", "highest", "one_hand", "ignore_fourth")


def highest(robot):
    """Ignore steep terrain and select the highest opening as in V1."""
    from policies.vision import estimate

    if not robot.load():
        return
    while not robot.done:
        s = estimate(robot.scan(), robot.station)
        if s is None:
            return
        gaps = [h for h, _ in s["board"]]
        robot.cross(gaps.index(max(gaps)), s)
        if robot.done:
            return
        robot.dock()
        robot.confirm()
        if not robot.collect():
            return


def run(job):
    kind, policy, seed, off, step = job
    film = policy in FILMED and seed == 0
    result = play(
        highest if policy == "highest" else getattr(plans, policy),
        seed,
        off,
        dt=step,
        record=film,
    )
    events = result["events"]
    if film:
        Path(f"results/{policy}-0.jsonl").write_text(
            "".join(json.dumps(e) + "\n" for e in events)
        )
    if kind == "baseline":
        trace = Path(f"results/traces/{policy}-{seed}-0.jsonl")
        if events != [json.loads(s) for s in trace.read_text().splitlines()]:
            raise ValueError(f"baseline trace differs for {policy} seed {seed}")
    routes = [e for e in events if e["event"] == "route"]
    fourth = next((e for e in routes if e["station"] == 3), None)
    contacts = [
        e["obstacle"]
        for e in events
        if e["event"] == "head_contact" and e["station"] == 3
    ]
    return {
        "experiment": kind,
        "plan": policy,
        "seed": seed,
        "off": ",".join(off),
        "dt": step,
        "end": events[-1]["event"],
        "completed": int(result["completed"]),
        "accepted": result["source_score"],
        "seconds": round(result["seconds"], 4),
        "lanes": "-".join(str(e["lane"]) for e in routes),
        "leg4_gap_m": fourth["rgbd"]["board"][fourth["lane"]][0] if fourth else "",
        "leg4_head_contact": ",".join(contacts),
        **result["metrics"],
        "delivered": sum(e["event"] == "delivered" for e in events),
        "max_landing_m_s": max(
            (e["speed_m_s"] for e in events if e["event"] == "landing"), default=""
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    with open("results/trials.csv") as f:
        rows = list(csv.DictReader(f))
    jobs = [("baseline", p, s, [], 0.002) for p in ["win", "lose"] for s in range(16)]
    jobs += [("ablation", p, s, [], 0.002) for p in EXTRA for s in range(16)]
    # Repeat both earlier comparison sets and hold out 16 additional layouts for V6.
    for group, start in (("held_out", 4000), ("v5", 5000), ("fresh", 6000)):
        jobs += [
            (group, policy, seed, [], 0.002)
            for seed in range(start, start + 16)
            for policy in ("win", "lose", "shortcut")
        ]
    jobs += [("terminal_off", "shortcut", s, ["terminal"], 0.002) for s in range(16)]
    jobs += [
        (
            "half_step",
            r["plan"],
            int(r["seed"]),
            ["condition"] if r["condition"] == "lose_rule_off" else [],
            0.001,
        )
        for r in rows
    ]
    with (
        ProcessPoolExecutor(args.workers) as pool,
        open("results/validation.csv", "w", newline="") as f,
    ):
        writer = None
        for row in pool.map(run, jobs):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            f.flush()


if __name__ == "__main__":
    main()
