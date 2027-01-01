# Development notes

## Proposal

### Task

- Catalog `death-stranding`, careful handling. A floating G1 brings five fragile cases across an original uneven ridge and confirms delivery at a terminal. No other characters, weather, vehicles, menu loading or manual unloading.
- Test a decision between the shortest route and checking vertical clearance for the full stack. An opening that clears the head can still strike a case. Avoid falls and protect every case.
- Five separately graded parcels. Walk over uneven terrain, push a hinged trail gate and depress the receiving switch by hand. Aiming for about a minute per round. A 100 s simulator watchdog ends runaway trials. Seeds vary the trail, clearance gaps and terrain.
- Complete when all five arrive intact and the hand confirms in the bay. Damage disqualifies this condition order. A fall or leaving the trail ends the run.

### Rules and robot

- [Kojima Productions beginner guide](https://kojimaproductions.jp/en/death-stranding-directors-cut-beginners-guide) on route planning, load and delivery condition. [Eastern Region tips](https://www.kojimaproductions.jp/en/DSTips) on impacts, terrain and terminals. Our own shock indicator approximates damage. We measure intact deliveries separately from completion.
- One 29-DoF Unitree G1 with fixed rubber hands, a compliant back rack and an ONNX gait controller. Linux CPU and MuJoCo 3.5.0. In a preliminary 24 s flat-ground probe the G1 walked forward, traversed diagonally and stopped under five 0.5 kg loads without falling.

### Test plan

- Win by checking stack clearance at every fork. Lose by taking the center line through low swing barriers. Same walker and terminal controls. Disable the intact condition requirement and the same damaged shipment should arrive.
- Try claiming arrival without operating the terminal, then disable confirmation to check this shortcut.
- Original procedural scene. [mjlab G1](https://pypi.org/project/mjlab/1.6.2/) and [kramp velocity policy](https://huggingface.co/kramp/unitree-g1-29dof-velocity-mjlab) under Apache-2.0. No game assets.

### Team

- @liu-ming-hua directs the humanoid contribution. Codex assists implementation and evaluation.
- First video target 2027-01-01. Feedback on the scope and the order condition is welcome.

## Calibration

The flat probe used development data. With a 2.5 kg load and 0.28 kg rack, 2 s idle, 8 s of forward commands at 0.65 m/s, about 5 s at (0.50, 0.35) m/s, then forward walking and a stop, pelvis XY was approximately (8.69, 3.64) m at 22 s. That open-loop probe drifted in yaw. Closed-loop steering now uses base orientation and a 0.58 m path lookahead. Course trials use five 0.35 kg cases to allow room for terrain disturbances. No lift or grasp is modeled. Grip span and loaded turning radius are inapplicable to the strapped, predominantly forward route.

At reset the top of the stack is approximately 1.54 m high. The head collision center is at 1.26 m and its radius is 0.06 m. The nominal stack height on the map is a conservative 1.55 m. On development seed 44 the G1 pushed the entry rail with the torso at about 3.3 s. Direct case strikes on that seed exceeded 0.03 N s. The contact floor of 0.012 N s is a benchmark choice for fragile indicators, not a measured packaging failure limit.

## Iterations and evidence

- Initial terminal offset 0.36 m gave late contact with only 4 mm of travel at tick 2450 on seed 44. Moving it to 0.23 m gave 80 mm by tick 2425. Accepted presses require 10 mm and 40 ms of sustained hand contact.
- Plain fixture results at ca2f5e3 were followed by a cosmetic pass. A separate render model keeps appearance changes out of simulation. The chase camera hides a nearby decorative support when passing a portal. The first-person camera sees the full scene. Red cases and LEDs visualize measured impacts.
- The final 64-row table matches the plain run except for version identifiers. On every seed the straight plan and its condition ablation have identical traces up to the last verdict. Disabling the condition does not restore damaged cargo. The simulator time step check compares deliveries and outcomes, not identical timestamps.
- Clean Python 3.12 checkout on Linux CPU replayed all 64 rows including event traces. Python 3.9 and 3.13 without site packages passed the six simulator-free tests and skipped two physics tests. The complete task suite passed with assets. No remote CI result is claimed.
- The high-level baseline can solve these layouts from a clearance map. The low-level controller follows lane centers using odometry and knows the procedural longitudinal coordinates. It does not see which lane to choose. Free-space planning, heavy loads, steep slopes, strap failure, adverse weather and physically unloading each case are untested. The terminal accepts five items in a single transaction.
