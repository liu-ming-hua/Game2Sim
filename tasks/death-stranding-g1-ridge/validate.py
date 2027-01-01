"""Robustness checks independent of the official table."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.sim import play
from policies import plans


def highest(robot):
    while not robot.done:
        gaps = [h for h, _ in robot.board]
        robot.cross(gaps.index(max(gaps)))
        if robot.done:
            return
        robot.dock()
        robot.confirm()
        if not robot.collect():
            return


def run(job):
    if job[0] == "highest":
        _, policy, seed, off, step = job
        result = play(highest, seed, record=seed == 0)
        if seed == 0:
            Path("results/highest-0.jsonl").write_text(
                "".join(json.dumps(e) + "\n" for e in result["events"])
            )
    else:
        _, policy, seed, off, step = job
        result = play(getattr(plans, policy), seed, off, dt=step, record=False)
    return [
        job[0],
        policy,
        seed,
        ",".join(off),
        step,
        result["events"][-1]["event"],
        int(result["completed"]),
        result["source_score"],
        round(result["seconds"], 4),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    with open("results/trials.csv") as f:
        rows = list(csv.DictReader(f))
    jobs = [
        (
            "half_step",
            r["plan"],
            int(r["seed"]),
            ["condition"] if r["condition"] == "lose_rule_off" else [],
            0.001,
        )
        for r in rows
    ]
    jobs += [("held_out", "win", seed, [], 0.002) for seed in range(2000, 2016)]
    jobs += [
        ("terminal_off", "shortcut", seed, ["terminal"], 0.002) for seed in range(16)
    ]
    jobs += [("highest", "highest", seed, [], 0.002) for seed in range(16)]
    with (
        ProcessPoolExecutor(args.workers) as pool,
        open("results/validation.csv", "w", newline="") as out,
    ):
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "experiment",
                "plan",
                "seed",
                "off",
                "dt",
                "end",
                "completed",
                "accepted",
                "seconds",
            ]
        )
        for result in pool.map(run, jobs):
            writer.writerow(result)
            out.flush()


if __name__ == "__main__":
    main()
