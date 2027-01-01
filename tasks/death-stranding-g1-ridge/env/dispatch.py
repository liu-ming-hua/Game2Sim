"""Two-hand intake. The base stays free, with both feet on the trail."""

import mujoco as mj
import numpy as np

KP = np.array([440] * 15 + ([90] * 5 + [25] * 2) * 2)
KD = np.array([10] * 15 + ([2] * 5 + [0.55] * 2) * 2)
READY = np.array([-0.21, 0.25, 0, 0.79, 0, -0.58, 0])
PATH = np.array(
    [
        [55, 0.31, 0.218, 0.725],
        [100, 0.322, 0.106, 0.747],
        [120, 0.322, 0.106, 0.747],
        [180, 0.322, 0.106, 0.903],
    ]
)


def arms(robot, k, single):
    m, d = robot.m, robot.d
    target = robot.home.copy()
    if k < 56:
        target[15:22] += (READY - target[15:22]) * k / 55
    else:
        # Mirrored damped least squares. Leave roll free and lead the
        # wrist pitch slightly to counter deflection under load.
        palm = m.geom("left_hand_collision").id
        jac = np.empty((6, m.nv))
        mj.mj_jacGeom(m, d, jac[:3], jac[3:], palm)
        point = [np.interp(k, PATH[:, 0], p) for p in PATH.T[1:]]
        err = point - d.geom_xpos[palm]
        axis = d.body("left_wrist_yaw_link").xmat.reshape(3, 3)[:, 0]
        e = np.cross(axis, [1, 0, 0.145])
        jac[3:] *= 0.115
        a = jac[:, 21:28]
        target[15:22] = (
            d.qpos[22:29]
            + a.T
            @ np.linalg.solve(a @ a.T + np.eye(6) * 0.002, np.r_[err, 0.115 * e])
            * 0.43
        )
    if not single:
        target[22:] = target[15:22] * [1, -1, -1, 1, -1, 1, -1]
    return target


def dispatch(t, single=False):
    r, d, g = t.walker, t.d, t.game
    hands = (t.hand, t.m.geom("right_hand_collision").id)
    box = t.m.geom("box4").id
    clamp = d.body("clamp4")
    parcel = d.body("case4")
    held = 0
    support = [0.0, 0.0]

    def advance(action):
        nonlocal held
        t.action = action
        for _ in range(r.substeps):
            d.ctrl[:29] = (
                d.qfrc_bias[6:35] + (target - d.qpos[7:36]) * KP - d.qvel[6:35] * KD
            )
            mj.mj_step(t.m, d)
            t.physics()
            if action == "lift":
                support[:] = [0.0, 0.0]
                for index, pair in enumerate(d.contact.geom):
                    a, b = sorted(pair)
                    if b == box and a in hands:
                        mj.mj_contactForce(t.m, d, index, t.force)
                        support[hands.index(a)] += float(t.force[0])
                held = held + 1 if min(support) > 0.5 and parcel.xpos[2] > 0.957 else 0

    for k in range(245):
        if g.over:
            return False
        target = arms(r, k, single)
        # Telescoping overhead beam and vertical slide. Aim for the
        # calibrated intake point using the rack frame and slide encoders.
        offset = d.body("slide4").xmat.reshape(3, 3).T @ (
            [0.32, 0, 0.99] - d.body("slide4").xpos
        )
        d.ctrl[39] = np.clip(offset[0] + 0.112, 0, k * 0.007)
        d.ctrl[38] = np.clip(-offset[2], 0, max(0, k - 100) * 0.006)
        advance("scoop" if k < 120 else "lift")
        if held * t.dt < 0.2 or k < 180:
            continue
        jaw = clamp.xpos + clamp.xmat.reshape(3, 3) @ t.m.eq_data[4, 3:6]
        error = np.linalg.norm(jaw - parcel.xpos)
        if error < 0.009 and np.dot(clamp.xquat, parcel.xquat) ** 2 > 0.995:
            g.tell(
                "two_hand_lift",
                case=4,
                rise_m=round(float(parcel.xpos[2] - 0.872), 4),
                support_s=round(held * t.dt, 4),
                normal_n=[round(x, 3) for x in support],
                error_m=round(float(error), 5),
            )
            d.eq_active[4] = 1
            break
    else:
        g.happen("missed_load")
        return False
    initial = target.copy()
    lower, boom = d.ctrl[38:40]
    for k in range(210):
        if g.over:
            return False
        target = initial + (r.home - initial) * np.clip((k - 17) / 70, 0, 1)
        d.ctrl[38] = np.interp(k, [0, 96, 172, 201], [lower, -0.152, -0.152, 0])
        d.ctrl[39] = np.interp(k, [98, 170], [boom, 0])
        d.ctrl[40] = np.clip((k - 50) * 0.02, 0, 1.8)
        advance("stow")
    g.tell("stowed", case=4, height_m=round(float(parcel.xpos[2]), 4))
    return True
