# Ridge delivery | Trial evidence v1

A free-base G1 brings five fragile cases over a 26 m test course. These simulations use the original ridge apparatus from [proposal 28](https://github.com/primorLee/Game2Sim/issues/28).

| Trial | Seed | Result | Full state |
|---|---|---|---|
| [Clearance-aware delivery](win-0.mp4) | 0 | Five intact | [JSONL gzip](recordings/win-0.jsonl.gz) |
| [Straight route](lose-0.mp4) | 0 | Top two cases damaged | [JSONL gzip](recordings/lose-0.jsonl.gz) |

The [recordings](recordings/) include a complete win on every seed 0–15 and the loss shown above. Each row gives simulation time in seconds, qpos, qvel, control inputs, velocity commands, transforms, contacts, action, score and events. Sampling is 20 Hz with extra frames at events. The cases are indexed from the bottom, starting at zero in JSON and one on screen. The films use 1× near the gates and terminal and 3× on open stretches. Red means a tripped shock indicator.

[Task code and rendering instructions](https://github.com/liu-ming-hua/Game2Sim/tree/8d37f2b12059c18ea597e186e457759178dcf03e/tasks/death-stranding-g1-ridge). The source of the robot model and locomotion controller is listed in ASSETS.md in that folder. Simulated data only. No game footage, assets or music. Distributed under Apache-2.0.
