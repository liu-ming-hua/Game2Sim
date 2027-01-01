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
from env.scene import DOCK, LANES, layout, scene

LOGS = Path(__file__).resolve().parents[1] / "recordings"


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
        self.dt = dt
        self.action = "start"
        self.command = [0, 0, 0]
        self.gate = False
        self.cases = {self.m.geom(f"box{i}").id: i for i in range(5)}
        self.rail = self.m.geom("rail").id
        self.hand = self.m.geom("left_hand_collision").id
        self.button = self.m.geom("receipt").id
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
            "damaged": sorted(self.game.damaged),
        }
        self.written = len(self.game.events)
        self.log.write(json.dumps(row, separators=(",", ":")) + "\n")

    def in_bay(self):
        return all(
            DOCK - 0.85 <= self.d.geom_xpos[i, 0] <= DOCK + 0.3
            and abs(self.d.geom_xpos[i, 1]) < 0.5
            for i in self.cases
        )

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
        hand = False
        forces = {}
        pairs = d.contact.geom
        # The trailing bodies are the gate, overhead flaps and terminal.
        for k in np.flatnonzero(
            (pairs[:, 0] >= self.rail) | (pairs[:, 1] >= self.rail)
        ):
            a, b = sorted(pairs[k])
            if a in self.cases and b in self.flaps:
                mj.mj_contactForce(m, d, k, self.force)
                pair = (self.cases[a], self.flaps[b])
                forces[pair] = forces.get(pair, 0.0) + float(self.force[0])
            if b == self.rail and not self.gate:
                self.gate = True
                g.tell("push_gate", link=m.geom(a).name)
            if (a, b) == (self.hand, self.button):
                hand = True
        damage, pressed = self.detector.step(self.dt, forces, hand, d.qpos[-1])
        for (i, obstacle), impulse in damage:
            g.happen("impact", case=i, obstacle=obstacle, impulse_ns=round(impulse, 5))
        if pressed:
            g.happen(
                "press", in_bay=self.in_bay(), travel_m=round(float(d.qpos[-1]), 4)
            )
        if self.n % round(0.05 / self.dt) == 0 or (
            self.log is not None and self.written < len(g.events)
        ):
            self.record()

    def move(self, action, v=(0.0, 0.0, 0.0), reach=0.0):
        if self.game.over:
            return
        self.action = action
        self.command = list(map(float, v))
        self.walker.drive(v, self.physics, reach)


class Tools:
    def __init__(self, trip):
        self._trip = trip
        self._i = 0
        self._last = (2.4, 0.0)

    @property
    def done(self):
        return self._trip.game.over

    @property
    def map(self):
        return tuple(
            tuple(round(z, 2) for z in h) for _, h in self._trip.plan["portals"]
        )

    def observe(self):
        t = self._trip
        if t.renderer is None:
            from env.look import View

            t.renderer = View(t.seed)
        t.renderer.update(t.d.qpos, t.game.damaged)
        return {
            "rgb": t.renderer.eyes(),
            "clearances": self.map,
            "next": self._i,
            "stack_m": 1.55,
            "damaged": sorted(t.game.damaged),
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
            vx = min(0.67, max(0.2, (DOCK - x) * 0.9))
            yd = np.interp(x + 0.58, xs, ys)
            vy = np.clip(1.7 * (yd - y), -0.58, 0.58)
            yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
            c, s = math.cos(yaw), math.sin(yaw)
            t.move(
                action, (vx * c + vy * s, vy * c - vx * s, np.clip(-2 * yaw, -0.5, 0.5))
            )

    def cross(self, lane):
        if self._i >= 4 or lane not in range(3):
            raise ValueError("choose a lane at the next portal")
        t = self._trip
        x = t.plan["portals"][self._i][0]
        y = LANES[lane]
        t.game.tell("route", portal=self._i, lane=lane)
        self._follow(
            [self._last, (x - 1, y), (x + 1, y)], x + 0.65, "cross_" + str(lane)
        )
        if not self.done:
            t.game.tell("passed", portal=self._i, y_m=round(float(t.d.qpos[1]), 3))
            self._last = (x + 1, y)
            self._i += 1

    def dock(self):
        if self._i != 4:
            raise ValueError("cross all four portals before docking")
        self._follow([self._last, (DOCK - 1, 0), (DOCK, 0)], DOCK - 0.14, "approach")
        self.wait(1.0)
        if not self.done:
            self._trip.game.happen("dock", in_bay=self._trip.in_bay())

    def confirm(self):
        for j in range(95):
            if self.done:
                return
            self._trip.move("confirm", reach=min(1, j / 45))


def play(policy, seed, off=(), dt=0.002, record=True):
    LOGS.mkdir(exist_ok=True)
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
            "benchmark_score": 20 * g.score,
            "start": trip.start,
            "events": g.events,
            "notes": "ridge v1",
        }
