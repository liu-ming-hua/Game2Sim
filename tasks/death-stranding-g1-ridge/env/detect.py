"""Integrate normal impulses over a contact episode. Only direct strikes count."""

from env.rules import NUMBERS


class Detector:
    def __init__(self):
        self.impulses = {}
        self.held = 0.0
        self.fired = False

    def step(self, dt, forces, hand, travel):
        self.impulses = {
            pair: self.impulses.get(pair, 0.0) + f * dt for pair, f in forces.items()
        }
        damaged = [
            (pair, value)
            for pair, value in self.impulses.items()
            if value >= NUMBERS["impulse"][1]
        ]
        self.held = self.held + dt if hand and travel >= NUMBERS["press"][1] else 0.0
        pressed = not self.fired and self.held + 1e-10 >= NUMBERS["dwell"][1]
        self.fired |= pressed
        return damaged, pressed
