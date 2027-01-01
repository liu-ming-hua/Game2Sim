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
        p.wait(60)
        self.assertLess(max(abs(t.d.qpos[:2])), 0.12)
        self.assertFalse(t.game.damaged or t.game.score or p.done or t.gate)

    def test_loaded_walk(self):
        from env.sim import Tools, Trip

        t = Trip(48, (), 0.002, None)
        p = Tools(t)
        p.cross(p.map[0].index(max(p.map[0])))
        self.assertTrue(t.gate)
        self.assertFalse(t.game.damaged or p.done)
        self.assertGreater(t.d.qpos[0], 5.0)
