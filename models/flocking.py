"""
A simple flocking model.

Each period every bird finds the nearest other bird it can see.
If that bird is too far away, it turns to face it and flies toward it;
if it is too close, it turns away and flies off.
If the nearest bird is (about) the desired distance away, the bird
drifts toward the centre of the birds it can see, but only if that
does not crowd any other bird; otherwise it stays put.
Over time the birds gather into a flock spaced about the desired
distance apart.
"""

import math
from random import randint

import lib.actions as acts
import lib.model as mdl

MODEL_NAME = "flocking"

BIRD_GROUP = "Birds"
DEF_NUM_BIRDS = 20
DEF_DESIRED_DISTANCE = 2
DEF_SIGHT_RANGE = 50
ACCEPTABLE_DEV = .05
# Birds live on an integer grid, so they can rarely sit exactly at
# the desired distance: allow at least half a cell of slack.
MIN_TOLERANCE = .5
BIRD_MAX_MOVE = 1

ANGLE = "angle"
MAX_MOVE = "max_move"

HALF_CIRCLE = 180
FULL_CIRCLE = 360


def invert_direction(angle):
    """
    Inverts the current angle.
    """
    return (angle + HALF_CIRCLE) % FULL_CIRCLE


def calc_angle(agent1, agent2):
    """
    Calculates the angle (in degrees, 0 - 360) from agent1 to agent2.
    """
    (x1, y1) = agent1.get_pos()
    (x2, y2) = agent2.get_pos()
    angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
    if angle < 0:
        angle += FULL_CIRCLE
    return angle


def nearest_bird(this_bird, sight_range=DEF_SIGHT_RANGE):
    """
    Return (nearest other bird within sight_range, its distance),
    or (None, None) if there is none.
    """
    nearest = None
    nearest_dist = None
    for bird in acts.get_group(BIRD_GROUP).members.values():
        if bird is this_bird or not bird.is_located():
            continue
        dist = acts.get_distance(this_bird, bird)
        if dist <= sight_range and (nearest_dist is None
                                    or dist < nearest_dist):
            nearest = bird
            nearest_dist = dist
    return (nearest, nearest_dist)


def at_desired_distance(dist, desired):
    """
    Is `dist` close enough to the desired distance?
    """
    return abs(dist - desired) <= max(desired * ACCEPTABLE_DEV,
                                      MIN_TOLERANCE)


def move_along(agent, angle, dist):
    """
    Move `agent` up to `dist` cells along heading `angle`, staying on the
    grid. If the target cell is taken, try shorter steps.
    Returns True if the agent moved.
    """
    env = acts.get_even()
    (x, y) = agent.get_pos()
    for step in range(int(dist), 0, -1):
        new_x = round(x + math.cos(math.radians(angle)) * step)
        new_y = round(y + math.sin(math.radians(angle)) * step)
        new_x = min(max(new_x, 0), env.width - 1)
        new_y = min(max(new_y, 0), env.height - 1)
        if (new_x, new_y) == (x, y):
            continue
        if env.is_empty(new_x, new_y):
            env.place_member(agent, xy=(new_x, new_y))
            return True
    return False


def visible_centre(this_bird, sight_range):
    """
    The centre (x, y) of the other birds `this_bird` can see,
    or None if it sees none.
    """
    seen = [b for b in acts.get_group(BIRD_GROUP).members.values()
            if b is not this_bird and b.is_located()
            and acts.get_distance(this_bird, b) <= sight_range]
    if not seen:
        return None
    return (sum(b.get_x() for b in seen) / len(seen),
            sum(b.get_y() for b in seen) / len(seen))


def crowds_others(this_bird, xy, desired):
    """
    Would `this_bird` at `xy` be too close to some other bird?
    """
    for bird in acts.get_group(BIRD_GROUP).members.values():
        if bird is this_bird or not bird.is_located():
            continue
        (x, y) = bird.get_pos()
        dist = math.hypot(x - xy[0], y - xy[1])
        if dist < desired and not at_desired_distance(dist, desired):
            return True
    return False


def cohere(this_bird, desired, sight_range):
    """
    Take one step toward the centre of the birds in sight, if we are not
    already near it and the step does not crowd another bird.
    Returns True if the bird moved.
    """
    centre = visible_centre(this_bird, sight_range)
    (x, y) = this_bird.get_pos()
    if centre is None or math.hypot(centre[0] - x, centre[1] - y) <= desired:
        return False
    angle = math.degrees(math.atan2(centre[1] - y, centre[0] - x))
    env = acts.get_even()
    new_xy = (min(max(round(x + math.cos(math.radians(angle))), 0),
                  env.width - 1),
              min(max(round(y + math.sin(math.radians(angle))), 0),
                  env.height - 1))
    if (env.is_empty(*new_xy) and new_xy != (x, y)
            and not crowds_others(this_bird, new_xy, desired)):
        this_bird[ANGLE] = angle % FULL_CIRCLE
        env.place_member(this_bird, xy=new_xy)
        return True
    return False


def bird_action(this_bird, **kwargs):
    """
    Find the nearest bird: head toward it if it is too far away, or away
    from it if it is too close. If it is at the desired distance, drift
    toward the centre of the birds in sight (see `cohere()`).
    If no bird is in sight, keep flying the current heading.
    Returns True if the bird moved.
    """
    desired = acts.get_prop("bird_range", DEF_DESIRED_DISTANCE)
    sight_range = acts.get_prop("sight_range", DEF_SIGHT_RANGE)
    (other, dist) = nearest_bird(this_bird, sight_range)
    if other is not None:
        if at_desired_distance(dist, desired):
            return cohere(this_bird, desired, sight_range)
        this_bird[ANGLE] = calc_angle(this_bird, other)
        if dist < desired:
            this_bird[ANGLE] = invert_direction(this_bird[ANGLE])
    return move_along(this_bird, this_bird[ANGLE], this_bird[MAX_MOVE])


def bird_agent_action(this_bird, **kwargs):
    """
    The action the engine calls: we do our own moving, so never ask
    the engine to move us.
    """
    bird_action(this_bird)
    return acts.DONT_MOVE


def create_bird(name, i, action=bird_agent_action, **kwargs):
    """
    Creates a bird with a numbered name and an action function
    making it flock.
    """
    return acts.Agent(name + str(i), action=action,
                      attrs={MAX_MOVE: BIRD_MAX_MOVE,
                             ANGLE: randint(0, FULL_CIRCLE - 1)})


def mean_nearest_dist():
    """
    The mean distance from each bird to its nearest neighbour.
    """
    dists = []
    for bird in acts.get_group(BIRD_GROUP).members.values():
        (other, dist) = nearest_bird(bird, math.inf)
        if other is not None:
            dists.append(dist)
    return sum(dists) / len(dists) if dists else 0.0


def flock_spread():
    """
    The mean distance of the birds from their centre: shrinks as
    they flock together.
    """
    birds = [b for b in acts.get_group(BIRD_GROUP).members.values()
             if b.is_located()]
    if not birds:
        return 0.0
    cx = sum(b.get_x() for b in birds) / len(birds)
    cy = sum(b.get_y() for b in birds) / len(birds)
    return sum(math.hypot(b.get_x() - cx, b.get_y() - cy)
               for b in birds) / len(birds)


def sky_action(env, **kwargs):
    """
    Report how tightly the birds are flocking.
    """
    env.user.tell(f"Mean nearest-bird distance: {mean_nearest_dist():.2f}; "
                  + f"flock spread: {flock_spread():.2f}")


flocking_grps = {
    BIRD_GROUP: {
        mdl.MBR_CREATOR: create_bird,
        mdl.MBR_ACTION: bird_agent_action,
        mdl.NUM_MBRS: DEF_NUM_BIRDS,
        mdl.NUM_MBRS_PROP: "num_birds",
        mdl.COLOR: acts.BLUE,
    },
}


class Flocking(mdl.Model):
    """
    The flocking model: the base Model does all we need,
    except that it cannot be built from a serialized object.
    """

    def __init__(self, model_nm=MODEL_NAME, serial_obj=None, **kwargs):
        if serial_obj is not None:
            from APIServer import model_singleton
            model_singleton.instance = self
            self.num_switches = 0
            self.agents = {}
            self.create_from_serial_obj(serial_obj)
        else:
            super().__init__(model_nm, **kwargs)


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Flocking(serial_obj=serial_obj)
    return Flocking(MODEL_NAME,
                    grp_struct=flocking_grps,
                    props=props,
                    env_action=sky_action,
                    create_for_test=create_for_test,
                    exec_key=exec_key)


def main():
    """
    Run the model from the command line.
    """
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
