# Ridge relay with a Unitree G1

Carry a tall stack over five ridges and leave one parcel at each receiver. A lane that clears the robot's head may hit its cargo, while the highest opening can lead onto rocks too steep for the loaded walker. Complete all five handovers with at most 10% damage per parcel.

## Task

- [Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) describes the original single-stop idea for Death Stranding. This second iteration separates the deliveries. [Rules and sources](RULES.md) explain the adaptation and its limits.
- [liu-ming-hua](https://github.com/liu-ming-hua) selected humanoid delivery, supplied compute and directed the benchmark. Codex assisted with implementation and evaluation.
- Five scored sub-goals require five distinct parcels to settle at five different stops. Three kinds of robot action are loaded walking, pushing a hinged entry rail and pressing a spring-loaded switch by hand. A powered rack releases the upper parcel at each stop.

## Environment

MuJoCo 3.5.0 simulates a free-base 29-DoF G1 over a 50 m course. The cases begin loaded and restrained by releasable constraints. Each release changes the carried mass and center of mass. A frozen 50 Hz locomotion policy drives torque-limited joints at a 2 ms physics step. Download [the assets](ASSETS.md) on CPU. No training is needed.

### Policy interface

Add a one-argument function in [policies/plans.py](policies/plans.py). Invoke it with `python skills/game2sim/scripts/run_trials.py tasks/death-stranding-g1-ridge --try MY_PLAN --seeds 0`. It calls the public tools and returns nothing. Each trial resets from its seed.

- Read `robot.station` (0–4), `robot.height` (nominal height in m) and `robot.board`. The board gives (clearance in m, uphill grade in percent) for left, center and right. A clearance of 9.99 denotes open sky. The public board is a map abstraction. It does not supply a safe route.
- `robot.observe()` returns 640 × 360 head RGB, the same board, station, nominal height, damage percentages from bottom to top, time, score and termination. Use `MUJOCO_GL=egl` for headless RGB. The scripted plans use the board. They do not use the camera, seed or private simulator state.
- Call `robot.cross(lane)` with 0, 1 or 2, then `robot.dock()`, `robot.confirm()` and `robot.collect()`. The last tool returns whether one parcel settled. Stop on failure or `robot.done`. Use `robot.wait(seconds)` for a standing command. The clock runs inside tools only.
- Motion tools use odometry and known lane geometry. They can fail. The walker has no base actuator. The hand operates the station switch, and the rack pushes a parcel onto the pad. Loading and finger grasping are outside this task.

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
| Winning plan | `win` | 16/16 | 0 | 79.37 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 78.94 | 3 | 85.44 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 78.94 | 3 | 85.44 |
| Shortcut | `shortcut` | 0/16 | 0 | 77.95 | 4 | 80 |
<!-- /results -->

- Videos show [five deliveries](https://github.com/liu-ming-hua/Game2Sim/blob/274d50ea146c352ee11ca74e9896c3ddcc2e86af/win-0.mp4), [damage on the direct route](https://github.com/liu-ming-hua/Game2Sim/blob/274d50ea146c352ee11ca74e9896c3ddcc2e86af/lose-0.mp4) and [a fall with the old clearance heuristic](https://github.com/liu-ming-hua/Game2Sim/blob/274d50ea146c352ee11ca74e9896c3ddcc2e86af/highest-0.mp4). All are seed 0. The fall is an extra diagnostic. Video indicators show the original stack from top to bottom.
- [Full recordings](https://github.com/liu-ming-hua/Game2Sim/tree/274d50ea146c352ee11ca74e9896c3ddcc2e86af/recordings) cover all 16 wins and both filmed failures. Gzip JSON lines contain actions, joint controls, pose, velocity, rack ties, camera transforms, contact pairs, contact points, events and score at 20 Hz plus event samples. Replays replace local logs in `recordings/v2/`.
- [Layout scan](results/layouts.csv) covers 1000–1159. [Additional tests](results/validation.csv) include 16/16 wins on held-out seeds 2000–2015 and 16/16 shortcut completions with terminal authorization disabled. Halving the step preserved all 64 endings. At seed 5, both direct-route trials changed from three to four accepted cases. Exact contact damage is sensitive to integration.
- Taking the highest opening alone led to 11 falls and 5 departures from the trail. These tests use the same physical skills as the main plans. All seeds are reported.

Run the extra tests and render the videos after replay with FFmpeg, DejaVu fonts and EGL installed. The main camera follows the robot and the inset shows its own view. Station housings, mountain scenery, markings, status colors and camera cutaways are cosmetic. The last frame holds for two seconds.

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/death-stranding-g1-ridge --seeds 1000-1159
cd tasks/death-stranding-g1-ridge
python validate.py --workers 4
MUJOCO_GL=egl python film.py win
MUJOCO_GL=egl python film.py lose
MUJOCO_GL=egl python film.py highest
```

## Work record

See [development notes](NOTES.md). Human hours were not logged. Contributor verification of the AI-assisted changes is pending. No core team engineering help. No game build, real robot or learned high-level planner was tested.
