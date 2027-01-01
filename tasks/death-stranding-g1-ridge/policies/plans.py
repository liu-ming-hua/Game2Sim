"""Choose among climbable routes with the same delivery skills."""


def choose(board, height, straight):
    choices = []
    for lane, (gap, grade) in enumerate(board):
        if not straight and gap < height + 0.07:
            continue
        # Penalize high gradients. A metre of extra lateral travel costs time.
        effort = abs(1 - lane) * 2.32 + (grade / 6) ** 2
        choices.append((effort, lane))
    return min(choices)[1]


def deliver(robot, straight=False, skip=False):
    while not robot.done:
        lane = choose(
            robot.board,
            robot.height,
            straight,
        )
        robot.cross(lane)
        if robot.done:
            return
        robot.dock()
        if skip and robot.station == 4:
            robot.collect()
            return
        robot.confirm()
        if not robot.collect():
            return


def win(robot):
    deliver(robot)


def lose(robot):
    deliver(robot, straight=True)


def shortcut(robot):
    deliver(robot, skip=True)


def nothing(robot):
    robot.wait(2)
