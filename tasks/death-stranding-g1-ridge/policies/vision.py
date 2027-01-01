"""Measure the approaching ridges from a calibrated, shaded RGB-D frame."""

import numpy as np


def estimate(frame, station):
    depth = frame["depth_m"]
    rows, cols = depth.shape
    v, u = np.mgrid[:rows, :cols]
    rays = np.stack(
        (
            (u + 0.5 - cols / 2) / frame["focal"],
            (rows / 2 - v - 0.5) / frame["focal"],
            -np.ones_like(u),
        ),
        axis=-1,
    )
    cloud = (depth[..., None] * rays) @ frame["rotation"].T + frame["origin"]
    x, y, z = cloud.transpose(2, 0, 1)
    x = x - station * 10
    red, green, blue = frame["rgb"].astype(float).transpose(2, 0, 1)
    vicinity = (depth > 0) & (x > 4.5) & (x < 5.5)
    orange = vicinity & (red > 1.6 * green) & (blue < green) & (z > 1)
    # The stream can also look cyan. Use only posts above the trail.
    crest = (z > 0.02) & vicinity & (blue > red * 2) & (green > red * 2) & (z < 0.75)
    if crest.sum() < 12:
        return None
    mid = np.median(x[crest])
    centers = []
    for side in [-1, 1]:
        strip = y[crest & (abs(y - side * 0.35) < 0.21)]
        if len(strip):
            centers.append(np.mean(strip) - side * 0.35)
    if not centers:
        return None
    center = np.mean(centers)
    board = []
    rough = []
    banks = []
    for lane in [1.16, 0, -1.16]:
        col = abs(y - center - lane) < 0.29
        bar = col & orange
        stripe = (abs(y - center - lane) < 0.43) & crest
        if not stripe.any() or (station in (0, 1, 3) and not bar.any()):
            return None
        peak = np.max(z[stripe]) - 0.164
        gap = z[bar].min() - peak if bar.any() else 9.99
        # Fit the visible uphill face, retaining the residuals for roughness.
        mask = (
            col
            & (x > mid - (1.19 if station == 4 else 1.43))
            & (x < mid - 0.16)
            & (z >= -0.025)
            & (z < 0.7)
            & (red > 10)
            & (blue < red * 1.4)
        )
        if mask.sum() < 10:
            return None
        a = np.column_stack((x[mask], y[mask], np.ones(mask.sum())))
        grade, bank, bias = np.linalg.lstsq(a, z[mask], rcond=None)[0]
        residual = z[mask] - a @ [grade, bank, bias]
        rough.append(round(float(np.percentile(abs(residual), 90) * 1000)))
        banks.append(bank)
        board.append([round(float(gap), 2), round(float(grade * 100), 1)])
    return {
        "board": board,
        "rough_mm": rough,
        "bank_deg": round(float(np.rad2deg(np.median(banks))), 1),
        "center": round(float(center), 3),
        "crest": round(float(mid), 3),
    }
