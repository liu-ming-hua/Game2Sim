# Ridge delivery with a Unitree G1

Carry five fragile cases past four overhead obstacles and hand-confirm the shipment at the far depot. A portal can clear the robot's head and still strike the top case. The condition order requires all five cases intact.

## Task

- [Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) covers the careful handling task in the Death Stranding catalog entry. [Rules and sources](RULES.md) describe the adaptation.
- [liu-ming-hua](https://github.com/liu-ming-hua) selected humanoid delivery, supplied the compute and directed the benchmark. Codex assisted with implementation and evaluation.
- Five scored sub-goals, one per case delivered intact. Three physical actions are loaded walking, pushing a swing rail and pressing the spring-loaded receipt switch by hand.

## Environment

MuJoCo 3.5.0 with a free-base 29-DoF G1 and five cases on compliant strap joints. Terrain heights, portal positions and the three lane clearances at each portal vary by seed. [Asset sources](ASSETS.md) include the pinned CPU locomotion policy. No model training is needed.

### Policy interface

Add a function of one argument in [policies/plans.py](policies/plans.py). Invoke it by name with `python skills/game2sim/scripts/run_trials.py tasks/death-stranding-g1-ridge --try MY_PLAN --seeds 0`. The function calls tools until `robot.done` and returns nothing. Each trial resets from its seed.

- `robot.map` is a four-row clearance board, in meters rounded to centimeters, with columns left, center and right. The included plans use this public board. They have no access to the seed or a damage forecast.
- `robot.observe()` returns head RGB at 640 × 360, the clearance board, next portal index, nominal stack height, tripped indicators, elapsed seconds, delivery score and termination. Set `MUJOCO_GL=egl` for headless RGB on a machine with EGL. Do not use private fields.
- `robot.cross(lane)` selects 0, 1 or 2 at the next portal. Four calls take the robot through the ridge. `robot.dock()` approaches the receiving bay, `robot.confirm()` extends the left hand and `robot.wait(seconds)` holds a standing command. The clock runs inside tools and pauses during inference.

A frozen 50 Hz velocity policy drives torque-limited joints at a 2 ms physics step. The controller uses odometry and route geometry to follow a chosen lane. It can fail. The free base has no motion actuator. The entry rail opens on body contact. The terrain is shallow and rough, and the cases start loaded. Crossing four portals and one terminal transaction test clearance choice and careful handling. The task does not require manipulation of five loose boxes.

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

- Videos: [Successful delivery](https://github.com/liu-ming-hua/Game2Sim/blob/b4170863cbb24e3f8a8bf340ca825a15d0cb1cf3/win-0.mp4) and [damaged cargo](https://github.com/liu-ming-hua/Game2Sim/blob/b4170863cbb24e3f8a8bf340ca825a15d0cb1cf3/lose-0.mp4), both seed 0.
- [Full recordings](https://github.com/liu-ming-hua/Game2Sim/tree/b4170863cbb24e3f8a8bf340ca825a15d0cb1cf3/recordings) include all 16 winning runs and the filmed loss. Gzip JSON lines at 20 Hz plus event samples include actions, commands, joints, poses, cameras, contact pairs and points, score and events. The contact data come from the integration step. Replaying overwrites local recordings.
- [Layout scan](results/layouts.csv) covers 1000–1159. Development probes used 40–45, 48 and 90. The table uses 0–15. [Additional checks](results/validation.csv) include 16/16 wins on held-out seeds 2000–2015, 16/16 shortcut successes with terminal confirmation disabled, and identical endings and intact counts in 64 half-step tests. No seeds were dropped.

To repeat the extra tests and render films after replay, install FFmpeg and DejaVu fonts and run from the repository root. The main picture follows the porter. The inset shows the robot camera. Tinted indicators, frame trim, supports, trees and mountains are visual details. The final frame is held for two seconds.

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/death-stranding-g1-ridge --seeds 1000-1159
cd tasks/death-stranding-g1-ridge
python validate.py --workers 4
MUJOCO_GL=egl python film.py win
MUJOCO_GL=egl python film.py lose
```

## Work record

See [development notes](NOTES.md). Human hours were not logged. Contributor review of AI-assisted code and evidence is pending. No core team engineering help. No game build, real hardware or learned high-level agent was evaluated.
