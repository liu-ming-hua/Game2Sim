"""Condition order. A switch or a collision is a detector event, never a plan name."""

RULES = {
    "condition": "All five cases must pass the undamaged order.",
    "terminal": "Arrival must be acknowledged by the hand-operated terminal.",
}
NUMBERS = {
    "count": (None, 5, "cases", "own order"),
    "limit": (None, 100, "s", "own runaway guard"),
    "impulse": (None, 0.012, "N s", "own threshold for a broken shock indicator"),
    "press": (None, 0.01, "m", "own physical terminal"),
    "dwell": (None, 0.04, "s", "own debounce"),
}


class Game:
    def __init__(self, off=()):
        self.off = set(off)
        if self.off - RULES.keys():
            raise ValueError("unknown rule")
        self.over = self.completed = self.timed_out = False
        self.damaged = set()
        self.seconds = 0.0
        self.score = 0
        self.events = []
        self.arrived = False

    def tell(self, event, **facts):
        self.events.append(
            {"event": event, "t": round(self.seconds, 4), "score": self.score, **facts}
        )

    def tick(self, dt):
        if not self.over:
            self.seconds += dt
            if self.seconds >= NUMBERS["limit"][1] - 1e-8:
                self.happen("watchdog")

    def happen(self, event, **facts):
        if self.over:
            return
        if event == "impact":
            i = facts["case"]
            if i in self.damaged:
                return
            self.damaged.add(i)
            self.tell(event, **facts)
        elif event in ("fall", "off_trail", "watchdog", "unconfirmed", "abandoned"):
            self.over = True
            self.timed_out = event == "watchdog"
            self.tell(event, **facts)
        elif event in ("dock", "press"):
            self.arrived = bool(facts["in_bay"])
            self.tell(event, **facts)
            if not self.arrived:
                return
            if event == "dock" and "terminal" not in self.off:
                return
            for i in range(NUMBERS["count"][1]):
                intact = i not in self.damaged
                if intact:
                    self.score += 1
                self.tell("delivered", case=i, intact=intact)
            self.completed = not self.damaged or "condition" in self.off
            self.over = True
            self.tell(
                "order_complete" if self.completed else "condition_failed",
                damaged=sorted(self.damaged),
            )
        else:
            raise ValueError(event)
