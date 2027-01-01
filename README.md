# G1 ridge relay · V6

[Source and reproduction](https://github.com/liu-ming-hua/Game2Sim/tree/feat/death-stranding-g1-ridge-v6/tasks/death-stranding-g1-ridge) · [Full route gallery](five-passes.png) · [Checksums](SHA256SUMS)

The five right-hand images below are the actual color arrays supplied to the winning planner for seed 0, saved as lossless PNG files. The left-hand images show the same poses from the chase camera. The [live bridge view](reference-eyes-195.png) and [cargo](reference-trail-195.png) show a separate unscored five-case probe at sample 195.

![Chase and policy frames at the five decisions](five-passes.png)

| Seed 0 film | What to watch |
|---|---|
| [Win](win-0.mp4) | Both palms lift the case. The G1 uses shaded RGB-D observations to walk over five ridges and make five deliveries. |
| [Lose](lose-0.mp4) | Ignoring low clearances damages the upper cases. |
| [Fourth pass](clearance-0.mp4) | Only the right panel ignores the fourth clearance. The vane touches the head. All five cases still qualify. Adjacent vanes and foreground posts are hidden in this comparison. |
| [Two palms versus one](pickup-0.mp4) | Case height and palm contacts |
| [One hand](one_hand-0.mp4) | Loss of support at dispatch |
| [First handover](handover-0.mp4) | Controlled lowering and premature release |
| [Early release](early_release-0.mp4) | Cargo falls onto the mat. |
| [Highest opening](highest-0.mp4) | The G1 loses balance on steep ground. |

The [logs](recordings) cover all 16 winning seeds and all other filmed runs. Each gzip JSON line records a sample. At each departure the sensor field stores base64-encoded zlib streams of uint8 RGB (360 × 640 × 3) and little-endian float64 axial depth in meters (360 × 640), plus intrinsics and camera pose. The simulation and the imagery are original. The G1 and material scans are credited in [ASSETS.md](https://github.com/liu-ming-hua/Game2Sim/blob/feat/death-stranding-g1-ridge-v6/tasks/death-stranding-g1-ridge/ASSETS.md).
