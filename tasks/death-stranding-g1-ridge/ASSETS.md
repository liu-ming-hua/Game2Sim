# Assets

| File or folder | What it is | Creator | Source | License | Changes |
|---|---|---|---|---|---|
| downloads/ | G1 MJCF and meshes | Unitree and mjlab contributors | [mjlab 1.6.2](https://pypi.org/project/mjlab/1.6.2/) | Apache-2.0 as packaged | Add terrain, torque motors, head camera and cargo in memory |
| downloads/policy.onnx | Learned velocity controller | kramp | [model card and revision](https://huggingface.co/kramp/unitree-g1-29dof-velocity-mjlab/tree/5f79b5520040d193b3e8471188cc8e54ccd64942) | Apache-2.0 | Unmodified frozen ONNX graph |
| env/ | Ridge, gates, dock and cases | Task contributor | Generated here | Apache-2.0 | Original |

Run `python env/fetch.py` in this directory to verify SHA-256 digests and extract just the model and meshes from the wheel. Downloads stay local. No assets, levels, music or source code from the game are required.
