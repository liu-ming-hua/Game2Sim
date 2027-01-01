"""All plans share the public map and physical tools."""


def deliver(robot, straight=False, skip=False):
    for heights in robot.map:
        if robot.done:
            return
        # A posted cross-section shows three clearances in left, center, right order.
        robot.cross(1 if straight else heights.index(max(heights)))
    if not robot.done:
        robot.dock()
    if not robot.done and not skip:
        robot.confirm()


def win(robot):
    deliver(robot)


def lose(robot):
    deliver(robot, straight=True)


def shortcut(robot):
    deliver(robot, skip=True)


def nothing(robot):
    robot.wait(2)
