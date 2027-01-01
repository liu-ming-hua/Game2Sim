# Ridge relay with a Unitree G1

Carry a tall load over five mountain passes. The highest opening can lead onto unstable ground, while an easy climb may leave too little headroom. Lower one case at each station and keep every case within the 10% damage allowance.

## Task

- [Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) described a single-stop Death Stranding adaptation. This third iteration uses five separate receivers, a suspended rack and impact-sensitive unloading. [Rules and sources](RULES.md) describe what is original to the benchmark.
- [liu-ming-hua](https://github.com/liu-ming-hua) chose the humanoid delivery task, supplied compute and directed the design. Codex assisted with code, experiments, documentation and rendering.
- Five scored sub-goals require five different parcels to settle at five different receivers. Three physical actions are loaded walking, pushing the entry rail and pressing the station switch with the left hand. The assisted rack transfers the top case sideways and lowers it until the pad supports it.

## Environment

MuJoCo 3.5.0 simulates a free-base 29-DoF G1 on a 50 m course. The cargo starts loaded. Spring-damped hinges let the rack sway. A frozen 50 Hz locomotion network drives torque-limited joints at a 2 ms physics step. The high-level plans use a route board and scripted tools. No training is needed. [Assets](ASSETS.md) are public.

| Leg | Challenge |
|---|---|
| Base camp | Clear a swinging rail, then compare headroom and grade at full load |
| Shale cut | Traverse raised stone slabs on the approach to a second low opening |
| River span | Follow a 0.74 m wide banked path over a gap |
| Low pass | Choose the high opening under the canopy |
| Summit post | Cross a short ascent and a longer descent before the last handover |

### Policy interface

Add a one-argument function in [policies/plans.py](policies/plans.py) and run `python skills/game2sim/scripts/run_trials.py tasks/death-stranding-g1-ridge --try MY_PLAN --seeds 0`. It calls the tools and returns nothing. Motion tools use odometry and known lane geometry. The physics clock advances inside tools.

- Read `robot.station` (0–4), `robot.height` (nominal height in m), `robot.board` (clearance in m and climb grade in percent for left, center and right) and `robot.surface` (roughness in mm, bank in degrees, path width in m and remaining payload in kg). The board uses 9.99 for open sky.
- `robot.observe()` adds 640 × 360 head RGB, depth in m, local slope estimates in degrees, bottom-to-top damage percentages, time, score and termination. Use `MUJOCO_GL=egl` for headless images. Slopes use depth and gravity in the head frame and can be noisy or unavailable behind obstacles. The default plans use the public board and surface data, without inspecting private state.
- Call `robot.cross(lane, speed, cruise, balance)` once per leg. Lane is 0, 1 or 2. Both speeds are in m/s from 0.4 to 1.25. Defaults are 0.91 with additional waist feedback enabled. Then call `robot.dock()`, `robot.confirm()` and `robot.collect()`. Collection returns whether the parcel settled. An optional `early=True` opens the latch before lowering. Stop on failure or `robot.done`. Use `robot.wait(seconds)` for a standing command.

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
| Winning plan | `win` | 16/16 | 0 | 105.66 | 5 | 99.22 |
| Losing plan | `lose` | 0/16 | 0 | 105.06 | 3.12 | 86.57 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 105.06 | 3.12 | 86.57 |
| Shortcut | `shortcut` | 0/16 | 0 | 101.61 | 4 | 79.41 |
<!-- /results -->

- Videos include the [first handover comparison](https://github.com/liu-ming-hua/Game2Sim/blob/f9850ed184cfa6a5d1b96718c12856a259d27e8b/handover-0.mp4), [successful delivery](https://github.com/liu-ming-hua/Game2Sim/blob/f9850ed184cfa6a5d1b96718c12856a259d27e8b/win-0.mp4), [insufficient clearance](https://github.com/liu-ming-hua/Game2Sim/blob/f9850ed184cfa6a5d1b96718c12856a259d27e8b/lose-0.mp4), [early release](https://github.com/liu-ming-hua/Game2Sim/blob/f9850ed184cfa6a5d1b96718c12856a259d27e8b/early_release-0.mp4) and [fall on the steep route](https://github.com/liu-ming-hua/Game2Sim/blob/f9850ed184cfa6a5d1b96718c12856a259d27e8b/highest-0.mp4). All show seed 0. The comparison freezes each side at its own receipt time. The last two full trials are extra diagnostics.
- [Full recordings](https://github.com/liu-ming-hua/Game2Sim/tree/f9850ed184cfa6a5d1b96718c12856a259d27e8b/recordings) cover 16 wins and all three filmed failures. Gzip JSON lines include poses, velocities, actions, control inputs, camera transforms, contacts, ties, measured rack angles, damage, events and score at 20 Hz plus event samples. The films display damage in top-to-bottom order. Replay replaces local files under `recordings/v3/`.
- The [comparison table](results/comparison.md) gives all policy results and physical metrics. [Additional tests](results/validation.csv) cover 224 trials. All 16 unseen layouts (4000–4015) succeeded. Disabling terminal authorization allowed all 16 shortcuts. At 1 ms all 64 endings matched, but seed 0 had three accepted parcels instead of four on both direct-route trials.
- In the [layout scan](results/layouts.csv) all 160 generated courses passed the geometry checks. [Load trials](results/probes.csv) and [landing trials](results/landings.csv) informed the controller and damage model.

Repeat the analysis and render the videos after replay using FFmpeg, DejaVu fonts and EGL. The camera follows the robot with a head view inset. Station housings, water, banks outside the road, surface trim, status lights and rail covers are decorative. The chase camera cuts away nearby posts, and the fall view cuts away the decorative bank. Each full video holds the final frame for two seconds.

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/death-stranding-g1-ridge --seeds 1000-1159
cd tasks/death-stranding-g1-ridge
python calibrate.py
python validate.py --workers 4
python report.py
export MUJOCO_GL=egl
for plan in win lose early_release highest
do
    python film.py "$plan"
done
python handover.py
```

## Work record

[Development notes](NOTES.md) include failures, design choices and the limits of the measurements. Human hours were not logged. Contributor verification of the AI-assisted work is pending. No core team engineering help. No commercial game build, real robot, manual grasping or learned high-level planner was tested.
