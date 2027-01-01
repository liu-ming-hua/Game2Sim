# Five stops along a ridge

## Rules

[The beginner guide](https://kojimaproductions.jp/en/death-stranding-directors-cut-beginners-guide) describes route planning, loads and order-specific requirements. [Eastern Region tips](https://www.kojimaproductions.jp/en/DSTips) describe terrain, impacts, damage to contents and delivery terminals. The latter guide states, “The condition of your cargo will primarily affect your delivery rating.” This supports a rating effect. We chose the 10% per-case threshold and the requirement that all five cases qualify for this benchmark. We did not run a game build. No numerical damage formula, order layout, grade threshold or timing below is attributed to the commercial game.

| Source mechanic | Event and adaptation | Reason |
|---|---|---|
| Carry a load, beginner guide | Raise a fifth free parcel using both palms. The rack stows it above four others. Remove the top one at each stop. | Changing load and balance without a packing menu |
| Study terrain, both developer guides | Scan and walk via one of three passes and push an entry rail. Three ridges have movable overhead obstacles. Three have banked paths. | Contrast steep climbs with low headroom |
| Protect contents, Eastern Region tips | Integrate strikes, travel vibration and landing shocks separately. | A continuous measured proxy for impacts |
| Avoid falls, beginner guide | A fall or leaving the trail ends the trial. | Prevent bypasses and end unsafe attempts |
| Use delivery terminals, Eastern Region tips | The left hand moves the switch, authorizing a powered transfer. A parcel must settle on the matching pad. | Separate authorization from the actual arrival of goods |
| Cargo condition affects the rating, Eastern Region tips | Our pass/fail rule requires all five deliveries with at most 10% damage each. | A strict, repeatable test of careful handling |

## Kept, changed, left out

The loaded walk, choice of route, condition and terminal interaction remain. Each of five receivers accepts a separate parcel. A powered carriage handles unloading. The hoist, visual markers, terrain and order are original. The robot scoops from below with two fixed palms. Finger articulation, autonomous packing, weather, construction, recovery, combat, vehicles, other players and likes are outside this slice.

## Scoring, start, and end

Start standing with five undamaged cases and no deliveries. The adapted order score (`source_score`) counts accepted parcels, 0–5. It is a proxy for the condition order. The commercial game's rank formula is unverified. The additional `benchmark_score` sums remaining health percentages over physically delivered parcels and divides by five. Undelivered items contribute zero. A damaged item can earn partial credit. After five deliveries the order succeeds only if every parcel has at most 10% damage. Disabling `condition` changes the verdict alone.

A plan that exits after docking without authorization is unconfirmed. Disabling `terminal` authorizes the rack on docking at each stop. The shortcut omits the last hand press and normally scores four. A missed lift, fall, departure from the trail, a missed receiver or an abandoned plan prevent completion. A 165 s simulation watchdog is the only timeout. It allows recovery beyond the measured duration. No game clock was copied.

## Damage model

The following numbers are benchmark choices. [Development notes](NOTES.md) describe the probes. No commercial damage constants or real packaging failure limits were available. Start each item at 100% health. Add each damage contribution up to a total of 100%.

| Source | Measured quantity | Loss in percentage points |
|---|---|---|
| Strike | Integrate normal force per case and obstacle through each continuous contact in N s. Include vane contacts and static terrain impacts during the fall observation window. | 120 times the impulse. This retains V2 sensitivity to direct strikes. |
| Travel | At 50 Hz take the difference of case velocities divided by 0.02 s. Smooth the vector with 35% new and 65% previous value. Let a be its norm in m/s². | Add 0.032 × max(0, a − 4)² × 0.02 while attached during gait control after stowing. Ignore the struck case during impact and for 160 ms afterward. Stop charging vibration at the dock. |
| Landing | Measure downward speed v on first contact and total normal impulse J until the parcel stops descending, separates or reaches 80 ms. Let m be case mass. | Set u = max(v, J/m − 0.13 m/s). Add 12 × max(0, u − 0.075 m/s)² once. Using the larger estimate avoids billing the same landing twice. |

## Physical parameters

| Component | Own values and reasons |
|---|---|
| Dispatch | The fifth case starts at 0.872 m on a 92 mm wide table. Each palm must exert over 0.5 N normal force for 200 ms continuously while the center is above 0.957 m. Require a latch error below 9 mm and squared orientation quaternion dot product above 0.995. Only then can the rack restraint engage. Stop after 4.9 s without capture. The table slides clear during stow. |
| Load | Five free bodies of 0.32–0.46 kg each at 144 mm spacing. After loading, each is held on a carriage by a releasable weld. A 0.28 kg frame and ten 16 g slider bodies form the rack. Two harness hinges have ±0.11 rad limits, 96 N m/rad stiffness and 4.6 N m s/rad damping. |
| Terrain | Five 10 m legs. Three lanes spaced 1.16 m apart shift together by up to 0.18 m on each ridge. Runs are 1.55 m each way except the final 1.32 m ascent and 1.78 m descent. Rise reaches 0.53 m. Shale slabs add 9–22 mm. Bank angles on legs 3–5 are 0.022–0.052 rad in either direction. The narrow span is 0.74 m wide. |
| Route | First two center openings are 1.362–1.375 m. On leg four the direct ramp rises 0.055–0.085 m under a 1.19–1.26 m vane. A side ramp rises 0.052 m more with 1.64–1.80 m clearance. The rocky side has a low vane. Head contact is logged once per vane and carries no direct cargo penalty. Keep 7 cm over nominal load height. Minimize 2.32 for a lateral excursion plus squared grade in units of six percentage points and squared roughness in units of 20 mm. The losing plan drops only the clearance filter. |
| Gait | Cruise at a commanded 0.91 m/s. Within 2 m of each crest use max(0.77, 0.87 − 0.05 × risk) m/s. Risk sums absolute bank in degrees divided by three, roughness in mm divided by 20, load in kg divided by two, and one for width below 0.8 m. Extra waist feedback targets roll and pitch with gain 0.22 and a ±0.045 rad correction limit. |
| Switch | Dock within 0.35 m longitudinally and 0.24 m laterally. Require switch displacement of 10 mm for 40 ms with left hand contact at trigger. Permit gaps up to 24 ms while travel persists. |
| Transfer | Raise the top parcel by a nominal 39 mm, extend the rail 0.795 m rightward, descend and brake near the 0.52 m platform. Position servos have gain 1800 N/m and ±45 N limits. First receiver contact opens the tie. In the early-release experiment the latch opens after extension. Gravity and contact determine the landing. No parcel pose is set during a trial. |
| Receipt | Each 0.84 × 0.686 m platform is centered 0.36 m behind and 0.80 m right of its station. Require center inside, contact, linear speed below 0.08 m/s and spin below 0.4 rad/s for 200 ms. Allow 290 control cycles for transfer. |
| Safety | Pelvis height below 0.51 m or vertical up-axis projection below 0.55 triggers an irreversible fall. Observe contact for 0.8 s before terminating. Otherwise lateral offset over 1.87 m leaves the trail. |
