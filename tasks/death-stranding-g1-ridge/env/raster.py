"""Headless OpenGL renderer shared by the policy and all replay cameras."""

import itertools
from pathlib import Path

import moderngl as gl
import mujoco as mj
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
MAPS = (
    "forest_ground_04",
    "rock_face_03",
    "aerial_rocks_04",
    "rocky_terrain_02",
    "weathered_planks",
)


class Batch:
    """Index the shape once. Moving vertices reference a MuJoCo geom transform."""

    def __init__(self):
        self.parts = []
        self.faces = []
        self.count = 0

    def add(self, points, faces, color, material=0, geom=-1):
        data = np.empty((len(points), 8), np.float32)
        data[:, :3] = points
        data[:, 3] = geom
        data[:, 4:7] = color
        data[:, 7] = material
        self.parts.append(data)
        self.faces.append(np.asarray(faces, dtype=np.int32).ravel() + self.count)
        self.count += len(points)

    def instances(self, points, faces, color, material):
        n, v, _ = points.shape
        faces = np.asarray(faces).ravel() + np.arange(n)[:, None] * v
        colors = np.broadcast_to(color, points.shape).reshape(-1, 3)
        self.add(points.reshape(-1, 3), faces, colors, material)


def cylinder(r, h):
    a = np.arange(16) * np.pi / 8
    points = np.column_stack([r * np.cos(a), r * np.sin(a), a * 0])
    vertices = np.vstack([points - [0, 0, h], points + [0, 0, h]])
    faces = []
    for i in range(16):
        j = (i + 1) % 16
        faces.extend(
            [[i, j, i + 16], [i + 16, j, j + 16], [0, i, j], [16, i + 16, j + 16]]
        )
    return vertices, faces


def cables(m):
    for i in range(m.ntendon):
        start = m.tendon_adr[i]
        sites = m.wrap_objid[start : start + m.tendon_num[i]]
        for a, b in itertools.pairwise(sites):
            yield i, a, b


def geometry(m, mid):
    from env.valley import valley

    batch = Batch()
    cube = np.array([[x, y, z] for z in [-1, 1] for y in [-1, 1] for x in [-1, 1]])
    quads = np.array(
        [
            [0, 1, 3, 2],
            [4, 5, 7, 6],
            [0, 1, 5, 4],
            [2, 3, 7, 6],
            [0, 2, 6, 4],
            [1, 3, 7, 5],
        ]
    )
    triangles = quads[:, [0, 1, 2, 2, 3, 0]]
    for i in range(m.ngeom):
        name = m.geom(i).name
        if m.geom_group[i] == 3 or name == "ground":
            continue
        kind = m.geom_type[i]
        size = m.geom_size[i]
        code = 0
        if kind == mj.mjtGeom.mjGEOM_MESH:
            j = m.geom_dataid[i]
            addr = m.mesh_vertadr[j]
            points = m.mesh_vert[addr : addr + m.mesh_vertnum[j]]
            addr = m.mesh_faceadr[j]
            faces = m.mesh_face[addr : addr + m.mesh_facenum[j]]
        elif kind == mj.mjtGeom.mjGEOM_BOX:
            points, faces = cube * size, triangles
            if name.startswith(("road", "hill")):
                code = 5 if name.startswith("hill2_") else 1
            elif name.startswith(("shale", "stone")):
                code = 2
            elif name.startswith("stripe"):
                code = 9
        elif kind in (mj.mjtGeom.mjGEOM_CAPSULE, mj.mjtGeom.mjGEOM_CYLINDER):
            points, faces = cylinder(*size[:2])
        else:
            raise ValueError(f"unknown shape on {name}: {kind}")
        batch.add(points, faces, [1, 1, 1], code, i)
    # Visual cables between the moving latches and the rack.
    for slot, (i, _, _) in enumerate(cables(m)):
        batch.add(*cylinder(m.tendon_width[i], 1), [1, 1, 1], 0, m.ngeom + slot)
    valley(batch, mid)
    return np.concatenate(batch.parts), np.concatenate(batch.faces)


def basis(forward):
    z = -np.asarray(forward, dtype=float)
    z /= np.linalg.norm(z)
    x = np.cross([0, 0, 1], z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z])


def matrix(axes, eye):
    view = np.eye(4)
    view[:3, :3] = axes
    view[:3, 3] = -axes @ eye
    return view


def context():
    # An EGL host can list an unavailable graphics adapter before llvmpipe.
    for i in range(16):
        try:
            return gl.create_standalone_context(backend="egl", device_index=i)
        except Exception as error:
            if "device" in str(error).lower() or i == 15:
                raise RuntimeError(
                    "No usable EGL device. Install Mesa EGL and DRI."
                ) from error


class Renderer:
    def __init__(self, m, mid, width, height):
        self.model = m
        self.size = (width, height)
        self.ctx = ctx = context()
        self.frames = {}
        self.links = list(cables(m))
        self.transforms = np.zeros((m.ngeom + len(self.links), 4, 4), dtype="f")
        self.pose = ctx.texture((4, len(self.transforms)), 4, dtype="f4")
        self.pose.filter = (gl.NEAREST, gl.NEAREST)
        vertices, indices = geometry(m, mid)
        vbo = ctx.buffer(vertices)
        ibo = ctx.buffer(indices)
        self.programs = {}
        for name in ("sun", "scene"):
            p = ctx.program(
                vertex_shader=(HERE / "world.vert").read_text(),
                fragment_shader=(HERE / f"{name}.frag").read_text(),
            )
            self.programs[name] = ctx.vertex_array(
                p, [(vbo, "4f 4f", "point", "paint")], ibo, skip_errors=True
            )
            p["poses"] = 0

        def pixels(name):
            with Image.open(HERE / "art" / f"{name}.jpg") as im:
                return im.convert("RGB").tobytes()

        self.maps = ctx.texture_array(
            (1024, 1024, len(MAPS)), 3, b"".join(map(pixels, MAPS))
        )
        self.maps.build_mipmaps()
        self.sky = ctx.texture((4096, 2048), 3, pixels("horizon"))
        self.sky.build_mipmaps()
        self.shadow = ctx.depth_texture((1536, 1536))
        self.shadow.repeat_x = self.shadow.repeat_y = False
        self.light = ctx.framebuffer(depth_attachment=self.shadow)
        self.background = ctx.vertex_array(
            ctx.program(
                vertex_shader=(HERE / "sky.vert").read_text(),
                fragment_shader=(HERE / "sky.frag").read_text(),
            ),
            [],
        )
        self.finish = ctx.vertex_array(
            ctx.program(
                vertex_shader=(HERE / "sky.vert").read_text(),
                fragment_shader=(HERE / "finish.frag").read_text(),
            ),
            [],
        )
        self.finish.program["color"] = 4
        self.finish.program["metric"] = 5
        self.background.program["horizon"] = 2
        scene = self.programs["scene"].program
        scene["maps"] = 1
        scene["shade"] = 3
        self.colors = m.geom_rgba.copy()
        mask = m.geom_matid >= 0
        self.colors[mask] = m.mat_rgba[m.geom_matid[mask]]
        self.dynamic = [
            m.geom(f"{label}{i}").id for label in ("indicator", "box") for i in range(5)
        ]
        ctx.enable(gl.DEPTH_TEST)
        ctx.gc_mode = "auto"

    def update(self, d):
        m = self.model
        buf = self.transforms
        buf[: m.ngeom, :3, :3] = d.geom_xmat.reshape(-1, 3, 3)
        buf[: m.ngeom, :3, 3] = d.geom_xpos
        self.colors[self.dynamic] = m.geom_rgba[self.dynamic]
        buf[: m.ngeom, 3] = self.colors
        for slot, (i, first, last) in enumerate(self.links):
            a, b = d.site_xpos[first], d.site_xpos[last]
            axis = b - a
            row = buf[m.ngeom + slot]
            if np.linalg.norm(axis) < 1e-5:
                row[3, 3] = 0
                continue
            right = np.cross(axis, np.eye(3)[np.argmin(abs(axis))])
            right /= np.linalg.norm(right)
            up = np.cross(axis, right)
            row[:3] = np.column_stack(
                [right, up / np.linalg.norm(up), axis * 0.5, (a + b) * 0.5]
            )
            row[3] = m.tendon_rgba[i]
        self.pose.write(buf)
        self.pose.use(0)
        sun = basis([0.76, 0.35, -0.66])
        center = np.array([d.qpos[0] + 2, 0, 0.9])
        light = np.diag([1 / 9, 1 / 9, -1 / 22, 1]) @ matrix(sun, center)
        self.light.use()
        self.light.clear(depth=1)
        self.submit("sun", light)
        self.programs["scene"].program["shadow_matrix"].write(
            light.T.astype("f", order="C")
        )

    def submit(self, name, transform):
        vao = self.programs[name]
        vao.program["transform"].write(transform.T.astype("f", order="C"))
        vao.render()

    def draw(self, d, camera=None, size=None):
        width, height = size or self.size
        ctx = self.ctx
        if (width, height) not in self.frames:
            self.frames[width, height] = (
                ctx.simple_framebuffer((width, height)),
                ctx.framebuffer(
                    [
                        ctx.texture((width, height), 3),
                        ctx.texture((width, height), 1, dtype="f4"),
                    ],
                    ctx.depth_renderbuffer((width, height)),
                ),
            )
        final, frame = self.frames[width, height]
        self.frame = frame
        if camera is None:
            i = self.model.camera("eyes").id
            axes = d.cam_xmat[i].reshape(3, 3).T
            eye = d.cam_xpos[i]
            fov = self.model.cam_fovy[i]
        else:
            a, e = np.deg2rad([camera.azimuth, camera.elevation])
            axes = basis([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])
            eye = camera.lookat + axes[2] * camera.distance
            fov = self.model.vis.global_.fovy
        fy = 1 / np.tan(np.deg2rad(fov) * 0.5)
        fx = fy * height / width
        near, far = 0.022, 120
        proj = np.diag([fx, fy, -(far + near) / (far - near), 0.0])
        proj[3, 2] = -1
        proj[2, 3] = -2 * near * far / (far - near)
        frame.use()
        frame.clear(depth=1)
        self.maps.use(1)
        self.sky.use(2)
        self.shadow.use(3)
        self.background.program["rays"].write(
            (np.diag([1 / fx, 1 / fy, 1]) @ axes).astype("f")
        )
        self.background.render(vertices=3)
        self.transforms[: self.model.ngeom, 3, 3] = self.model.geom_rgba[:, 3]
        self.pose.write(self.transforms)
        self.pose.use(0)
        self.programs["scene"].program["eye"].value = tuple(eye)
        self.submit("scene", proj @ matrix(axes, eye))
        final.use()
        final.clear(depth=1)
        for k, image in enumerate(frame.color_attachments):
            image.repeat_x = image.repeat_y = False
            image.use(4 + k)
        self.finish.render(vertices=3)
        return (
            np.frombuffer(final.read(), dtype=np.uint8)
            .reshape(height, width, 3)[::-1]
            .copy()
        )

    def depth(self):
        f = self.frame
        raw = f.read(components=1, attachment=1, dtype="f4")
        return (
            np.frombuffer(raw, dtype="f").reshape(f.height, f.width)[::-1].astype(float)
        )

    def close(self):
        self.ctx.release()
