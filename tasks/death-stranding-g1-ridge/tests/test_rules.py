import unittest

from env.rules import Game


class Order(unittest.TestCase):
    def test_order(self):
        for off, hit, completed in [
            ((), False, True),
            ((), True, False),
            (("condition",), True, True),
        ]:
            g = Game(off)
            if hit:
                g.happen("impact", case=4)
                g.happen("impact", case=4)
                self.assertEqual(len(g.events), 1)
            g.happen("press", in_bay=True)
            self.assertEqual(g.score, 5 - int(hit))
            self.assertEqual(g.completed, completed)
            self.assertEqual(sum(e["event"] == "delivered" for e in g.events), 5)

    def test_shortcut(self):
        g = Game()
        g.happen("dock", in_bay=True)
        self.assertFalse(g.over)
        g.happen("press", in_bay=False)
        self.assertFalse(g.completed)
        g = Game(["terminal"])
        g.happen("dock", in_bay=True)
        self.assertTrue(g.completed)

    def test_terminal_failures(self):
        for cause in ("fall", "off_trail", "abandoned"):
            g = Game()
            g.happen(cause)
            g.happen("press", in_bay=True)
            self.assertTrue(g.over)
            self.assertFalse(g.completed or g.timed_out)
        g = Game()
        g.tick(100)
        self.assertTrue(g.timed_out)
        with self.assertRaises(ValueError):
            Game(["other"])
