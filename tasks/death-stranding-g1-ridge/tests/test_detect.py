import unittest

from env.detect import Detector


class Evidence(unittest.TestCase):
    def test_normal_impulse(self):
        for dt in [0.002, 0.001]:
            d = Detector()
            for _ in range(round(0.004 / dt)):
                hits, _ = d.step(dt, {(4, 3): 2}, False, 0.0)
                self.assertFalse(hits)
            d.step(dt, {}, False, 0.0)
            self.assertFalse(d.step(dt, {(4, 3): 1}, False, 0.0)[0])
            hits, _ = d.step(dt, {(4, 3): 15}, False, 0.0)
            self.assertEqual(hits[0][0], (4, 3))

    def test_hand_and_travel_simultaneous(self):
        d = Detector()
        for _ in range(8):
            for pair in [(False, 0.06), (True, 0.009), (True, 0.01)]:
                self.assertFalse(d.step(0.02, {}, *pair)[1])
        self.assertTrue(d.step(0.02, {}, True, 0.01)[1])
        self.assertFalse(d.step(0.05, {}, True, 0.02)[1])
