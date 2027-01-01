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
