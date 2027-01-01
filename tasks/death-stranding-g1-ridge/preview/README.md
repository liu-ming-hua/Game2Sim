# V5 · River crossing study

This is a single scene for visual review. The offline artwork does not change collision geometry or the planning input. V5 changes the fourth pass downstream of this bridge. Blender Cycles uses the MuJoCo poses and camera intrinsics offline. Its shaded image is distinct from the unlit RGB-D sample used for route selection. The offline scene covers the crossing and its surroundings only. Stations and later legs have no visual models in this study.

- **Full-load probe** starts a preloaded G1 at 20.45 m in the seed-zero course, then follows the same sensor estimator and walking network. The shorter run has no delivery score. The G1 carries five cases throughout. The script takes the right-hand path based on the measured grade. The two V4 reference images use the same pose as the V5 images at sample 195.
- **Formal replay** uses the actual winning seed-zero recording at 56.35 s. Two cases have already been delivered. Three remain on the rack. The `eyes` picture uses the head camera pose at that instant.
- **Visual validation** uses 1,024 rays per case and per half-span. Narrow gaps between boards and the rounded corners can cause misses. The test reports them and checks nearest-surface distance for those samples. The limits are 6 mm on cargo and 3 mm on decks for both the 95th percentile of hits and the largest miss proximity. These are local art checks. Contact physics remains in MuJoCo.

## Reproduction

First follow the task README to install the Python 3.12 simulator, fetch the G1 and replay winning seed 0. In the task directory, using the same environment, run

```bash
python -m preview.fetch
python -m preview.probe
MUJOCO_GL=egl python -m preview.reference
```

The separate renderer uses Python 3.11 for the Blender 4.3 wheel. It needs no GPU. FFmpeg with libx264 is required for the movie. From this same directory run

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r preview/requirements.txt
.venv/bin/python -m preview.verify
.venv/bin/python -m preview.render --width 1920 --samples 14 trail-195 eyes-195 cargo-195 span-321
.venv/bin/python -m preview.render --formal --width 1920 --samples 14 trail-47 eyes-47
.venv/bin/python -m preview.movie --jobs 1 --threads 12
```

The output is under `recordings/v5/`. Increase `--jobs` for parallel CPU rendering. Frame PNGs are stored in `frames/`. The 25 fps film uses every second 50 Hz sample from 126 to 536 inclusive. Only the chase camera is smoothed. A procedural stream moves through the ravine, independent of the simulation.

The renderer uses a fixed seed for vegetation, substrate noise and distant mountains. The G1 meshes, individual case and rack transforms, six slope transforms and marker positions come from MuJoCo. The visible model adds beveled latches and covers, spacing between planks, weathering, stream banks and background foliage. No visual mesh is used as a new contact surface.

## Evidence and checks

Download the [fixed preview archive](https://github.com/liu-ming-hua/Game2Sim/archive/2c73265e7e598ec6b6de2cef74a14492cb92093c.zip), extract it and open `review.html` locally for the comparison slider, full-size frames and video. The archive includes `probe.npz` with the full-load poses. The 206 intermediate movie frames can be re-encoded using `python -m preview.movie --encode-only` after rendering.

All 64 seed and condition pairs matched the original table and traces in a separate local checkout using `--replay`. The preview has no imports in the benchmark runtime. The optional renderer was tested with CPU Cycles on Linux. Of 11,264 surface samples, 31 rays missed a case surface and 72 missed a deck surface. A nearest-surface query placed each miss within 5.37 mm of a case or 2.04 mm of a board. The largest per-object 95th percentile displacement for direct hits was 5.50 mm on cases and 1.58 mm on decks. These measurements cover the cargo and walking surfaces at one pose. They do not certify the surrounding landscape for collision use.
