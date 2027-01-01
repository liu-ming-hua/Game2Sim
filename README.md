# Ridge relay · V2

A free-base G1 carries five parcels over 50 m of graded terrain. This archive holds [the task's](https://github.com/liu-ming-hua/Game2Sim/tree/44ff028bae54ab62b88e937937979d78f5fd4f66/tasks/death-stranding-g1-ridge) simulation outputs. No game assets or recordings are used.

| Seed 0 | Outcome |
|---|---|
| [Clearance and slope](win-0.mp4) | Five separate hand confirmations and five accepted deliveries |
| [Ignore clearance](lose-0.mp4) | Five physical deliveries, only three accepted |
| [Choose the tallest opening](highest-0.mp4) | A fall on the steep approach, an extra diagnostic outside the formal table |

The recordings include all 16 winning seeds and the two other filmed trials. Each gzip JSONL stream contains physics state, control, contacts, events and scores at 20 Hz plus event samples. Damage runs from the top of the initial stack down on screen, and from the bottom up in JSON. The main camera follows the robot. A head camera appears in the corner. Speed is indicated on screen. Distributed under Apache-2.0.
