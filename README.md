# Ridge relay · V3 evidence

All videos show simulated motion from recorded seed 0 trials in an original MuJoCo scene. [Source branch](https://github.com/liu-ming-hua/Game2Sim/tree/feat/death-stranding-g1-ridge-v3/tasks/death-stranding-g1-ridge) includes the rules, policies, comparison table and rendering commands.

| Video | What to watch |
|---|---|
| [Handover comparison](handover-0.mp4) | The same first stop plays side by side. Each view freezes when that receiver accepts custody. |
| [Successful order](win-0.mp4) | Five separate platform contacts with the powered rack |
| [Insufficient clearance](lose-0.mp4) | Four cases within tolerance, one above |
| [Premature release](early_release-0.mp4) | The latch opens before lowering. Landing damage prevents completion. |
| [Highest opening](highest-0.mp4) | The steep path destabilizes the robot. The side camera cuts away the decorative bank. |

The 19 full simulation logs cover all 16 successful seeds and the three filmed failures. Each gzip JSONL file contains state, actions, contacts and events at 20 Hz plus event samples. The comparison uses the same two trial logs as the full videos. Damage is displayed top to bottom, indexed bottom to top in the logs. See SHA256SUMS for file digests. Released under Apache-2.0. No commercial game footage or game assets.
