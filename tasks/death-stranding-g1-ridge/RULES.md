# Five stops along a ridge

## Rules

[The beginner guide](https://kojimaproductions.jp/en/death-stranding-directors-cut-beginners-guide) describes route planning, loads and order-specific requirements. [Eastern Region tips](https://www.kojimaproductions.jp/en/DSTips) describe terrain, impacts, damage to contents and delivery terminals. The [trophy guide](https://www.playstationtrophies.org/game/death-stranding/guide/) distinguishes condition orders from quantity and speed challenges. We did not run a game build. No numerical damage formula, order layout, grade threshold or timing below is attributed to the commercial game.

| Source mechanic | Event and adaptation | Reason |
|---|---|---|
| Carry a load, beginner guide | Start standing with five free parcels restrained on a back rack. Remove the top one at each stop. | Changing load and balance without a packing menu |
| Study terrain, both developer guides | Walk via one of three passes and push an entry rail. Two ridges have movable overhead obstacles. Three have banked paths. | Contrast steep climbs with low headroom |
| Protect contents, Eastern Region tips | Each case striking a vane accumulates damage proportional to normal impulse. | A continuous measured proxy for impacts |
| Avoid falls, beginner guide | A fall or leaving the trail ends the trial. | Prevent bypasses and end unsafe attempts |
| Use delivery terminals, Eastern Region tips | The left hand moves the switch, allowing one physical release. A parcel must settle on the matching pad. | Separate authorization from the actual arrival of goods |
| Order condition, developer and trophy guides | Count parcels that arrive with damage at or below 10%. All five must qualify. | A strict, repeatable test of careful handling |

## Kept, changed, left out

The loaded walk, choice of route, condition and terminal interaction remain. V2 replaces one receipt for the whole stack with five separate receivers. The map, numeric route board, automatic rack and order are original. The stack starts loaded. We omit manual loading, grasping, weather, construction, enemies, recovery, vehicles, other players and likes. No other characters participate. We model contents damage from overhead strikes only. Falls end the run outright. Receiver impacts, vibration, wear and container damage are unscored.

## Scoring, start, and end

Start at zero with five undamaged cases. The adapted order score (`source_score`) counts accepted parcels, 0–5. It is a proxy for the condition order. The game's rank formula is unverified. The additional `benchmark_score` sums 100 minus damage percentage for every physically delivered case and divides by five. Undelivered items contribute zero. A damaged case can reach its pad and earn partial credit. The final verdict comes after the fifth delivery. Disabling `condition` changes only the verdict.

The script that omits the last hand press ends unconfirmed with four deliveries. Disabling `terminal` authorizes the rack at docking for all stops. The pads and physics still apply. A missed pad, fall, boundary violation or abandoned plan cannot complete the trial. A 150 s simulator watchdog is the only timeout. There is no reproduced game clock.

## Parameters

All values are benchmark choices. [Development notes](NOTES.md) describe measurements that informed them.

| Component | Units, thresholds and rationale |
|---|---|
| Load | Each parcel weighs 0.32–0.46 kg. Centers are spaced 144 mm vertically. A 0.28 kg frame supports five solver welds to the rack. A tie opens permanently on release. |
| Terrain | Stations every 10 m. Three lanes spaced 1.16 m apart. Each climb and descent runs 1.55 m horizontally. Rise varies up to 0.53 m. The final three ridges add a 0.022–0.052 rad cross slope of either sign. Steep alternatives can have protruding rocks. |
| Clearance | The first two center openings are 1.362–1.375 m above the crest. Higher side openings compete with steeper grades. The careful plan keeps a nominal 7 cm margin. Both plans minimize 2.32 per side excursion plus squared grade in units of six percentage points. The losing plan drops only the clearance constraint. |
| Damage | Integrate normal force per case and vane through each continuous contact. On separation add 120 percentage points per N s, capped at 100%. Compare each total against 10%. The scale separates direct strikes from light taps. |
| Switch | Dock within 0.35 m longitudinally and 0.24 m laterally. Require 10 mm displacement for 40 ms with left hand contact at trigger. Allow contact gaps of at most 24 ms while the switch stays depressed. |
| Unload | Open the top tie and apply a 60 ms ejector pulse to the parcel with the opposite force on the frame. Force equals parcel mass times (−31, 0, 27) m/s² in world axes. The mechanism is idealized. Gravity, collisions and friction determine the landing. No parcel pose is assigned after reset. |
| Receipt | Each 1.40 × 1.30 m pad is centered 1.39 m behind its switch station. Require center inside, pad contact, speed below 0.08 m/s and spin below 0.4 rad/s for 200 ms. Allow 2.1 s per release. |
| Safety | Pelvis height below 0.51 m or vertical projection of its up-axis below 0.55 signals a fall. A lateral offset beyond 1.87 m leaves the trail. |
