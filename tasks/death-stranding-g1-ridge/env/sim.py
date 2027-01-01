"""One continuous physical journey per trial, from a seeded map to the receiving bay."""

import gzip
import json
import math
from contextlib import ExitStack
from pathlib import Path

import mujoco as mj
import numpy as np

from env.detect import Detector
from env.porter import Walker
from env.rules import Game
from env.scene import LANES, RUN, STOPS, layout, scene

LOGS = Path(__file__).resolve().parents[1] / "recordings" / "v2"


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
            "wrench": d.xfrc_applied[self.bodies].tolist(),
        }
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
        if d.qpos[2] < 0.51 or d.xmat[1, 8] < 0.55:
            g.happen("fall")
        elif abs(d.qpos[1]) > 1.87:
            g.happen("off_trail")
        if g.over:
            return
        i = g.station
        forces = {}
        hand = on_mat = False
        pairs = d.contact.geom
        for k in np.flatnonzero(
            (pairs[:, 0] >= self.first_case) | (pairs[:, 1] >= self.first_case)
        ):
            a, b = sorted(pairs[k])
            if a in self.cases and b in self.flaps:
                mj.mj_contactForce(m, d, k, self.force)
                pair = (self.cases[a], self.flaps[b])
                forces[pair] = forces.get(pair, 0.0) + float(self.force[0])
            if b == self.rail and not self.gate:
                self.gate = True
                g.tell("push_gate", link=m.geom(a).name)
            if (a, b) == (self.hand, self.buttons[i]):
                hand = True
            if a == self.mats[i] and self.cases.get(b) == g.parcel:
                on_mat = True
        for (case, obstacle), impulse in self.detector.impacts(self.dt, forces):
            g.happen(
                "impact", case=case, obstacle=obstacle, impulse_ns=round(impulse, 6)
            )
        if g.arrived and not g.released:
            travel = float(d.qpos[self.switches[i]])
            if self.detector.press(self.dt, hand, travel):
                g.happen(
                    "press", station=i, in_bay=self.in_bay(), travel_m=round(travel, 4)
                )
        if g.released and not d.eq_active[g.parcel]:
            body = self.bodies[g.parcel]
            x, y, _z = d.xpos[body]
            inside = abs(x - STOPS[i] + 1.39) < 0.70 and abs(y) < 0.65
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


class Tools:
    def __init__(self, trip):
        self._trip = trip
        self._crossed = False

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
    def board(self):
        plan = self._trip.plan
        i = self.station
        gaps = plan["portals"][i][1] if i < len(plan["portals"]) else [9.99] * 3
        return tuple(
            (round(h, 2), round(100 * r / RUN, 1))
            for h, r in zip(gaps, plan["paths"][i][1])
        )

    def observe(self):
        t = self._trip
        if t.renderer is None:
            from env.look import View

            t.renderer = View(t.seed)
        t.renderer.update(t.d.qpos, t.game.damage)
        return {
            "rgb": t.renderer.eyes(),
            "board": self.board if not self.done else (),
            "station": self.station,
            "height_m": self.height,
            "damage_pct": list(t.game.damage),
            "seconds": round(t.game.seconds, 3),
            "score": t.game.score,
            "done": self.done,
        }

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
            vx = min(0.91, max(0.22, (STOPS[self.station] - x) * 0.9))
            vy = np.clip(1.7 * (np.interp(x + 0.56, xs, ys) - y), -0.62, 0.62)
            yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
            c, s = math.cos(yaw), math.sin(yaw)
            t.move(
                action, (vx * c + vy * s, vy * c - vx * s, np.clip(-2 * yaw, -0.5, 0.5))
            )

    def cross(self, lane):
        if self._crossed or lane not in range(3):
            raise ValueError("choose one lane for the next ridge")
        t = self._trip
        x = t.plan["paths"][self.station][0]
        y = LANES[lane]
        start = STOPS[self.station] - 10
        t.game.tell(
            "route",
            station=self.station,
            lane=lane,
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

    def collect(self):
        t = self._trip
        g = t.game
        if self.done or not g.released:
            return False
        i = g.station
        body = t.bodies[g.parcel]
        t.d.eq_active[g.parcel] = 0
        # A short powered push from the rack and its equal reaction.
        force = np.array([-31.0, 0.0, 27.0]) * t.m.body_mass[body]
        for k in range(105):
            if k < 3:
                t.d.xfrc_applied[body, :3] = force
                t.d.xfrc_applied[t.rack, :3] = -force
            else:
                t.d.xfrc_applied[:] = 0
            t.move("unload", reach=max(0.0, getattr(self, "_reach", 0.0) - k / 17))
            if self.done or g.station != i:
                break
        t.d.xfrc_applied[:] = 0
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
            "notes": "ridge v2",
        }
