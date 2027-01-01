"""Bake the distant ridges and overcast HDR sky for the live renderer."""

from math import pi
from pathlib import Path

from preview.studio import scanned, setup
from preview.valley import mountains


def main():
    s = setup(10, 12)
    mountains(0, scanned("Heath", "aerial_rocks_04", 13, (0.60, 0.76, 0.67), 0.06))
    s.camera.data.type = "PANO"
    s.camera.data.panorama_type = "EQUIRECTANGULAR"
    s.camera.location = (0, 0, 1.5)
    s.camera.rotation_euler = (pi / 2, 0, -pi / 2)
    s.render.resolution_x = 4096
    s.render.resolution_y = 2048
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 94
    s.render.filepath = str(Path("env/art/horizon.jpg").resolve())
    import bpy

    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
