"""CPU pinhole camera for route decisions. No OpenGL context required."""

import mujoco as mj
import numpy as np


def capture(m, d):
    camera = m.camera("eyes").id
    rows, cols = 180, 320
    focal = rows / 2 / np.tan(np.deg2rad(m.cam_fovy[camera] / 2))
    v, u = np.mgrid[:rows, :cols]
    rays = np.stack(
        ((u + 0.5 - cols / 2) / focal, (rows / 2 - v - 0.5) / focal, -np.ones_like(u)),
        axis=-1,
    )
    rot = d.cam_xmat[camera].reshape(3, 3)
    world = rays.reshape(-1, 3) @ rot.T
    norm = np.linalg.norm(world, axis=1)
    n = len(norm)
    ids = np.empty(n, np.int32)
    distances = np.empty(n)
    origin = d.cam_xpos[camera]
    mj.mj_multiRay(
        m,
        d,
        origin,
        (world / norm[:, None]).ravel(),
        np.array([1, 1, 1, 0, 0, 0], np.uint8),
        1,
        -1,
        ids,
        distances,
        None,
        n,
        8.0,
    )
    rgb = (m.geom_rgba[ids, :3] * 255).round().astype(np.uint8)
    rgb[ids < 0] = 0
    depth = np.where(ids < 0, 0, distances / norm)
    return {
        "rgb": rgb.reshape(rows, cols, 3),
        "depth_m": depth.reshape(rows, cols),
        "focal": focal,
        "rotation": rot.copy(),
        "origin": origin.copy(),
    }
