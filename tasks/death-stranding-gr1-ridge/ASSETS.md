# Asset provenance

| Location | Asset and source | Creator | License | Use |
|---|---|---|---|---|
| downloads/ | [GR1T2 MJCF, OBJ meshes and base color](https://github.com/FFTAI/Wiki-GRx-MJCF/tree/ad8be9e2050a45726eb7750c73e0c43e84371a81/models/gr1t2) | Fourier Intelligence | [Apache-2.0](https://github.com/FFTAI/Wiki-GRx-MJCF/blob/ad8be9e2050a45726eb7750c73e0c43e84371a81/LICENSE) | Retain link offsets and visual UVs, fix waist and neck, simplify dynamics and add wrist couplers |
| downloads/ | [Dex3-1](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/dexterous_hand_description) | Unitree Robotics | [BSD-3-Clause](env/UNITREE-LICENSE) | Both hands, light finish, simulated mounts and simplified pad contacts |
| env/art/ | Material scans credited below | Poly Haven contributors | [CC0](https://polyhaven.com/license) | Downsampled diffuse maps with baked relief |
| env/ and film.py | Scene, landscape, mechanisms, HUD, control targets | Task contributor | Apache-2.0 | Generated for this task |

[Manifest](env/models.json) lists every download with a SHA-256 digest. Run `python env/fetch.py` from this folder. Robot files and exported geometry stay local. Do not include them in the recording bundle. The simulated hand adapters are experimental. No vendor endorsement or physical compatibility is implied. The HUD uses host DejaVu Sans and Mono. There are no game files, soundtrack, copied characters or game textures.

## Surface maps

| Asset | Artist credits | Use |
|---|---|---|
| [Forest Ground 04](https://polyhaven.com/a/forest_ground_04) | Rob Tuytel, Rico Cilliers | Gravel path |
| [Rock Face 03](https://polyhaven.com/a/rock_face_03) | Dario Barresi, Rico Cilliers | Boulders and cliffs |
| [Aerial Rocks 04](https://polyhaven.com/a/aerial_rocks_04) | Rob Tuytel | Moss on the banks |
| [Rocky Terrain 02](https://polyhaven.com/a/rocky_terrain_02) | Amal Kumar | Alpine ground |
