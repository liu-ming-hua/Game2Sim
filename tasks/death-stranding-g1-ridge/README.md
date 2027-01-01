# Ridge relay with a Unitree G1

> **V6** · [Five paired camera views](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/five-passes.png) · [Win](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/win-0.mp4) · [Loss](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/lose-0.mp4) · [Fourth pass](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/clearance-0.mp4)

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

### Live view

The live G1 sensor and the chase camera draw the same course, from dispatch to the last receiver. Both use the same geometry, scanned materials, sun, shadows, ambient occlusion and sky. This [third departure frame](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/input-3.png) comes directly from the array used to choose a lane. A [separate bridge probe](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/reference-eyes-195.png) shows the approach at close range. The [earlier Cycles study](preview/README.md) provided the visual reference. The trial runs without Blender.

![Recorded RGB input before the third crossing](https://raw.githubusercontent.com/liu-ming-hua/Game2Sim/383ead06db7d628dcd514eab557b5c58e79ec601/input-3.png)

### Policy interface

Add a one-argument function in [policies/plans.py](policies/plans.py) and run `python skills/game2sim/scripts/run_trials.py tasks/death-stranding-g1-ridge --try MY_PLAN --seeds 0`. It calls the tools and returns nothing. The physics clock advances during actions. The planner knows the nominal station spacing and lane pattern, with calibrated camera pose and odometry. It receives no seeded map or clearance table.

- Call `robot.load()` once. It returns true after the G1 has supported the case, the rack has stowed it and the G1 has approached the swing rail. The single-palm experiment sets `single=True`.
- Call `robot.scan()` at departure for a 640 × 360 RGB image, axial depth in meters, focal length in pixels, camera rotation and origin. The [renderer](env/raster.py) writes both buffers in one pass. The skyline has a depth of 120 m. The [estimator](policies/vision.py) finds cyan posts above the road and orange vanes, then fits slopes to the depth points. A missing opening is represented by 9.99 m. An incomplete scan stops the plan.
- Read `robot.station` (0–4), `robot.height` (nominal height in m) and `robot.load_kg`. The optional `robot.observe()` provides the same camera data, approximate slopes, damage percentages, time, score and termination. The policy receives no segmentation masks or collision geometry.
- Call `robot.cross(lane, scan, speed, cruise, balance)` with the estimate returned by `estimate(robot.scan(), robot.station)`. Lane is 0, 1 or 2. Both speeds range from 0.4 to 1.25 m/s. Defaults are 0.91 with additional waist feedback. Then call `robot.dock()`, `robot.confirm()` and `robot.collect()`. Collection returns whether the parcel settled. An optional `early=True` releases before lowering. Stop on failure or `robot.done`. Use `robot.wait(seconds)` for standing.

## Run it

Use Python 3.12 on Linux with EGL and OpenGL 3.3. We tested NVIDIA hardware and Mesa llvmpipe on CPU. On Ubuntu the software renderer uses `libegl1`, `libegl-mesa0` and `libgl1-mesa-dri`. From the repository root run

```bash
T=tasks/death-stranding-g1-ridge
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$T/env/fetch.py"
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/run_trials.py" "$T" --replay --endings --only win --seeds 0
python "$S/run_trials.py" "$T" --replay --endings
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

In the [synchronized video](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/clearance-0.mp4), both plans see the same RGB-D sample. The winning plan takes the high side opening. The other plan ignores clearance only on leg four. At 81.312 s its head touches the center vane. Two cases remain below the head, and both plans finish with five accepted cases. The side view hides adjacent vanes and foreground posts. Compare the [winning trace](results/traces/win-0-0.jsonl) with the [fourth-only trace](results/ignore_fourth-0.jsonl).

Across all 64 paired layouts, the standard losing plan changes lanes on legs 1, 2 and 4 relative to the winner. The first two crossings damage the taller load. The fourth tests head clearance. Head contact by itself carries no direct penalty.

### Evidence and additional trials

- The [camera check](results/camera.csv) re-estimated every decision from recorded RGB-D and rendered the 80 winning observations again from their poses. On the original graphics backend every pixel and depth value matched. The [Mesa replay](results/mesa.csv) matched the endings and scores. See [notes](NOTES.md) for sensor differences. Omit `--endings` to require exact trace text.

- Videos include [two palms versus one](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/pickup-0.mp4), [successful delivery](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/win-0.mp4), [ignored clearance](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/lose-0.mp4), [single-hand failure](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/one_hand-0.mp4), [first handover comparison](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/handover-0.mp4), [premature release](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/early_release-0.mp4) and [fall on the steep route](https://github.com/liu-ming-hua/Game2Sim/blob/383ead06db7d628dcd514eab557b5c58e79ec601/highest-0.mp4). All show seed 0. Each delivery comparison freezes at receipt.
- [Recordings](https://github.com/liu-ming-hua/Game2Sim/tree/383ead06db7d628dcd514eab557b5c58e79ec601/recordings) cover every winning seed, the fourth-only comparison and all four filmed failures. Gzip JSON lines include poses, velocities, actions, controls, camera transforms, raw route samples, contacts, ties, rack angles, damage, events and scores at 20 Hz plus event samples. Replay replaces local files under `recordings/v6/`.
- The [comparison](results/comparison.md) summarizes [384 additional trials](results/validation.csv). Seeds 0–15 served development and formal acceptance. No seeds were used for training. Seeds 4000–4015 and 5000–5015 repeat earlier comparisons. We reserved 6000–6015 for V6 testing. On each additional set, all 16 wins finished, all 16 losses failed on condition and all 16 shortcuts lacked confirmation. Disabling terminal authorization allowed all 16 shortcuts. At 1 ms all 64 endings matched. On seed 1 both direct-route trials went from three to four accepted cases.
- In the [layout scan](results/layouts.csv) all 160 generated courses passed the geometry checks. [Load trials](results/probes.csv) and [landing trials](results/landings.csv) informed the controller and damage model.

The following analysis and video commands use exact trace comparisons. To reproduce the submitted films on a different renderer, use the archived recordings. Rendering requires FFmpeg, DejaVu fonts and EGL. The head view inset briefly shows the recorded policy input and estimated gaps and slopes after each scan. Gold marks the chosen route. Station housings, water, banks outside the road, surface trim, status lights and rail covers are decorative. The chase camera cuts away nearby posts, and the fall view cuts away the decorative bank. Each full video holds the final frame for two seconds.

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/death-stranding-g1-ridge --seeds 1000-1159
cd tasks/death-stranding-g1-ridge
python compare_replay.py
python camera_check.py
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

[Development notes](NOTES.md) include failures, design choices and the limits of the measurements. Human hours were not logged. The contributor reviewed V4 and the bridge study. The maintainer approved the visual direction. The V6 evidence was checked programmatically and by inspecting sampled frames. No core team engineering help. No commercial game build, real robot, articulated finger grasp or learned high-level planner was tested.
