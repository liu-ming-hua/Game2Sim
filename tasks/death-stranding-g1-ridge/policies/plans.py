"""All baselines use the same gait, hand, route tracker and powered rack."""


def choose(board, height, straight, surface=None):
    costs = []
    for lane, (gap, grade) in enumerate(board):
        if not straight and gap < height + 0.07:
            continue
        rough = surface["rough_mm"][lane] if surface else 0
        penalty = (grade / 6) ** 2 + (rough / 20) ** 2
        costs.append((abs(1 - lane) * 2.32 + penalty, lane))
    return min(costs)[1]


def deliver(
    robot,
    *,
    ignore=False,
    ignore_fourth=False,
    skip=False,
    mode="adaptive",
    early=False,
):
    if not robot.load():
        return
    from policies.vision import estimate

    while not robot.done:
        s = estimate(robot.scan(), robot.station)
        if s is None:
            return
        skip_clearance = ignore or (ignore_fourth and robot.station == 3)
        lane = choose(s["board"], robot.height, skip_clearance, s)
        cruise = 0.91
        risk = (
            abs(s["bank_deg"]) / 3
            + s["rough_mm"][lane] / 20
            + int(robot.station == 2)
            + robot.load_kg / 2
        )
        speed = round(max(0.77, 0.87 - 0.05 * risk), 2)
        if mode == "v2":
            lane = choose(s["board"], robot.height, False)
            speed = cruise
        if mode == "fastest":
            speed = cruise = 1.17
        if mode == "no_slowdown":
            speed = cruise
        robot.cross(lane, s, speed, cruise, mode not in ("no_balance", "v2"))
        if robot.done:
            return
        robot.dock()
        if skip and robot.station == 4:
            robot.collect()
            return
        robot.confirm()
        if not robot.collect(early):
            return


def win(robot):
    deliver(robot)


def lose(robot):
    deliver(robot, ignore=True)


def ignore_fourth(robot):
    """Use the winning policy except for the clearance check on leg four."""
    deliver(robot, ignore_fourth=True)


def shortcut(robot):
    deliver(robot, skip=True)


def fastest(robot):
    deliver(robot, mode="fastest")


def no_slowdown(robot):
    deliver(robot, mode="no_slowdown")


def no_balance(robot):
    deliver(robot, mode="no_balance")


def v2_policy(robot):
    deliver(robot, mode="v2")


def early_release(robot):
    deliver(robot, early=True)


def nothing(robot):
    robot.wait(2)


def one_hand(robot):
    robot.load(single=True)
