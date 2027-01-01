# Ridge delivery with a Unitree G1

Carry five fragile cases past four overhead obstacles and hand-confirm the shipment at the far depot. A portal can clear the robot's head and still strike the top case. The condition order requires all five cases intact.

## Task

- [Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) covers the careful handling task in the Death Stranding catalog entry. [Rules and sources](RULES.md) describe the adaptation.
- [liu-ming-hua](https://github.com/liu-ming-hua) selected humanoid delivery, supplied the compute and directed the benchmark. Codex assisted with implementation and evaluation.
- Five scored sub-goals, one per case delivered intact. Three physical actions are loaded walking, pushing a swing rail and pressing the spring-loaded receipt switch by hand.

## Environment

MuJoCo 3.5.0 with a free-base 29-DoF G1 and five cases on compliant strap joints. Terrain heights, portal positions and the three lane clearances at each portal vary by seed. [Asset sources](ASSETS.md) include the pinned CPU locomotion policy. No model training is needed.

## Run it

Use Python 3.12 and Linux CPU from the repository root.

```bash
T=tasks/death-stranding-g1-ridge
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$T/env/fetch.py"
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/run_trials.py" "$T" --replay
python "$S/check_task.py" "$T" --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 48.52 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 48.26 | 3 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 48.26 | 3 | 60 |
| Shortcut | `shortcut` | 0/16 | 0 | 47.39 | 0 | 0 |
<!-- /results -->

## Work record

See [development notes](NOTES.md). Human review pending. No core team engineering help. No game build, real hardware or learned high-level agent was evaluated.
