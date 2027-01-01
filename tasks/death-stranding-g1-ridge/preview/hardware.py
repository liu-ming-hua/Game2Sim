"""Build the visual shell around the recorded links, cases and bridge slopes."""

from math import pi

import bpy
import numpy as np
from mathutils import Vector

from preview.studio import box, cylinder, geometry, material, matrix, put, worn


def mark(parent, text, at, height, mat, side=False):
    font = bpy.data.curves.new("Stencil", type="FONT")
    font.body = text
    font.size = height
    font.align_x = font.align_y = "CENTER"
    font.materials.append(mat)
    obj = put("Stencil", font, at, parent)
    obj.rotation_euler = (pi / 2, 0, 0 if side else -pi / 2)


class Porter:
    def __init__(self, m):
        self.parts = {}
        pale = worn("Satin alloy", (0.56, 0.59, 0.59), 0.35)
        black = material("Graphite", (0.023, 0.029, 0.033), 0.29, 0.38)
        steel = worn("Latch", (0.44, 0.46, 0.45), 0.78)
        rubber = material("Seal", (0.012, 0.015, 0.018), 0.7)
        web = worn("Woven tape", (0.043, 0.055, 0.048), 0.05)
        yellow = worn("Rescue ochre", (0.94, 0.345, 0.024), 0.23)
        chalk = material("Ivory", (0.85, 0.81, 0.65))
        green = material("Tell-tale", (0.015, 0.78, 0.54))
        for i in np.flatnonzero(m.geom_group == 2):
            g = m.geom(i)
            k = g.dataid[0]
            vs = m.mesh_vertadr[k]
            fs = m.mesh_faceadr[k]
            verts = m.mesh_vert[vs : vs + m.mesh_vertnum[k]]
            faces = m.mesh_face[fs : fs + m.mesh_facenum[k]]
            name = m.mesh(k).name
            mat = black if m.mat(g.matid[0]).name == "black" else pale
            model = geometry(name, verts, faces, mat, True)
            self.parts[i] = put(name, model)
        rack = put("Suspension", None)
        self.parts[m.geom("frame").id] = rack
        box((0, 0, 0.095), (0.024, 0.205, 0.69), black, 0.006, rack)
        for s in [-1, 1]:
            cylinder((0, s * 0.113, -0.245), (0, s * 0.113, 0.458), 0.011, steel, rack)
            for j in range(5):
                box(
                    (-0.014, s * 0.11, 0.144 * j - 0.19),
                    (0.045, 0.038, 0.058),
                    black,
                    0.005,
                    rack,
                )
            # Close-fitting padded harness at shoulder height.
            box((0.043, s * 0.082, 0.012), (0.11, 0.036, 0.036), web, 0.012, rack)
            box((0.035, s * 0.064, -0.12), (0.099, 0.043, 0.05), web, 0.008, rack)
            cylinder(
                (0.005, s * 0.105, -0.18), (0.046, s * 0.067, -0.1), 0.01, steel, rack
            )
            for h in [-0.174, 0.052, 0.321]:
                box((0.009, s * 0.111, h), (0.031, 0.018, 0.042), black, 0.003, rack)
                box((0.01, s * 0.121, h), (0.017, 0.006, 0.022), yellow, 0.002, rack)
        for j in range(5):
            mount = put(f"Load {j}", None)
            self.parts[m.geom(f"box{j}").id] = mount
            box((0, 0, -0.013), (0.166, 0.272, 0.102), yellow, 0.009, mount)
            box((0, 0, 0.049), (0.168, 0.274, 0.031), yellow, 0.007, mount)
            box((0, 0, 0.036), (0.168, 0.273, 0.006), rubber, 0.002, mount)
            for s in (-1, 1):
                for a in (-1, 1):
                    for z in [-0.052, 0.054]:
                        box(
                            (s * 0.069, a * 0.123, z),
                            (0.031, 0.029, 0.022),
                            black,
                            0.004,
                            mount,
                        )
                box((0, s * 0.094, 0), (0.171, 0.017, 0.132), web, 0.003, mount)
                box(
                    (-0.086, s * 0.094, 0.002),
                    (0.006, 0.024, 0.036),
                    steel,
                    0.002,
                    mount,
                )
                box(
                    (-0.09, s * 0.094, 0.002),
                    (0.003, 0.016, 0.023),
                    black,
                    0.001,
                    mount,
                )
                box(
                    (-0.092, s * 0.094, 0.002),
                    (0.003, 0.012, 0.013),
                    steel,
                    0.001,
                    mount,
                )
                for k in [-1, 1]:
                    cylinder(
                        (-0.089, s * 0.094, k * 0.012),
                        (-0.092, s * 0.094, k * 0.012),
                        0.0018,
                        steel,
                        mount,
                        6,
                    )
                for y in [-0.061, -0.037, -0.013, 0.011, 0.035, 0.059]:
                    box(
                        (s * 0.081, y, 0.054),
                        (0.008, 0.01, 0.022),
                        yellow,
                        0.002,
                        mount,
                    )
                box((0, s * 0.137, -0.006), (0.102, 0.004, 0.048), black, 0.002, mount)
                box((0, s * 0.14, 0.027), (0.069, 0.006, 0.009), steel, 0.002, mount)
            mark(mount, f"R / 0{5 - j}", (0, -0.140, -0.007), 0.018, chalk, True)
            box((-0.084, 0, -0.008), (0.005, 0.144, 0.062), black, 0.004, mount)
            box((-0.087, 0.023, -0.008), (0.002, 0.089, 0.048), chalk, 0.001, mount)
            mark(mount, f"0{5 - j}", (-0.089, -0.046, -0.008), 0.038, chalk)
            mark(mount, "RIDGE    /    TRANSIT", (-0.089, 0.023, 0.006), 0.008, black)
            for k in range(24):
                box(
                    (-0.089, 0.059 - 0.003 * k, -0.014),
                    (0.001, 0.0007 * (1 + k % 3), 0.017),
                    rubber,
                    0,
                    mount,
                )
            box((-0.087, 0, -0.051), (0.005, 0.044, 0.005), green, 0.001, mount)

    def update(self, d):
        for key, obj in self.parts.items():
            obj.matrix_world = matrix(d.geom_xpos[key], d.geom_xmat[key])


def bridge(m, d, mid, planks, rock):
    carbon = worn("Steel girder", (0.092, 0.118, 0.135), 0.72)
    zinc = worn("Galvanized metal", (0.46, 0.49, 0.46), 0.74)
    paint = worn("Warning stripe", (0.86, 0.37, 0.045), 0.23)
    cyan = worn("Trail beacon", (0.03, 0.72, 0.72), 0.25)
    ivory = material("Ink", (0.85, 0.84, 0.73))
    for lane in range(3):
        for sign in [-1, 1]:
            g = m.geom(f"hill2_{lane}_{sign}")
            frame = put("Span", None)
            frame["collision"] = g.name
            frame.matrix_world = matrix(d.geom_xpos[g.id], d.geom_xmat[g.id])
            h, w, z = g.size
            for j in range(11):
                x = (j - 5) * 2 * h / 11
                board = box(
                    (x, 0, z - 0.027),
                    (2 * h / 11 - 0.002, 2 * w, 0.054),
                    planks,
                    0.003,
                    frame,
                )
                # Sample a different strip from the timber scan per board.
                offset = Vector([j * 0.148, lane * 0.4, 0.0])
                for vert in board.data.vertices:
                    vert.co += offset
                board.location -= offset
                for edge in [-1, 1]:
                    y = edge * (w - 0.048)
                    cylinder((x, y, z), (x, y, z + 0.0025), 0.009, zinc, frame, 6)
            for edge in [-1, 1]:
                y = edge * (w - 0.045)
                box((0, y, -0.07), (2 * h, 0.059, 0.123), carbon, 0.005, frame)
                box((0, y, -0.12), (2 * h, 0.084, 0.013), zinc, 0.002, frame)
                box(
                    (0, edge * (w - 0.008), 0.012),
                    (2 * h, 0.02, 0.068),
                    carbon,
                    0.003,
                    frame,
                )
                for j in range(6):
                    box(
                        ((j - 2.5) * h / 3, edge * (w - 0.008), z + 0.002),
                        (0.141, 0.02, 0.003),
                        paint,
                        0,
                        frame,
                    )
            if lane == 1:
                g = m.geom(f"stone2_1_{sign}")
                stone = box((0, 0, 0), g.size * 2, rock, 0.048)
                stone.matrix_world = matrix(d.geom_xpos[g.id], d.geom_xmat[g.id])
            id = m.geom(f"stripe2_{lane}_{sign}").id
            stake = put("Trail marker", None)
            stake.matrix_world = matrix(d.geom_xpos[id], d.geom_xmat[id])
            box((0, 0, 0), (0.05, 0.07, 0.19), carbon, 0.006, stake)
            box((0, 0, 0.022), (0.052, 0.072, 0.129), cyan, 0.005, stake)
            box((0, 0, 0.044), (0.053, 0.073, 0.012), ivory, 0.001, stake)
            box((0, 0, -0.07), (0.087, 0.075, 0.043), zinc, 0.004, stake)
        for end in [-1, 1]:
            y = d.geom(f"hill2_{lane}_1").xpos[1]
            box((mid + end * 1.34, y, -0.28), (0.28, 0.78, 0.46), carbon, 0.016)
        box((mid, y, -0.63), (0.19, 0.56, 0.91), carbon, 0.021)
