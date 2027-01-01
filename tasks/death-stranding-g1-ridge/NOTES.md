# Ridge relay development notes

## Scope and lineage

[Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) started with a single receiver and now covers the five-stop task. The previous versions remain available on the contributor's fork at 4250d55, 8cc2ea3 and cceed7e. V4 keeps the task ID and five-stop order. The expanded scope has no assumed maintainer approval.

## Loading the last case

The G1 starts with four cases on its back and one on a narrow pedestal. The feet, pelvis, rack and case remain dynamic. A joint torque controller compensates for gravity during standing. Mirrored inverse kinematics moves the rubber palms below the exposed sides of the box. Initial wrist alignment pitched the case forward under load. A small upward wrist target reduced the mismatch. The pedestal retracts after the rack picks up the case.

Each physics step during lifting checks the two normal forces separately. No hand constraint attaches to the case. The rack can close its top tie only after a sustained lift and pose check. The hook is an idealized solver restraint with a finite capture window. A telescoping slide lifts and retracts the load. The cable, covers and pedestal base are decorative. The takeoff table has an actuated collision surface. Gait metrics begin after stowing. The failed one-hand trials record the missed pickup and no travel damage. This experiment measures the outcome of a single scripted reach under a two-hand interlock. It cannot establish that all one-handed methods would drop this case.

## Seeing the path

The original entry rail occluded a crest marker in the first camera image. Approaching the rail before sampling exposes all three paths. Each leg now has a random lateral offset. A CPU pinhole sensor reads the nearest visible solid or marker per ray from the eye camera. It passes color and depth to the planner. Ideal odometry and calibrated extrinsics put the samples in a common frame. The planner detects paired cyan posts and orange vanes, fits local uphill planes, and estimates roughness from their residuals. The proximity of stones can bias the fitted grade. The exposed markers indicate the ridge position and have no collision response.

The reference policy still knows the three-lane template, nominal 10 m intervals, bridge index, which legs have overhead obstacles, the manifest and the order of stops. It uses one route scan per leg and closes the walking loop with odometry. It has no recovery behavior for missing markers. Color, depth, localization and lighting robustness outside the synthetic scene remain untested. Rendered replay includes the actual CPU sample at each decision. The separate shaded camera shows the surrounding scenery between decisions. Physics contact IDs refer to the undecorated model.

## Calibration and validation

- [Eighteen load probes](results/probes.csv) use a preloaded rack on an isolated six-meter track. With a 0.21 m rise and 0.72 m/s command neither load reached six meters within 15.2 s. The route controller uses 0.77 m/s as its minimum crossing command. A frozen 50 Hz gait network drives travel and the stations.
- The [drop probes](results/landings.csv) use a free 0.4 kg case on the receiver material. The 1 mm drop reached 0.137 m/s and an arrest impulse per mass near 0.259 m/s. This difference informed the 0.13 m/s support allowance. The vibration scale of 0.032 and the landing and strike penalties are benchmark choices without hardware calibration.
- The layout scan covered 1000–1159. Development and acceptance used 0–15. All 16 additional layouts 4000–4015 passed. The 64 plain trial traces and final traces agreed exactly. A JSON round trip initially changed pairs from tuples to arrays. The perception code now emits arrays directly.
- [Policy comparisons](results/comparison.md) include every run, clearance errors, transfer checks and all endings. Both direct-route conditions have identical events up to the verdict. Removing the terminal requirement lets all 16 shortcuts finish. Halving the integration step preserved every ending. Both direct-route trials on seed 1 accepted four cases instead of three.
- On seed 0 the controlled first landing reached 0.100 m/s and 0.83% damage. Opening the latch early gave 4.004 m/s and 100% damage. All 16 early releases failed the condition. Selecting the highest opening produced 13 falls and three trail departures. Extra waist feedback reduced average peak torso tilt but slightly increased mean damage. The V2-style heuristic uses the current measurements and dynamics. It and the constant-speed policy still passed all 16 trials.
- The camera and manipulation results concern simulation only. No physical G1 test, remote CI run or independent review is claimed.
- A clean local clone at 35998d6 installed the pinned dependencies and fetched the robot and policy. All 64 recorded outcomes and event traces replayed identically. The idle policy abandoned at 2 s. The folder passed the strict check and 14 unit tests. Python 3.9 and 3.13 without site packages each passed eleven tests and skipped three simulator tests.
