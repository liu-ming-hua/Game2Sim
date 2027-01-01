# Assets

| File or folder | What it is | Creator | Source | License | Changes |
|---|---|---|---|---|---|
| downloads/ | G1 MJCF and meshes | Unitree and mjlab contributors | [mjlab 1.6.2](https://pypi.org/project/mjlab/1.6.2/) | Apache-2.0 as packaged | Add terrain, torque motors, head camera and cargo in memory |
| downloads/policy.onnx | Learned velocity controller | kramp | [model card and revision](https://huggingface.co/kramp/unitree-g1-29dof-velocity-mjlab/tree/5f79b5520040d193b3e8471188cc8e54ccd64942) | Apache-2.0 | Unmodified frozen ONNX graph |
| env/ | Ridge, gates, powered rack, five receivers and cases | Task contributor | Generated here | Apache-2.0 | Original |

Run `python env/fetch.py` in this directory to verify SHA-256 digests and extract just the model and meshes from the wheel. Downloads stay local. No assets, levels, music or source code from the game are required.

| File or folder | What it is | Creator | Source | License | Changes |
|---|---|---|---|---|---|
| recordings/v2/ | Rendered films and state logs, stored separately | Task contributor | [Evidence archive](https://github.com/liu-ming-hua/Game2Sim/tree/274d50ea146c352ee11ca74e9896c3ddcc2e86af) | Apache-2.0 | Rendered locally from simulations |

The wheel includes its license in `mjlab-1.6.2.dist-info/licenses/LICENSE`. No model files are republished here. The render command uses system DejaVu Sans fonts. The archive contains SHA256SUMS. The committed revision can be downloaded without an account from [GitHub](https://github.com/liu-ming-hua/Game2Sim/archive/274d50ea146c352ee11ca74e9896c3ddcc2e86af.zip).
