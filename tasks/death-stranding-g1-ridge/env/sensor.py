"""Registered color and axial depth from a single G1 eye-camera draw."""

import numpy as np


def capture(view):
    camera = view.model.camera("eyes").id
    rgb = view.eyes()
    return {
        "rgb": rgb,
        "depth_m": view.depth(),
        "focal": rgb.shape[0] / 2 / np.tan(np.deg2rad(view.model.cam_fovy[camera] / 2)),
        "rotation": view.data.cam_xmat[camera].reshape(3, 3).copy(),
        "origin": view.data.cam_xpos[camera].copy(),
    }
