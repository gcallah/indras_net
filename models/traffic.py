"""
A model of traffic jams on a ring road.

After the NetLogo Traffic Basic model: Wilensky, U. (1997). NetLogo
Traffic Basic model. http://ccl.northwestern.edu/netlogo/models/
TrafficBasic. Center for Connected Learning and Computer-Based
Modeling, Northwestern University, Evanston, IL.

Each row of the grid is its own one-lane ring road: cars drive east
(toward higher x) and a car leaving the east edge comes back in at
the west edge. Cars never change lanes and never pass.

Each car has a speed, in cells per period, from 0 to `max_speed`.
Every period, all cars follow the same four rules at once (the
Nagel-Schreckenberg rules):

1. Speed up by 1, up to `max_speed`.
2. Slow down to the gap ahead, so as not to hit the car in front.
3. With probability `slowdown_prob`, slow down by 1 more for no
   reason at all (a driver's attention wanders).
4. Move forward by the speed.

The random slowdowns are enough to start jams on a road with no
obstacles at all. A car that brakes makes the car behind brake, so
a jam's back end grows while its front end drains: the jam drifts
backward along the road although every car in it drives forward.

Cars that moved this period are in the Moving group; cars that are
stuck are in the Stopped group.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "traffic"

MOVING = "Moving cars"
STOPPED = "Stopped cars"

CARS_PER_LANE = "cars_per_lane"
MAX_SPEED = "max_speed"
SLOWDOWN_PROB = "slowdown_prob"
SPEED = "speed"

DEF_CARS_PER_LANE = 12
DEF_MAX_SPEED = 5
DEF_SLOWDOWN_PROB = 0.25


def next_lane(cars, length, max_speed, slowdown_prob, rand=random.random):
    """
    One period on one ring road `length` cells long.
    `cars` maps each car's x to its speed. Return a new dict mapping
    each car's old x to its (new x, new speed). All cars move at once.
    """
    xs = sorted(cars)
    moves = {}
    for i, x in enumerate(xs):
        if len(xs) == 1:
            gap = length - 1
        else:
            ahead = xs[(i + 1) % len(xs)]
            gap = (ahead - x - 1) % length
        speed = min(cars[x] + 1, max_speed)
        speed = min(speed, gap)
        if speed > 0 and rand() < slowdown_prob:
            speed -= 1
        moves[x] = ((x + speed) % length, speed)
    return moves


def get_cars(env):
    """
    Return a dict mapping each lane (y) to a dict mapping each x
    to the car there.
    """
    lanes = {y: {} for y in range(env.height)}
    for grp_nm in (MOVING, STOPPED):
        grp = env.members[grp_nm]
        for nm in grp:
            (x, y) = grp[nm].get_pos()
            lanes[y][x] = grp[nm]
    return lanes


def mean_speed(env):
    """
    The average speed of all the cars (0 if there are none).
    """
    speeds = [car[SPEED] for lane in get_cars(env).values()
              for car in lane.values()]
    return sum(speeds) / len(speeds) if speeds else 0


def traffic_action(env, **kwargs):
    """
    Every car on every lane takes one step, all at once.
    """
    max_speed = acts.get_prop(MAX_SPEED, DEF_MAX_SPEED)
    slowdown_prob = acts.get_prop(SLOWDOWN_PROB, DEF_SLOWDOWN_PROB)
    moving = env.members[MOVING]
    for y, lane in get_cars(env).items():
        speeds = {x: car[SPEED] for x, car in lane.items()}
        moves = next_lane(speeds, env.width, max_speed, slowdown_prob)
        # Free every old cell first, then fill the new ones: a car may
        # move into the cell the car ahead of it has just left.
        for x in lane:
            env.remove_location((x, y))
        for x, car in lane.items():
            (new_x, speed) = moves[x]
            car[SPEED] = speed
            car.set_pos(new_x, y)
            env.add_location(new_x, y, car)
            now_moving = speed > 0
            if now_moving != (car.name in moving):
                (old_grp, new_grp) = ((STOPPED, MOVING) if now_moving
                                      else (MOVING, STOPPED))
                agt.split(env.members[old_grp], car)
                agt.join(env.members[new_grp], car)
    return acts.DONT_MOVE


def create_car(name, i, action=None, **kwargs):
    """
    Create a car. `i` must be unique across the run.
    """
    return acts.Agent(f"car{i}", action=action, attrs={SPEED: 0})


traffic_grps = {
    MOVING: {
        mdl.MBR_CREATOR: create_car,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GREEN,
    },
    STOPPED: {
        mdl.MBR_CREATOR: create_car,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
}


class Traffic(mdl.Model):
    """
    Traffic on ring roads: all of the rules are in the env's action.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, put the cars on the roads,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=traffic_action, random_placing=False)
        self.populate_roads()
        self.create_pop_hist()
        return self.env

    def populate_roads(self):
        """
        Scatter the cars at random along each lane, all stopped.
        """
        per_lane = min(self.get_prop(CARS_PER_LANE, DEF_CARS_PER_LANE),
                       self.width)
        stopped = self.env.members[STOPPED]
        i = 0
        for y in range(self.height):
            for x in random.sample(range(self.width), per_lane):
                car = create_car(STOPPED, i)
                i += 1
                agt.join(stopped, car)
                self.env.place_member(car, xy=(x, y))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return Traffic(serial_obj=serial_obj)
    else:
        return Traffic(MODEL_NAME,
                       grp_struct=traffic_grps,
                       props=props,
                       create_for_test=create_for_test,
                       exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
