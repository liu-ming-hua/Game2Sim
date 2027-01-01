import unittest

from env.rules import LIMIT, Game
from policies.plans import choose


class Order(unittest.TestCase):
    def test_condition(self):
        for off, impulse, score, won in [
            ((), 0, 5, True),
            ((), 0.1, 4, False),
            (("condition",), 0.1, 4, True),
        ]:
            g = Game(off)
            for i in range(5):
                if i == 0:
                    g.happen("impact", case=4, impulse_ns=impulse)
                g.happen("dock", station=i, in_bay=True)
                g.happen("press", station=i, in_bay=True)
                self.assertFalse(g.over)
                g.happen("settled", station=i, case=4 - i)
                self.assertEqual(g.station, i + 1)
            self.assertEqual(g.score, score)
            self.assertEqual(g.completed, won)
            self.assertEqual(g.damage[4], impulse * 120)

    def test_wrong_stop_and_duplicate(self):
        g = Game(["terminal"])
        g.happen("dock", station=1, in_bay=True)
        g.happen("dock", station=0, in_bay=False)
        self.assertFalse(g.released)
        g.happen("dock", station=0, in_bay=True)
        self.assertTrue(g.released)
        g.happen("settled", station=0, case=3)
        self.assertEqual(g.score, 0)
        for _ in range(2):
            g.happen("settled", station=0, case=4)
        self.assertEqual(g.score, 1)

    def test_shortcut(self):
        g = Game()
        g.happen("dock", station=0, in_bay=True)
        g.happen("settled", station=0, case=4)
        self.assertFalse(g.released or g.score)

    def test_terminal_failures(self):
        for cause in ("fall", "off_trail", "abandoned", "unconfirmed", "missed_pad"):
            g = Game()
            g.happen(cause)
            g.happen("press", station=0, in_bay=True)
            self.assertTrue(g.over)
            self.assertFalse(g.completed or g.timed_out)
        g = Game()
        g.tick(LIMIT)
        self.assertTrue(g.timed_out)
        with self.assertRaises(ValueError):
            Game(["other"])

    def test_cost(self):
        board = [(1.9, 30), (1.36, 5), (1.72, 6)]
        self.assertEqual(choose(board, 1.55, False), 2)
        self.assertEqual(choose(board, 1.55, True), 1)

    def test_vibration_and_landing(self):
        g = Game(["terminal"])
        g.shake(4, 2.0)
        self.assertAlmostEqual(g.damage[4], 0.064)
        g.happen("dock", station=0, in_bay=True)
        g.happen("landing", case=4, speed_m_s=1.0, impulse_ns=0.4, mass_kg=0.4)
        self.assertAlmostEqual(g.damage[4], 0.064 + 12 * (1 - 0.075) ** 2)
        g.happen("settled", station=0, case=4)
        self.assertEqual(g.score, 0)
        previous = g.damage[4]
        g.shake(4, 100)
        self.assertEqual(previous, g.damage[4])

    def test_damage_cap(self):
        g = Game()
        g.happen("impact", case=3, impulse_ns=1.5)
        self.assertEqual(g.damage[3], 100)
