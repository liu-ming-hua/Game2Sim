"""Check a complete replay, including changes hidden by signed zero in JSON."""

import argparse
import csv
import gzip
import json
from pathlib import Path

from env.sim import LOGS


def compare(row, folder):
    condition = row["condition"]
    plan = "lose-condition" if condition == "lose_rule_off" else condition
    with gzip.open(folder / f"{plan}-{row['seed']}.jsonl.gz") as f:
        actual = [e for line in f for e in json.loads(line)["events"]]
    expected = [json.loads(s) for s in Path(row["trace_ref"]).read_text().splitlines()]
    differences = set()
    for a, b in zip(expected, actual, strict=True):
        if a["event"] == b["event"] == "route":
            left, right = a.pop("rgbd"), b.pop("rgbd")
            for key in left:
                if left[key] != right[key]:
                    differences.add(key)
                elif json.dumps(left[key]) != json.dumps(right[key]):
                    differences.add("signed_zero")
        if a != b:
            raise ValueError(
                f"{plan} seed {row['seed']} changed outside camera estimates: {a} vs {b}"
            )
    print(
        condition,
        row["seed"],
        actual[-1]["event"],
        "+".join(sorted(differences)) or "same",
        sep=",",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", type=Path, default=LOGS)
    args = parser.parse_args()
    print("condition,seed,ending,changed_sensor_fields")
    with open("results/trials.csv") as table:
        for row in csv.DictReader(table):
            compare(row, args.logs)
