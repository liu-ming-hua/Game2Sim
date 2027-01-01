import os
import unittest
from importlib.util import find_spec

from env.fetch import MODEL, POLICY
from env.scene import describe

if not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")


class Layout(unittest.TestCase):
    def test_fourth_pass(self):
        from policies.plans import choose

        for seed in range(1000, 1160):
            terrain = describe(seed)["layout"]
            rises = terrain["paths"][3][1]
            gaps = terrain["portals"][3][1]
            board = [(gap, 100 * rise / 1.55) for gap, rise in zip(gaps, rises)]
            direct = choose(board, 1.34, True)
            safe = choose(board, 1.34, False)
            self.assertEqual(direct, rises.index(min(rises)))
            self.assertLess(gaps[direct], 1.34)
            self.assertGreaterEqual(gaps[safe], 1.6)
            self.assertLess(rises[direct], rises[safe])
            self.assertLessEqual(rises[safe], 0.16)

    def test_routes(self):
        layouts = set()
        for seed in range(1000, 1160):
            row = describe(seed)
            self.assertFalse(row["problems"])
            self.assertEqual(row, describe(seed))
            layouts.add(str(row["layout"]))
        self.assertEqual(len(layouts), 160)


@unittest.skipUnless(
    MODEL.exists()
    and POLICY.exists()
    and find_spec("mujoco")
    and find_spec("onnxruntime")
    and find_spec("moderngl"),
    "fetch the G1 and install requirements",
)
class Physics(unittest.TestCase):
    def test_reset_and_idle(self):
        from env.sim import Tools, Trip

        t = Trip(90, (), 0.002, None)
        self.assertEqual(t.start, Trip(90, (), 0.002, None).start)
        p = Tools(t)
        p.wait(5)
        self.assertLess(max(abs(t.d.qpos[:2])), 0.12)
        self.assertFalse(any(t.game.damage) or t.game.score or p.done or t.gate)

    def test_observe(self):
        import numpy as np

        from env.sim import Tools, Trip

        t = Trip(0, (), 0.002, None)
        robot = Tools(t)

        def snapshot():
            pos, vel, seconds = t.d.qpos.copy(), t.d.qvel.copy(), t.game.seconds
            obs = robot.observe()
            np.testing.assert_array_equal(t.d.qpos, pos)
            np.testing.assert_array_equal(t.d.qvel, vel)
            self.assertEqual(t.game.seconds, seconds)
            self.assertEqual(obs["rgb"].shape, (360, 640, 3))
            self.assertEqual(obs["rgb"].dtype, np.uint8)
            self.assertEqual(obs["depth_m"].shape, (360, 640))
            self.assertTrue(np.isfinite(obs["depth_m"]).all())
            self.assertGreater(obs["depth_m"].min(), 0)
            self.assertEqual(len(obs["terrain_deg"]), 3)
            self.assertTrue(
                all(x is None or np.isfinite(x) for x in obs["terrain_deg"])
            )
            self.assertEqual(obs["seconds"], round(seconds, 3))
            self.assertEqual(obs["damage_pct"], t.game.damage)
            self.assertEqual(obs["score"], t.game.score)
            self.assertEqual(obs["station"], robot.station)
            self.assertEqual(obs["load_kg"], robot.load_kg)
            self.assertEqual(obs["height_m"], robot.height)
            self.assertEqual(obs["done"], robot.done)
            return obs

        try:
            start = snapshot()
            self.assertTrue(robot.load())
            loaded = snapshot()
            self.assertGreater(loaded["seconds"], start["seconds"])
            self.assertFalse(np.array_equal(start["rgb"], loaded["rgb"]))
            self.assertFalse(np.array_equal(start["depth_m"], loaded["depth_m"]))
            self.assertTrue(any(x is not None for x in loaded["terrain_deg"]))
        finally:
            if t.renderer is not None:
                t.renderer.close()

    def test_live_sensor_matches_observation(self):
        import numpy as np

        from env.sim import Tools, Trip
        from policies.vision import estimate

        trip = Trip(3, (), 0.002, None)
        robot = Tools(trip)
        try:
            self.assertTrue(robot.load())
            frame = robot.scan()
            obs = robot.observe()
            for key in ("rgb", "depth_m", "rotation", "origin", "focal"):
                np.testing.assert_array_equal(frame[key], obs[key])
            self.assertIsNotNone(estimate(frame, 0))
            self.assertLess(np.mean(frame["rgb"].max(axis=2) == 0), 0.02)
            self.assertTrue(np.any(frame["depth_m"] > 8))
            # Reconstruct pixels through the calibrated camera at the first gate.
            self.assertAlmostEqual(frame["focal"], 180 / np.tan(np.deg2rad(79 / 2)))
            self.assertAlmostEqual(
                estimate(frame, 0)["crest"], trip.plan["paths"][0][0], delta=0.06
            )
        finally:
            if trip.renderer is not None:
                trip.renderer.close()

    def test_loaded_walk(self):
        from env.sim import Tools, Trip

        t = Trip(48, (), 0.002, None)
        p = Tools(t)
        from policies.plans import choose
        from policies.vision import estimate

        self.assertFalse(t.d.eq_active[4])
        self.assertTrue(p.load())
        lift = t.game.events[0]
        self.assertEqual(lift["event"], "two_hand_lift")
        self.assertGreaterEqual(lift["support_s"], 0.20)
        self.assertGreater(min(lift["normal_n"]), 0.5)
        self.assertLess(lift["error_m"], 0.009)
        self.addCleanup(lambda: t.renderer.close() if t.renderer else None)
        frame = p.scan()
        scan = estimate(frame, 0)
        frame["rgb"][:] = 0
        self.assertIsNone(estimate(frame, 0))
        self.assertAlmostEqual(scan["center"], t.plan["bends"][0], delta=0.04)
        self.assertAlmostEqual(scan["crest"], t.plan["paths"][0][0], delta=0.06)
        p.cross(choose(scan["board"], p.height, False), scan)
        self.assertTrue(t.gate)
        self.assertFalse(any(t.game.strikes) or p.done)
        self.assertGreater(t.d.qpos[0], 5.0)
        p.dock()
        self.assertFalse(p.collect())
        self.assertTrue(t.d.eq_active.all())
        p.confirm()
        self.assertTrue(p.collect())
        self.assertEqual(t.d.eq_active.tolist(), [1, 1, 1, 1, 0])
        self.assertEqual(t.game.score, 1)
        self.assertAlmostEqual(t.d.body("case4").xpos[2], 0.585, places=2)
        events = [x["event"] for x in t.game.events]
        self.assertLess(events.index("authorized"), events.index("touchdown"))
        self.assertLess(events.index("landing"), events.index("delivered"))
        self.assertTrue(any(t.game.vibration))
        self.assertLess(t.game.handling[4], 1.0)
        self.assertGreater(t.sway, 0.0)
        self.assertGreater(t.work, 0.0)

    def test_one_hand(self):
        from env.sim import Tools, Trip

        t = Trip(60, (), 0.002, None)
        self.assertFalse(Tools(t).load(single=True))
        self.assertFalse(t.d.eq_active[4])
        self.assertEqual(t.game.events[-1]["event"], "missed_load")
