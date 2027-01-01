"""A depot accepts a distinct parcel only after release and settling."""

COUNT = 5
LIMIT = 165
TOLERANCE = 10.0
RULES = {
    "condition": "Each delivered parcel must have at most 10% damage.",
    "terminal": "A physical hand press is needed to open the active tie.",
}


class Game:
    def __init__(self, off=()):
        self.off = set(off)
        if self.off - RULES.keys():
            raise ValueError("unknown rule")
        self.over = self.completed = self.timed_out = False
        self.seconds = 0.0
        self.score = 0
        self.events = []
        self.damage = [0.0] * COUNT
        self.vibration = [0.0] * COUNT
        self.handling = [0.0] * COUNT
        self.strikes = [0.0] * COUNT
        self.station = 0
        self.arrived = self.released = False

    @property
    def parcel(self):
        return COUNT - 1 - self.station

    def tell(self, event, **facts):
        self.events.append(
            dict(event=event, t=round(self.seconds, 4), score=self.score, **facts)
        )

    def tick(self, dt):
        if not self.over:
            self.seconds += dt
            if self.seconds >= LIMIT - 1e-8:
                self.happen("watchdog")

    def shake(self, case, dose):
        if self.over or not 0 <= case <= self.parcel:
            return
        loss = 0.032 * dose
        self.vibration[case] += min(loss, 100 - self.damage[case])
        self.damage[case] = min(100.0, self.damage[case] + loss)

    def happen(self, event, **facts):
        if self.over:
            return
        if event in (
            "fall",
            "off_trail",
            "watchdog",
            "unconfirmed",
            "abandoned",
            "missed_pad",
            "missed_load",
        ):
            self.over = True
            self.timed_out = event == "watchdog"
            self.tell(event, **facts)
        elif event == "impact":
            i = facts["case"]
            if not 0 <= i <= self.parcel:
                return
            self.strikes[i] += min(100 - self.damage[i], facts["impulse_ns"] * 120)
            self.damage[i] = round(
                min(100.0, self.damage[i] + facts["impulse_ns"] * 120), 3
            )
            self.tell(event, damage_pct=self.damage[i], **facts)
        elif event == "landing":
            i = self.parcel
            if not self.released or facts["case"] != i:
                return
            # Use the larger measure of the same arrest, never charge it twice.
            severity = max(
                facts["speed_m_s"], facts["impulse_ns"] / facts["mass_kg"] - 0.13
            )
            loss = 12 * max(0.0, severity - 0.075) ** 2
            self.handling[i] += min(loss, 100 - self.damage[i])
            self.damage[i] = min(100.0, self.damage[i] + loss)
            self.tell(event, damage_pct=round(self.damage[i], 4), **facts)
        elif event in ("dock", "press"):
            if self.released or facts["station"] != self.station or not facts["in_bay"]:
                return
            if event == "press" and not self.arrived:
                return
            self.arrived = True
            self.tell(event, **facts)
            if event == "press" or "terminal" in self.off:
                self.released = True
                self.tell("authorized", case=self.parcel, station=self.station)
        elif event == "settled":
            if (
                not self.released
                or facts["station"] != self.station
                or facts["case"] != self.parcel
            ):
                return
            damage = self.damage[self.parcel]
            self.score += int(damage <= TOLERANCE)
            self.tell(
                "delivered",
                damage_pct=round(damage, 4),
                vibration_pct=round(self.vibration[self.parcel], 4),
                handling_pct=round(self.handling[self.parcel], 4),
                strike_pct=round(self.strikes[self.parcel], 4),
                **facts,
            )
            self.station += 1
            self.arrived = self.released = False
            if self.station == COUNT:
                self.completed = self.score == COUNT or "condition" in self.off
                self.over = True
                self.tell(
                    "order_complete" if self.completed else "condition_failed",
                    damage_pct=[round(v, 4) for v in self.damage],
                )
        else:
            raise ValueError(event)
