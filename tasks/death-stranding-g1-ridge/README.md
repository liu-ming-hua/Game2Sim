# Ridge relay with a Unitree G1

> **V5** · [Bridge preview and reproduction](preview/README.md) · [Images and film](https://github.com/liu-ming-hua/Game2Sim/tree/2c73265e7e598ec6b6de2cef74a14492cb92093c). The offline visual study covers the bridge. The full scored runs use MuJoCo.

Lift a free case with both palms and carry a tall load over five mountain passes. The highest opening can lead onto unstable ground, while an easy climb may leave too little headroom. Lower one case at each station and keep every case within the 10% damage allowance.

## Task

- [Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) originally described a single-stop Death Stranding adaptation. The updated proposal covers five deliveries, two-handed intake and camera-guided route choice. [Rules and sources](RULES.md) describe what is original to the benchmark.
- [liu-ming-hua](https://github.com/liu-ming-hua) chose the humanoid delivery task, supplied compute and directed the design. Codex assisted with code, experiments, documentation and rendering.
- Five scored sub-goals require five different parcels to settle at five different receivers. The G1 performs **three kinds of physical action**. It scoops up the last case with both palms, walks under load and presses each station switch with its left hand.
- The torso pushes the entry rail during walking. We count `push_gate` as incidental contact within that action. The powered rack handles stowage, transfer and lowering automatically. Neither adds an action type.

## Environment

MuJoCo 3.5.0 simulates a free-base 29-DoF G1 on a 50 m course. Four cases start on the rack. A fifth rests on a pedestal. A standing torque controller with mirrored arm inverse kinematics lifts it into the pickup window. A powered boom then carries it overhead. Spring-damped hinges let the rack sway. A frozen 50 Hz locomotion network drives torque-limited joints at a 2 ms physics step. A scripted planner measures colored trail markers, uphill surfaces and overhead vanes from a head-mounted RGB-D sensor. No training is needed. [Assets](ASSETS.md) are public.

| Leg | Challenge |
|---|---|
| Base camp | Clear a swinging rail, then compare headroom and grade at full load |
| Shale cut | Traverse raised stone slabs on the approach to a second low opening |
| River span | Follow a 0.74 m wide banked path over a gap |
| Low pass | Leave the gentlest lane to clear a low vane with the G1’s head |
| Summit post | Cross a short ascent and a longer descent before the last handover |

### Policy interface

Add a one-argument function in [policies/plans.py](policies/plans.py) and run `python skills/game2sim/scripts/run_trials.py tasks/death-stranding-g1-ridge --try MY_PLAN --seeds 0`. It calls the tools and returns nothing. The physics clock advances during actions. The planner knows the nominal station spacing and lane pattern, with calibrated camera pose and odometry. It receives no seeded map or clearance table.

- Call `robot.load()` once. It returns true after the G1 has supported the case, the rack has stowed it and the G1 has approached the swing rail. The single-palm experiment sets `single=True`.
- Call `robot.scan()` at each departure for a 320 × 180 pinhole image with RGB, metric depth, focal length, orientation and origin. The CPU ray sensor sees unlit model colors with occlusion. Decorative scenery and transparent collision shells are excluded. [Vision code](policies/vision.py) estimates the crest, lateral offset, gap, uphill grade, bank and surface residuals. An incomplete scan stops the plan. Open sky is coded as 9.99 m.
- Read `robot.station` (0–4), `robot.height` (nominal height in m) and `robot.load_kg`. The optional `robot.observe()` provides a separate 640 × 360 shaded view, depth, approximate slopes, damage percentages, time, score and termination. Use `MUJOCO_GL=egl` for this view on a headless host.
- Call `robot.cross(lane, scan, speed, cruise, balance)` with the estimate returned by `estimate(robot.scan(), robot.station)`. Lane is 0, 1 or 2. Both speeds range from 0.4 to 1.25 m/s. Defaults are 0.91 with additional waist feedback. Then call `robot.dock()`, `robot.confirm()` and `robot.collect()`. Collection returns whether the parcel settled. An optional `early=True` releases before lowering. Stop on failure or `robot.done`. Use `robot.wait(seconds)` for standing.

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
MUJOCO_GL=egl python "$S/check_task.py" "$T" --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 113.27 | 5 | 99.21 |
| Losing plan | `lose` | 0/16 | 0 | 112.43 | 3 | 86.29 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 112.43 | 3 | 86.29 |
| Shortcut | `shortcut` | 0/16 | 0 | 109.21 | 4 | 79.4 |
<!-- /results -->

### Fourth pass

In the [synchronized video](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/clearance-0.mp4), both plans see the same RGB-D sample. The winning plan takes the high side opening. The other plan ignores clearance only on leg four. At 80.802 s its head touches the center vane. Two cases remain below the head, and both plans finish with five accepted cases. The side view hides adjacent vanes and foreground posts. Compare the [winning trace](results/traces/win-0-0.jsonl) with the [fourth-only trace](results/ignore_fourth-0.jsonl).

Across all 48 paired layouts, the standard losing plan changes lanes on legs 1, 2 and 4 relative to the winner. The first two crossings damage the taller load. The fourth tests head clearance. Head contact by itself carries no direct penalty.

### Evidence and additional trials

- Videos include [two palms versus one](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/pickup-0.mp4), [successful delivery](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/win-0.mp4), [ignored clearance](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/lose-0.mp4), [single-hand failure](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/one_hand-0.mp4), [first handover comparison](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/handover-0.mp4), [premature release](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/early_release-0.mp4) and [fall on the steep route](https://github.com/liu-ming-hua/Game2Sim/blob/e46b1cb2f99336876a83261dd7531c993d523a4c/highest-0.mp4). All show seed 0. Each delivery comparison freezes at receipt.
- [Recordings](https://github.com/liu-ming-hua/Game2Sim/tree/e46b1cb2f99336876a83261dd7531c993d523a4c/recordings) cover every winning seed, the fourth-only comparison and all four filmed failures. Gzip JSON lines include poses, velocities, actions, controls, camera transforms, raw route samples, contacts, ties, rack angles, damage, events and scores at 20 Hz plus event samples. Replay replaces local files under `recordings/v5/`.
- The [comparison](results/comparison.md) summarizes [336 additional trials](results/validation.csv). Seeds 0–15 served development and formal acceptance. No seeds were used for training. Seeds 4000–4015 repeat the V4 comparison set. Seeds 5000–5015 were withheld until V5 testing. On each additional set, all 16 wins finished, all 16 losses failed on condition and all 16 shortcuts lacked confirmation. Disabling terminal authorization allowed all 16 shortcuts. At 1 ms all 64 endings matched. On seed 1 both direct-route trials went from three to four accepted cases.
- In the [layout scan](results/layouts.csv) all 160 generated courses passed the geometry checks. [Load trials](results/probes.csv) and [landing trials](results/landings.csv) informed the controller and damage model.

Repeat the analysis and render the videos after replay using FFmpeg, DejaVu fonts and EGL. The head view inset briefly shows the recorded, unlit color sample and estimated gaps and slopes after each scan. Gold marks the chosen route. Station housings, water, banks outside the road, surface trim, status lights and rail covers are decorative. The chase camera cuts away nearby posts, and the fall view cuts away the decorative bank. Each full video holds the final frame for two seconds.

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/death-stranding-g1-ridge --seeds 1000-1159
cd tasks/death-stranding-g1-ridge
python calibrate.py
python validate.py --workers 4
python report.py
export MUJOCO_GL=egl
for plan in win lose early_release highest one_hand
do
    python film.py "$plan"
done
python handover.py
python clearance.py
```

## Work record

[Development notes](NOTES.md) include failures, design choices and the limits of the measurements. Human hours were not logged. The contributor reviewed V4. The V5 changes await human review. No core team engineering help. No commercial game build, real robot, articulated finger grasp or learned high-level planner was tested.
