# Ridge relay development notes

## Scope and lineage

[Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) started with a single receiver and now covers the five-stop task. The previous versions remain available on the contributor's fork at 4250d55, 8cc2ea3, cceed7e, 033a43e and 5246f19. V6 keeps the task ID and five-stop order. The [maintainer requested](https://github.com/primorLee/Game2Sim/issues/28#issuecomment-8280381309) the bridge study’s visual treatment along the full route and in the live camera.

## V6 camera and replay

The old CPU sensor drew an isolated trail against black. A single EGL renderer now draws the whole course for the policy, optional observations and chase footage. It writes color and axial depth together. The same meshes, textures, lighting and shadows are visible from the head and chase cameras. The replay inset shows the recorded decision image. Static water, simpler vegetation and baked distant mountains keep the live scene lighter than the offline bridge study. The foreground cutaways in the chase footage never affect a scan.

Cyan water introduced false trail markers. The estimator uses reconstructed height to exclude the stream and checks for visible road samples before fitting a plane. The [camera audit](results/camera.csv) runs the estimator on all five recorded scans from all 16 winning trials. It also draws each scan again from the logged pose. On the original NVIDIA backend all 80 RGB and depth arrays matched exactly, as did the estimates.

A clean Python 3.12 clone at 7221141 fetched the robot and policy and replayed the 64 formal trials. All event traces matched on the NVIDIA A800. One winning seed-zero replay took 18.7 s after setup on a Xeon Platinum 8358P with that GPU. The idle plan abandoned after 2 s of simulated time.

We repeated all 64 on Mesa llvmpipe (LLVM 15) with software EGL. All scores, lane choices and endings matched. Of the [64 comparisons](results/mesa.csv), 30 matched exactly, 24 differed only in the sign of zero and ten had numerical differences in the clearance/grade table or roughness. All differences were confined to RGB-D estimates. To reproduce the software check on this host, set the following before running the README replay with `--endings` and then run `python compare_replay.py` in the task folder. Replays overwrite local recordings.

```bash
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json
export LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless
```

## V5 review changes

The V4 traces showed the same fourth lane for win and lose on all 16 seeds. Moving the high opening to the next steeper ramp alone removed the required gentle, full-height path on all 160 scanned layouts. V5 keeps a moderate outer route open, assigns the rocks to the opposite side and lowers the center rise by 52 mm relative to the open route. The generator consumes the same random draws. All 182 recorded winning seed-zero poses in the 54–63 s bridge preview interval match V4.

The extra policy `ignore_fourth` skips just one clearance filter. All 16 paired trials switched lanes only on leg four. All 16 had head contact and all five parcels still qualified. The new event records the first contact with each vane. The scoring code is unchanged. The 10% tolerance and all-five requirement are benchmark choices. The entry rail opened through torso contact in all 64 official trials. Walking includes that contact.

The optional shaded observation test runs before and after loading. It checks color, depth, slope estimates, state fields and invariance of positions, velocities and the simulation clock. Set `MUJOCO_GL=egl` on a headless host.

## Loading the last case

The G1 starts with four cases on its back and one on a narrow pedestal. The feet, pelvis, rack and case remain dynamic. A joint torque controller compensates for gravity during standing. Mirrored inverse kinematics moves the rubber palms below the exposed sides of the box. Initial wrist alignment pitched the case forward under load. A small upward wrist target reduced the mismatch. The pedestal retracts after the rack picks up the case.

Each physics step during lifting checks the two normal forces separately. No hand constraint attaches to the case. The rack can close its top tie only after a sustained lift and pose check. The hook is an idealized solver restraint with a finite capture window. A telescoping slide lifts and retracts the load. The cable, covers and pedestal base are decorative. The takeoff table has an actuated collision surface. Gait metrics begin after stowing. The failed one-hand trials record the missed pickup and no travel damage. This experiment measures the outcome of a single scripted reach under a two-hand interlock. It cannot establish that all one-handed methods would drop this case.

## Seeing the path

The original entry rail occluded a crest marker in the first camera image. Approaching the rail before sampling exposes all three paths. Each leg now has a random lateral offset. A calibrated head camera passes color and depth to the planner. Ideal odometry and calibrated extrinsics put the samples in a common frame. The planner detects paired cyan posts and orange vanes, fits local uphill planes, and estimates roughness from their residuals. The proximity of stones can bias the fitted grade. The exposed markers indicate the ridge position and have no collision response.

The reference policy still knows the three-lane template, nominal 10 m intervals, bridge index, which legs have overhead obstacles, the manifest and the order of stops. It uses one route scan per leg and closes the walking loop with odometry. It has no recovery behavior for missing markers. Color, depth, localization and lighting robustness outside the synthetic scene remain untested. Physics contact IDs refer to the undecorated model.

## Calibration and validation

- [Eighteen load probes](results/probes.csv) use a preloaded rack on an isolated six-meter track. With a 0.21 m rise and 0.72 m/s command neither load reached six meters within 15.2 s. The route controller uses 0.77 m/s as its minimum crossing command. A frozen 50 Hz gait network drives travel and the stations.
- The [drop probes](results/landings.csv) use a free 0.4 kg case on the receiver material. The 1 mm drop reached 0.137 m/s and an arrest impulse per mass near 0.259 m/s. This difference informed the 0.13 m/s support allowance. The vibration scale of 0.032 and the landing and strike penalties are benchmark choices without hardware calibration.
- The layout scan covered 1000–1159. Development and acceptance used 0–15. No policy was trained here. The comparison set 4000–4015 had already been inspected in V4. The generator and controller were committed at 23faaa5 before the first V5 trials on 5000–5015. We froze the V6 simulator and planner at 991e140 before testing 6000–6015. All 48 additional layouts ran win, lose and shortcut in V6. See [all results](results/validation.csv).
- [Policy comparisons](results/comparison.md) include every run, clearance errors, transfer checks and all endings. Both direct-route conditions have identical events up to the verdict. Removing the terminal requirement lets all 16 shortcuts finish. Halving the integration step preserved every ending. Both direct-route trials on seed 1 accepted four cases instead of three.
- On seed 0 the controlled first landing reached 0.101 m/s and 0.846% damage. Opening the latch early gave 4.005 m/s and 100% damage. All 16 early releases failed the condition. Selecting the highest opening produced 13 falls and three trail departures. Extra waist feedback reduced average peak torso tilt but slightly increased mean damage. The V2-style heuristic uses the current measurements and dynamics. It and the constant-speed policy still passed all 16 trials.
- All results come from simulation. Hardware transfer and independent reproduction remain unverified.
