# Ridge relay · V5 evidence

The [source branch](https://github.com/liu-ming-hua/Game2Sim/tree/feat/death-stranding-g1-ridge-v5/tasks/death-stranding-g1-ridge) includes the rules, controller, validation table and rendering commands. The eight task films show simulated motion recorded on seed 0 in an original MuJoCo environment.

| Video | What to watch |
|---|---|
| [Two palms and one palm](pickup-0.mp4) | The case starts on a narrow pedestal. The readouts show height and the number of hands touching it. |
| [Leg four clearance](clearance-0.mp4) | Only the right panel ignores clearance on the fourth leg. The vane touches the head at 80.802 s. Both runs deliver five intact cases. Adjacent vanes and foreground posts are hidden in this comparison. |
| [Successful order](win-0.mp4) | Lift, stow, scan five ridges, protect and deliver the cargo |
| [Ignored clearance](lose-0.mp4) | Low overhead vanes strike the stack. Only three cases qualify. |
| [One hand](one_hand-0.mp4) | The left palm tips the case off the pedestal. |
| [Handover comparison](handover-0.mp4) | Each side freezes at the first receiver's receipt time. |
| [Premature release](early_release-0.mp4) | The open latch allows a free fall. |
| [Highest opening](highest-0.mp4) | The steep ascent destabilizes the G1. |

The [logs](recordings) include 16 winning trials, the fourth-leg comparison and the four filmed failures. Use gzip to read the JSON lines. Contact IDs belong to the physics model. At route decisions the sensor field contains base64-encoded zlib streams of unlit RGB (180 × 320 × 3, uint8) and axial depth (180 × 320, little-endian float64). Other samples have the head camera transform. See [checksums](SHA256SUMS) and [license](LICENSE).

## River crossing study

Download this folder and open `review.html` to compare V4 and V5 using the same pose and camera. The [source and reproduction steps](https://github.com/liu-ming-hua/Game2Sim/tree/feat/death-stranding-g1-ridge-v5/tasks/death-stranding-g1-ridge/preview) use MuJoCo for motion and Blender Cycles for offline shading.

The [approach](probe-trail-195.png), [head camera](probe-eyes-195.png), [cases](probe-cargo-195.png), [crossing](probe-span-321.png) and [short film](bridge-probe.mp4) show a separate five-case probe. The [actual planning input](route-sensor.png) is the unlit RGB image at departure. The [scored replay](formal-trail-47.png) and [its head camera](formal-eyes-47.png) show the three cases remaining at 56.35 s in the original winning run.

The bridge artwork is an offline preview. The task films above show the MuJoCo environment. Rendered with CC0 scans and lighting from Poly Haven. See ASSETS.md on the source branch for attribution.
