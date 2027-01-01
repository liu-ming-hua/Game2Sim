# Five fragile cases across a ridge

## Rules

Sources consulted 2027-01-01 for Death Stranding, including Director's Cut. [Kojima Productions' beginner guide](https://kojimaproductions.jp/en/death-stranding-directors-cut-beginners-guide) covers loads, terrain and cargo-specific conditions. [Eastern Region tips](https://www.kojimaproductions.jp/en/DSTips) cover routes, equipment, damage to contents and terminals. The [trophy guide](https://www.playstationtrophies.org/game/death-stranding/guide/) distinguishes condition orders from quantity and speed challenges. No game build was run. No damage equation or level measurements are claimed as original game constants.

| Event | Source mechanic | Rule here and reason |
|---|---|---|
| Take the order | Load affects movement, beginner guide | Start with five cases already strapped on. Own order size. |
| Walk | Study terrain and protect cargo, both developer pages | Seek gaps with clearance for the entire stack. Physical weight, biped balance, uneven ground and obstacles determine contacts. |
| Strike a low obstacle | Impacts can harm contents, Eastern Region tips | A case crossing the impulse threshold once trips its shock indicator irreversibly. Own binary surrogate for contents damage. |
| Fall | A fall puts the load at risk, beginner guide | A fall ends the trial for safety. Own simplification. |
| Confirm delivery | Complete a delivery at a terminal, Eastern Region tips | Whole load in the receiving bay and hand operating the switch. Own physical counterpart to the delivery menu. |
| Grade | Condition matters, developer and trophy guides | Count delivered intact cases. This order requires all five intact by design. No claim that every source order requires zero damage. |

## Kept, changed, left out

Kept the loaded journey, route choice, cargo condition and terminal interaction. A compliant rack replaces inventory attachment. No object is welded to a hand. A delivery event transfers custody at the terminal. Loading, manual unloading, equipment building, vehicles, enemies, other players, container wear, rain, recovery and likes are outside this slice. The map and all fixtures are original.

## Scoring, start, and end

Start standing, zero deliveries. Source measure is intact items delivered, from zero to five. The additional benchmark score normalizes this to 100. Damaged goods still arrive. Turning off the condition requirement changes acceptance alone and preserves the damage trace. Walking away without confirming earns nothing. A 100 s simulator guard is the only timeout. The original order has no reproduced clock. Leaving the test area or falling is forbidden. No other characters.

## Parameters and counterfactuals

These numbers are design choices calibrated in [the development notes](NOTES.md). No timings are borrowed from a game recording.

| Mechanism | Physical event or boundary |
|---|---|
| Rack | Five 0.35 kg cases, each with a 12 mm fore-aft travel limit in either direction, 450 N/m stiffness and 6 N s/m damping. A 0.28 kg frame transmits the loads to the articulated torso. |
| Trail | The depot is 26 m forward. Seventeen raised slabs vary from 9 to 26 mm. The four portals each have one gap at least 1.72 m high. Low gaps vary from 1.365 to 1.390 m. The swinging entrance rail is pushed by walking contact. |
| Shock indicator | Integrate normal contact force at every physics step for each case and overhead vane separately. Reset the integral on separation. At 0.012 N s or more, count damage once per case. Contact with the supporting frame does not count. |
| Dock | Every case center must be in the receiving zone, 25.15–26.30 m along the trail and within 0.5 m of the centerline. Require left hand contact and at least 10 mm of switch travel for 40 continuous ms. |
| Failures | Pelvis below 0.51 m or its up-axis vertical component below 0.55 counts as a fall. Lateral deviation over 1.87 m leaves the trail. Returning early abandons a run. Stopping at the depot without the receipt is unconfirmed. |

The win chooses the largest posted gap at each portal. The loss takes the shortest center route. The condition ablation accepts damaged goods without changing their score. The shortcut stops at the depot, and turning off the terminal rule accepts delivery there. The two-second idle policy tests the entry point separately. All plans use the same controller. The source measure is the count of intact deliveries for this adapted order, not a reproduction of the commercial game's rank formula.
