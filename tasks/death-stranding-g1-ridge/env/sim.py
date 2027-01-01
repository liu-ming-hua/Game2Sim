"""One continuous physical journey per trial, from a seeded map to the receiving bay."""

import base64
import gzip
import json
import math
import zlib
from contextlib import ExitStack
from pathlib import Path

import mujoco as mj
import numpy as np

from env.detect import Detector
from env.porter import Walker
from env.rules import Game
from env.scene import LANES, STOPS, layout, scene
from env.sensor import capture

LOGS = Path(__file__).resolve().parents[1] / "recordings" / "v6"


class Trip:
    def __init__(self, seed, off, dt, log):
        self.walker = Walker(scene(seed), dt)
        self.m, self.d = self.walker.m, self.walker.d
        self.game = Game(off)
        self.seed = seed
        self.plan = layout(seed)
        self.start = {"map": self.plan, "qpos": self.d.qpos.round(3).tolist()}
        self.detector = Detector()
        self.log = log
        self.written = 0
        self.n = 0
        self.distance = 0.0
        self.dt = dt
        self.action = "start"
        self.command = [0, 0, 0]
        self.gate = False
        self.cases = {self.m.geom(f"box{i}").id: i for i in range(5)}
        self.head = self.m.geom("head_collision").id
        self.touched_flaps = set()
        self.rail = self.m.geom("rail").id
        self.hand = self.m.geom("left_hand_collision").id
        self.buttons = [self.m.geom(f"receipt{i}").id for i in range(5)]
        self.mats = [self.m.geom(f"mat{i}").id for i in range(5)]
        self.switches = [self.m.joint(f"switch{i}").qposadr[0] for i in range(5)]
        self.bodies = [self.m.body(f"case{i}").id for i in range(5)]
        self.rack = self.m.body("rack").id
        self.first_case = min(self.cases)
        self.flaps = {
            i: self.m.geom(i).name
            for i in range(self.m.ngeom)
            if self.m.geom(i).name.startswith("flap")
        }
        self.vel = np.stack([self.d.joint(f"parcel{i}").qvel[:3] for i in range(5)])
        self.indices = np.array(
            [self.m.joint(f"parcel{i}").dofadr[0] for i in range(5)]
        )[:, None] + np.arange(3)
        self.filtered = np.zeros((5, 3))
        self.ignore_until = np.zeros(5)
        self.landing = None
        self.fall_time = None
        self.work = self.tilt = self.peak_acc = self.sway = 0.0
        self.torso = self.m.body("torso_link").id
        self.force = np.empty(6)
        self.renderer = None
        self.record()

    def record(self):
        if self.log is None:
            return
        d = self.d
        # qpos plus the model reproduce every link and camera transform.
        row = {
            "t": round(self.game.seconds, 4),
            "action": self.action,
            "velocity": self.command,
            "qpos": d.qpos.tolist(),
            "qvel": d.qvel.tolist(),
            "ctrl": d.ctrl.tolist(),
            "bodies": d.xpos.round(5).tolist(),
            "rotations": d.xquat.round(5).tolist(),
            "camera": d.cam_xpos.round(5).tolist(),
            "axes": d.cam_xmat.round(5).tolist(),
            "contacts": d.contact.geom.tolist(),
            "points": d.contact.pos.round(5).tolist(),
            "events": self.game.events[self.written :],
            "score": self.game.score,
            "damage": list(self.game.damage),
            "station": self.game.station,
            "ties": d.eq_active.tolist(),
            "rack_rad": d.qpos[36:38].tolist(),
            "work_j": round(self.work, 4),
        }
        if hasattr(self, "sample"):
            row["sensor"] = {
                k: base64.b64encode(zlib.compress(self.sample[k].tobytes(), 1)).decode(
                    "ascii"
                )
                for k in ("rgb", "depth_m")
            }
            row["sensor"].update(
                shape=list(self.sample["rgb"].shape),
                focal=float(self.sample["focal"]),
                origin=self.sample["origin"].tolist(),
                rotation=self.sample["rotation"].tolist(),
            )
            del self.sample
        self.written = len(self.game.events)
        self.log.write(json.dumps(row, separators=(",", ":")) + "\n")

    def in_bay(self):
        x, y = self.d.qpos[:2]
        return bool(abs(x - STOPS[self.game.station]) < 0.35 and abs(y) < 0.24)

    def physics(self):
        d, m, g = self.d, self.m, self.game
        if g.over:
            return
        self.n += 1
        g.tick(self.dt)
        self.work += (
            float(np.maximum(0, d.actuator_force[:-1] * d.actuator_velocity[:-1]).sum())
            * self.dt
        )
        if self.fall_time is not None:
            if g.seconds - self.fall_time >= 0.8:
                for (case, obstacle), impulse in self.detector.impacts(self.dt, {}):
                    g.happen(
                        "impact",
                        case=case,
                        obstacle=obstacle,
                        impulse_ns=round(impulse, 6),
                    )
                g.happen("fall")
        elif d.qpos[2] < 0.51 or d.xmat[1, 8] < 0.55:
            self.fall_time = g.seconds
            g.tell("lost_balance")
        elif abs(d.qpos[1]) > 1.87:
            g.happen("off_trail")
        if g.over:
            return
        i = g.station
        forces = {}
        hand = on_mat = False
        reaction = 0.0
        pairs = d.contact.geom
        for k in np.flatnonzero(
            (pairs[:, 0] >= self.first_case) | (pairs[:, 1] >= self.first_case)
        ):
            a, b = sorted(pairs[k])
            if a == self.head and b in self.flaps and b not in self.touched_flaps:
                self.touched_flaps.add(b)
                g.tell("head_contact", station=i, obstacle=self.flaps[b])
            if a in self.cases and b in self.flaps:
                mj.mj_contactForce(m, d, k, self.force)
                pair = (self.cases[a], self.flaps[b])
                forces[pair] = forces.get(pair, 0.0) + float(self.force[0])
            if (
                self.fall_time is not None
                and b in self.cases
                and a < self.first_case
                and m.geom_bodyid[a] == 0
            ):
                mj.mj_contactForce(m, d, k, self.force)
                pair = (self.cases[b], m.geom(a).name)
                forces[pair] = forces.get(pair, 0.0) + float(self.force[0])
            if b == self.rail and not self.gate:
                self.gate = True
                g.tell("push_gate", link=m.geom(a).name)
            if (a, b) == (self.hand, self.buttons[i]):
                hand = True
            if a == self.mats[i] and self.cases.get(b) == g.parcel:
                on_mat = True
                mj.mj_contactForce(m, d, k, self.force)
                reaction += float(self.force[0])
        for case, _ in forces:
            self.ignore_until[case] = g.seconds + 0.16
        for (case, obstacle), impulse in self.detector.impacts(self.dt, forces):
            g.happen(
                "impact", case=case, obstacle=obstacle, impulse_ns=round(impulse, 6)
            )
        if g.arrived and not g.released and self.fall_time is None:
            travel = float(d.qpos[self.switches[i]])
            if self.detector.press(self.dt, hand, travel):
                g.happen(
                    "press", station=i, in_bay=self.in_bay(), travel_m=round(travel, 4)
                )
        if g.released and on_mat and self.landing is None:
            parcel = g.parcel
            speed = max(0.0, -float(d.cvel[self.bodies[parcel], 5]))
            self.landing = [g.seconds, speed, 0.0]
            d.eq_active[parcel] = 0
            g.tell("touchdown", case=parcel, speed_m_s=round(speed, 5))
        if self.landing is not None and self.landing[2] >= 0:
            self.landing[2] += reaction * self.dt
            if (
                not on_mat
                or d.qvel[self.indices[g.parcel, 2]] >= 0
                or g.seconds - self.landing[0] >= 0.08
            ):
                g.happen(
                    "landing",
                    case=g.parcel,
                    speed_m_s=round(self.landing[1], 5),
                    impulse_ns=round(self.landing[2], 6),
                    mass_kg=self.plan["masses"][g.parcel],
                )
                self.landing[2] = -1
        if g.released and not d.eq_active[g.parcel] and self.fall_time is None:
            body = self.bodies[g.parcel]
            x, y, _z = d.xpos[body]
            inside = abs(x - STOPS[i] + 0.36) < 0.42 and abs(y + 0.8) < 0.343
            velocity = d.cvel[body]
            if self.detector.settled(
                self.dt,
                on_mat,
                inside,
                np.linalg.norm(velocity[3:]),
                np.linalg.norm(velocity[:3]),
            ):
                g.happen(
                    "settled",
                    station=i,
                    case=g.parcel,
                    xyz_m=d.xpos[body].round(3).tolist(),
                )
                self.detector = Detector()
                self.landing = None
        if self.n % round(0.05 / self.dt) == 0 or (
            self.log is not None and self.written < len(g.events)
        ):
            self.record()

    def move(self, action, v=(0.0, 0.0, 0.0), reach=0.0):
        if self.game.over:
            return
        self.action = action
        self.command = list(map(float, v))
        start = self.d.qpos[:2].copy()
        self.walker.drive(v, self.physics, reach)
        self.distance += float(np.linalg.norm(self.d.qpos[:2] - start))
        self.tilt = max(
            self.tilt,
            math.degrees(math.acos(np.clip(self.d.xmat[self.torso, 8], -1, 1))),
        )
        self.sway = max(self.sway, math.degrees(np.linalg.norm(self.d.qpos[36:38])))
        vel = self.d.qvel[self.indices]
        self.filtered = 0.65 * self.filtered + 0.35 * (vel - self.vel) / 0.02
        self.vel = vel.copy()
        if self.fall_time is None:
            for i, acc in enumerate(np.linalg.norm(self.filtered, axis=1)):
                if self.d.eq_active[i] and self.game.seconds > self.ignore_until[i]:
                    self.peak_acc = max(self.peak_acc, float(acc))
                    if not self.game.arrived and acc > 4:
                        self.game.shake(i, float(acc - 4) ** 2 * 0.02)


class Tools:
    def __init__(self, trip):
        self._trip = trip
        self._crest = 5
        self._crossed = False
        self.cruise = self.speed = 0.91

    @property
    def done(self):
        return self._trip.game.over

    @property
    def station(self):
        return self._trip.game.station

    @property
    def height(self):
        return round(max(1.34, 1.55 - 0.144 * self.station), 2)

    @property
    def load_kg(self):
        return round(sum(self._trip.plan["masses"][: 5 - self.station]), 3)

    def _camera(self):
        t = self._trip
        if t.renderer is None:
            from env.look import View

            t.renderer = View(t.seed)
        t.renderer.update(t.d.qpos, t.game.damage)
        return capture(t.renderer)

    def scan(self):
        t = self._trip
        frame = self._camera()
        if t.log:
            t.sample = frame
            t.record()
        return frame

    def observe(self):
        t = self._trip
        frame = self._camera()
        depth = frame["depth_m"]
        return {
            **frame,
            "terrain_deg": t.renderer.slopes(depth),
            "load_kg": self.load_kg,
            "station": self.station,
            "height_m": self.height,
            "damage_pct": list(t.game.damage),
            "seconds": round(t.game.seconds, 3),
            "score": t.game.score,
            "done": self.done,
        }

    def load(self, single=False):
        from env.dispatch import dispatch

        t = self._trip
        if self.done or t.d.eq_active[4] or self.station:
            return False
        ok = dispatch(t, single)
        t.vel = t.d.qvel[t.indices].copy()
        # Approach the swing rail until it no longer obscures the ridge.
        if ok:
            self._follow([(0, 0), (1, 0)], 0.68, "enter")
        return ok and not self.done

    def wait(self, seconds):
        for _ in range(round(50 * seconds)):
            if self.done:
                return
            self._trip.move("wait")

    def _follow(self, path, finish, action):
        t = self._trip
        d = t.d
        xs, ys = zip(*path)
        while not self.done and d.qpos[0] < finish:
            x, y = d.qpos[:2]
            crest = self._crest
            cap = self.speed if abs(x - crest) < 2.0 else self.cruise
            vx = min(cap, max(0.22, (STOPS[self.station] - x) * 0.9))
            vy = np.clip(1.7 * (np.interp(x + 0.56, xs, ys) - y), -0.62, 0.62)
            yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
            c, s = math.cos(yaw), math.sin(yaw)
            t.move(
                action, (vx * c + vy * s, vy * c - vx * s, np.clip(-2 * yaw, -0.5, 0.5))
            )

    def cross(self, lane, scan, speed=0.91, cruise=0.91, balance=True):
        if self._crossed or lane not in range(3):
            raise ValueError("choose one lane for the next ridge")
        t = self._trip
        if not self.station and not t.d.eq_active[4]:
            raise ValueError("load before departure")
        x = self._crest = 10 * self.station + scan["crest"]
        if not (0.4 <= speed <= 1.25 and 0.4 <= cruise <= 1.25):
            raise ValueError("speed outside walking envelope")
        self.speed, self.cruise = speed, cruise
        t.walker.balance = balance
        y = LANES[lane] + scan["center"]
        start = STOPS[self.station] - 10
        t.game.tell(
            "route",
            station=self.station,
            lane=lane,
            rgbd=scan,
            speed=speed,
            cruise=cruise,
            balance=balance,
            load_kg=round(sum(t.plan["masses"][: 5 - self.station]), 3),
        )
        self._follow(
            [
                (start + (1.45 if not self.station else 0.8), 0),
                (x - 1.75, y),
                (x + 1.75, y),
            ],
            x + 1.6,
            f"cross_{lane}",
        )
        if not self.done:
            self._crossed = True
            t.game.tell(
                "passed", station=self.station, y_m=round(float(t.d.qpos[1]), 3)
            )

    def dock(self):
        if not self._crossed:
            raise ValueError("cross before docking")
        t = self._trip
        stop = STOPS[self.station]
        self._follow(
            [(t.d.qpos[0], t.d.qpos[1]), (stop - 1.4, 0), (stop, 0)],
            stop - 0.13,
            "approach",
        )
        self.wait(0.9)
        if not self.done:
            t.game.happen(
                "dock",
                station=self.station,
                in_bay=t.in_bay(),
                distance_m=round(t.distance, 3),
                xy_m=t.d.qpos[:2].round(3).tolist(),
            )

    def confirm(self):
        t = self._trip
        self._reach = 0.0
        for j in range(61):
            if self.done or t.game.released:
                return
            self._reach = min(1, j / 45)
            t.move("confirm", reach=self._reach)

    def collect(self, early=False):
        t = self._trip
        g = t.game
        if self.done or not g.released:
            return False
        i = g.station
        parcel = g.parcel
        body = t.bodies[parcel]
        rail = t.d.ctrl[29 + 2 * parcel : 31 + 2 * parcel]
        for k in range(290):
            if self.done or g.station != i:
                break
            if not t.d.eq_active[parcel]:
                rail[1] = max(-0.04, rail[1] - 0.009)
                t.move("settle")
                continue
            # Unload at rest. Raise the parcel clear, traverse, then lower to contact.
            if k < 80:
                rail[1] = max(-0.039, rail[1] - 0.002)
            if 25 <= k < 105:
                u = (k - 25) / 79
                rail[0] = 0.795 * u * u * (3 - 2 * u)
            if early and k == 110:
                t.d.eq_active[parcel] = 0
                t.game.tell("premature_release", case=parcel)
                continue
            if k >= 110:
                height = t.d.xpos[body, 2] - 0.585
                rail[1] += np.clip(0.084 * (height - 0.018), 0.0014, 0.01)
            t.move(
                "lower" if k >= 110 else "transfer",
                reach=max(0.0, getattr(self, "_reach", 0.0) - k / 17),
            )
        if self.done:
            return g.station != i
        if g.station != i:
            for k in range(85):
                rail[1] = max(0, rail[1] - 0.021)
                if rail[1] <= 0:
                    rail[0] = max(0, rail[0] - 0.023)
                t.move("retract")
                if not rail.any():
                    break
        self._crossed = False
        if g.station == i and not self.done:
            g.happen("missed_pad", xyz_m=t.d.xpos[body].round(3).tolist())
        return g.station != i


def play(policy, seed, off=(), dt=0.002, record=True):
    LOGS.mkdir(parents=True, exist_ok=True)
    name = "-".join([policy.__name__, *sorted(off), str(seed)])
    if Path(name).name != name:
        raise ValueError("expected a simple trial name")
    with ExitStack() as stack:
        stream = None
        if record:
            stream = stack.enter_context(
                gzip.open(LOGS / (name + ".jsonl.gz"), "wt", compresslevel=1)
            )
        trip = Trip(seed, off, dt, stream)
        g = trip.game
        try:
            policy(Tools(trip))
            while trip.fall_time is not None and not g.over:
                trip.move("fall")
            if not g.over:
                g.happen(
                    "unconfirmed" if g.arrived else "abandoned",
                    reason="policy stopped without delivery",
                )
            if stream and len(g.events) > trip.written:
                trip.record()
        finally:
            if trip.renderer is not None:
                trip.renderer.close()
        return {
            "completed": g.completed,
            "timed_out": g.timed_out,
            "seconds": g.seconds,
            "source_score": g.score,
            "benchmark_score": round(
                sum(100 - dmg for dmg in g.damage[5 - g.station :]) / 5, 3
            ),
            "start": trip.start,
            "events": g.events,
            "notes": "ridge v6",
            "metrics": {
                "distance_m": round(trip.distance, 3),
                "tilt_deg": round(trip.tilt, 3),
                "sway_deg": round(trip.sway, 3),
                "peak_filtered_m_s2": round(trip.peak_acc, 3),
                "positive_j_m": round(trip.work / trip.distance, 3)
                if trip.distance
                else None,
                "mean_damage_pct": round(sum(g.damage) / 5, 4),
            },
        }
