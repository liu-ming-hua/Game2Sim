import unittest
from importlib.util import find_spec

from env.fetch import MODEL, POLICY
from env.scene import describe


class Layout(unittest.TestCase):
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
    and find_spec("onnxruntime"),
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
