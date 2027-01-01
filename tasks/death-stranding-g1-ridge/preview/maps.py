"""Build compact, relit diffuse maps from the verified preview scans."""

from pathlib import Path

import numpy as np
from PIL import Image

SOURCES = [
    "forest_ground_04",
    "rock_face_03",
    "aerial_rocks_04",
    "rocky_terrain_02",
    "weathered_planks",
]


def main():
    for asset in SOURCES:

        def channel(kind, asset=asset):
            file = Path(f"downloads/v5/{asset}_{kind}_2k.jpg")
            return np.asarray(
                Image.open(file).convert("RGB").resize((1024, 1024)), dtype=np.float32
            )

        color = channel("diff")
        relief = channel("disp").mean(2)
        dy, dx = np.gradient(relief)
        shade = np.clip(1 + (dx + dy * 0.6) * 0.015, 0.68, 1.32)
        rgb = (color * shade[:, :, None]).clip(0, 255).astype("uint8")
        Image.fromarray(rgb).save(f"env/art/{asset}.jpg", quality=94)


if __name__ == "__main__":
    main()
