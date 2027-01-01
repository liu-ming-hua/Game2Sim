# Ridge relay development notes

## Scope

[Proposal 28](https://github.com/primorLee/Game2Sim/issues/28) records the first, single-receiver design. The contributor requested a more demanding second iteration with humanoid balance and distinct deliveries. The original task remains available at commit 4250d55 in the fork. Both versions use the same task ID. The V2 branch replaces V1 in this folder. No upstream approval of the expanded scope is assumed.

## Engineering log

- An initial flat probe in V1 carried five 0.5 kg cases. Straight velocity commands alone were unreliable on 0.24 m rises over 1.5 m of run in V2 probes. Some trials failed to progress even without a fall. The new course combines gentler passes with deliberately difficult alternatives. The lane tracker uses lateral and heading feedback.
- V2 development used seeds 40–49. Five free bodies start with rack constraints and are released from the top down. Each station requires a separate left hand action. A 60 ms powered ejector clears the case below and applies an opposite force to the rack. Its force model omits actuator geometry and energy limits. This is assisted unloading. The robot never grasps a parcel.
- Holding the arm extended after pressing tipped the walker forward in early tests. In one first-stop probe on seed 41 the pelvis dropped below 0.2 m. Retracting immediately after the switch trips left the pelvis at about 0.785 m and landed the top case around x = 8.47 m. This informed the pad position and width.
- An uninterrupted-contact switch detector rejected 15 of 16 first attempts on seeds 40–47. The panel could stay depressed while the hand briefly separated. We allow a 24 ms contact gap, require continued travel and require contact at trigger. The next sweep missed the fourth switch on the direct route of seed 47, with a 72 mm lateral offset. Moving the panel from 0.370 to 0.329 m and centering earlier on approach fixed reach. The ten development seeds then reached all five pads for both plans.
- Early damage scaling of 500 percentage points per N s clipped multiple strikes to 100% on the first crossing of seed 41. Reducing the gain to 120 preserves variation. The 10% acceptance threshold and impact gain are design choices. The 150 s simulator guard allows substantial recovery time beyond the roughly 80 s measured on development runs. It does not distinguish the two main plans.
- A separate visual model adds numbered station canopies, rack details, indicator lights, road markings, rocks, trees and mountains. The external camera hides the nearest decorative support when needed. The head camera keeps it. After the visual pass all 64 rows matched those from the plain apparatus apart from code identifiers.

## Checks and limitations

- The 16 winning traces have five different delivery times each, one gate push and five hand presses. Each losing trace matches its rule-off counterpart through the last delivery. The final verdict changes. The shortcut omits the fifth press and keeps four accepted deliveries.
- The old highest-opening heuristic led to 11 falls and 5 departures from the trail across seeds 0–15. This is a transfer diagnostic, separate from the clearance ablation. Seed 0 reached the fall threshold at 5.916 s. Termination stops the simulation there.
- [Robustness results](results/validation.csv) include all 64 half-step runs. At 1 ms the ending matched every 2 ms run. On seed 5 the ordinary losing plan and its rule-off counterpart each delivered four acceptable cases instead of three. Exact damage and timing depend on contacts. This experiment supports the outcome comparison only.
- A clean local clone at 44ff028 with a fresh Python 3.12 environment fetched both dependencies and reproduced the 64 trials and traces. The idle plan abandoned at 2 s with zero score. All 11 task tests passed with assets. Python 3.9 and 3.13 without packages passed nine and skipped two physics tests each. No remote CI result is claimed.
- The route board is a simplified observation, and the scripted planner knows the cost model. Only the first two passes have moving vanes. The benchmark does not test perception-only routing, manual loading, arbitrary turns, severe weather, real packaging damage or a physical G1. Human review of AI-assisted code, videos and rule choices is pending. No human time estimates are inferred.
