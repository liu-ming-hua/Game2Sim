# Ridge relay · V4 evidence

The [source branch](https://github.com/liu-ming-hua/Game2Sim/tree/feat/death-stranding-g1-ridge-v4/tasks/death-stranding-g1-ridge) includes the rules, controller, validation table and rendering commands. All films show simulated motion recorded on seed 0 in an original MuJoCo environment.

| Video | What to watch |
|---|---|
| [Two palms and one palm](pickup-0.mp4) | The case starts on a narrow pedestal. The readouts show height and the number of hands touching it. |
| [Successful order](win-0.mp4) | Lift, stow, scan five ridges, protect and deliver the cargo |
| [Ignored clearance](lose-0.mp4) | Low overhead vanes strike the stack. Only three cases qualify. |
| [One hand](one_hand-0.mp4) | The left palm tips the case off the pedestal. |
| [Handover comparison](handover-0.mp4) | Each side freezes at the first receiver's receipt time. |
| [Premature release](early_release-0.mp4) | The open latch allows a free fall. |
| [Highest opening](highest-0.mp4) | The steep ascent destabilizes the G1. |

The [logs](recordings) include 16 successes and the four filmed failures. Use gzip to read the JSON lines. Contact IDs belong to the physics model. At route decisions the sensor field contains base64-encoded zlib streams of unlit RGB (180 × 320 × 3, uint8) and axial depth (180 × 320, little-endian float64). Other samples have the head camera transform. See [checksums](SHA256SUMS) and [license](LICENSE).
