# Assets

| File or folder | What it is | Creator | Source | License | Changes |
|---|---|---|---|---|---|
| downloads/ | G1 MJCF and meshes | Unitree and mjlab contributors | [mjlab 1.6.2](https://pypi.org/project/mjlab/1.6.2/) | Apache-2.0 as packaged | Add terrain, torque motors, head camera and cargo in memory |
| downloads/policy.onnx | Learned velocity controller | kramp | [model card and revision](https://huggingface.co/kramp/unitree-g1-29dof-velocity-mjlab/tree/5f79b5520040d193b3e8471188cc8e54ccd64942) | Apache-2.0 | Unmodified frozen ONNX graph |
| env/art/ | Downsampled scans and distant skyline | Poly Haven artists below and task contributor | Links below | CC0 scans, Apache-2.0 procedural work | Relief baked into diffuse maps and a Cycles panorama |
| env/ | Ridge, trail markers, gates, dispatch table, powered rack, five receivers and cases | Task contributor | Generated here | Apache-2.0 | Original |

Run `python env/fetch.py` in this directory to verify SHA-256 digests and extract just the model and meshes from the wheel. Downloads stay local. No assets, levels, music or source code from the game are required.

| File or folder | What it is | Creator | Source | License | Changes |
|---|---|---|---|---|---|
| recordings/v6/ | Rendered films and state logs, stored separately | Task contributor | [Evidence archive](https://github.com/liu-ming-hua/Game2Sim/tree/383ead06db7d628dcd514eab557b5c58e79ec601) | Apache-2.0 | Rendered locally from simulations |

The wheel includes its license in `mjlab-1.6.2.dist-info/licenses/LICENSE`. No model files are republished here. The render command uses system DejaVu Sans fonts. The archive contains SHA256SUMS. The committed revision can be downloaded without an account from [GitHub](https://github.com/liu-ming-hua/Game2Sim/archive/383ead06db7d628dcd514eab557b5c58e79ec601.zip).

## Live scene and optional bridge preview

[Poly Haven](https://polyhaven.com/license) distributes the following scans and lighting under CC0. Run `python -m preview.fetch` from the task directory to download the 2K maps to `downloads/v5/` and check [SHA-256 digests](preview/SHA256SUMS). The packaged images under `env/art/` are the only render assets required at runtime besides the G1. `python -m preview.maps` bakes fine relief into five 1024-pixel JPEGs. `python -m preview.sky` in the optional Blender environment renders a 4096 × 2048 horizon from the original mountain generator and the overcast HDR. The offline study also uses roughness and bump maps. No commercial game imagery or geometry is used.

| Asset | Artist credits | Use |
|---|---|---|
| [Forest Ground 04](https://polyhaven.com/a/forest_ground_04) | Rob Tuytel, Rico Cilliers | Gravel path |
| [Rock Face 03](https://polyhaven.com/a/rock_face_03) | Dario Barresi, Rico Cilliers | Boulders and cliffs |
| [Aerial Rocks 04](https://polyhaven.com/a/aerial_rocks_04) | Rob Tuytel | Moss on the banks |
| [Rocky Terrain 02](https://polyhaven.com/a/rocky_terrain_02) | Amal Kumar | Alpine ground |
| [Weathered Planks](https://polyhaven.com/a/weathered_planks) | Dario Barresi, Dimitrios Savva | Deck boards |
| [Overcast Soil](https://polyhaven.com/a/overcast_soil) | Sergej Majboroda | Overcast HDR lighting |

The robot uses the same G1 meshes as the task. Trees, grass, stream, slopes, case fittings and bridge details are original procedural geometry. Blender Cycles is an optional external rendering dependency. The preview package includes no Blender binaries.
