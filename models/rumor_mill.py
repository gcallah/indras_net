"""
Rumor Mill: how a rumour spreads through a population on a grid.

After the NetLogo Rumor Mill model: Wilensky, U. (1997). NetLogo Rumor
Mill model. http://ccl.northwestern.edu/netlogo/models/RumorMill.
Center for Connected Learning and Computer-Based Modeling,
Northwestern University, Evanston, IL.

The rules:
- Every cell of the grid holds one person. The grid wraps around at
  its edges (it is a torus), so everyone has the same number of
  neighbours.
- At the start, `num_initial_tellers` people know the rumour: they sit
  at the centre of the grid, or at random spots if `random_start` is
  set. Everyone else has not heard it yet.
- Each period, everyone who has heard the rumour tells it to ONE
  neighbour picked at random: one of the 4 neighbours above, below,
  left and right (`neighborhood` = 4), or one of the 8 surrounding
  cells (`neighborhood` = 8). Telling someone who already knows is
  wasted breath. Everyone told this period knows it from next period.

Nobody plans the outcome, yet the number who have heard traces an
S-shaped curve: slow at first (only a few tellers), fast in the middle
(a growing ring of tellers), and slow again at the end (most tellers
waste their breath on people who already know).
The population history of the two groups shows this curve.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "rumor_mill"

HEARD = "Heard it"
NOT_YET = "Not yet"

NUM_TELLERS = "num_initial_tellers"
RANDOM_START = "random_start"
NEIGHBORHOOD = "neighborhood"

DEF_NUM_TELLERS = 1
DEF_NEIGHBORHOOD = 4

VON_NEUMANN = [(0, 1), (0, -1), (1, 0), (-1, 0)]
MOORE = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
         if (dx, dy) != (0, 0)]


def neighbor_offsets(neighborhood):
    """
    The offsets of a person's neighbours: Moore (8) if asked for 8,
    otherwise von Neumann (4).
    """
    return MOORE if neighborhood == 8 else VON_NEUMANN


def person_name(pos):
    """
    Each person is named for the cell they live in.
    """
    return f"person{pos[0]}_{pos[1]}"


def create_person(name, i, action=None, **kwargs):
    """
    People are created by the model when it fills the grid,
    so this is only here for the group structure.
    """
    return acts.Agent(f"person{i}", action=action, **kwargs)


def tell_neighbors(heard, width, height, offsets, rng=random):
    """
    Each person in `heard` tells one randomly chosen neighbour
    on a `width` x `height` torus.
    Return the set of positions who hear the rumour for the first time.
    """
    newly_told = set()
    for (x, y) in heard:
        (dx, dy) = rng.choice(offsets)
        listener = ((x + dx) % width, (y + dy) % height)
        if listener not in heard:
            newly_told.add(listener)
    return newly_told


def heard_positions(env):
    """
    The set of (x, y) positions of those who have heard the rumour.
    """
    heard = env.members[HEARD]
    return {tuple(heard[nm].get_pos()) for nm in heard}


def starting_tellers(width, height, num, random_start, rng=random):
    """
    Pick the positions of the first `num` people to know the rumour:
    the centre and the cells spiralling out from it, or random cells.
    """
    num = max(1, min(num, width * height))
    if random_start:
        cells = [(x, y) for x in range(width) for y in range(height)]
        return set(rng.sample(cells, num))
    (cx, cy) = (width // 2, height // 2)
    by_distance = sorted(((x, y) for x in range(width)
                          for y in range(height)),
                         key=lambda p: (abs(p[0] - cx) + abs(p[1] - cy),
                                        p))
    return set(by_distance[:num])


def rumor_action(env, **kwargs):
    """
    Spread the rumour one period: work out who is told,
    then move them all from "Not yet" to "Heard it".
    """
    offsets = neighbor_offsets(acts.get_prop(NEIGHBORHOOD,
                                             DEF_NEIGHBORHOOD))
    newly_told = tell_neighbors(heard_positions(env), env.width,
                                env.height, offsets)
    not_yet = env.members[NOT_YET]
    heard = env.members[HEARD]
    for pos in newly_told:
        person = not_yet[person_name(pos)]
        agt.split(not_yet, person)
        agt.join(heard, person)
    return acts.DONT_MOVE


rumor_grps = {
    NOT_YET: {
        mdl.MBR_CREATOR: create_person,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    HEARD: {
        mdl.MBR_CREATOR: create_person,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
}


class RumorMill(mdl.Model):
    """
    A rumour spreading through a grid full of people.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, fill every cell with a person,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=rumor_action, random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        tellers = starting_tellers(
            self.width, self.height,
            self.get_prop(NUM_TELLERS, DEF_NUM_TELLERS),
            self.get_prop(RANDOM_START, False))
        for x in range(self.width):
            for y in range(self.height):
                grp = self.env.members[HEARD if (x, y) in tellers
                                       else NOT_YET]
                person = acts.Agent(person_name((x, y)), action=None)
                agt.join(grp, person)
                self.env.place_member(person, xy=(x, y))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return RumorMill(serial_obj=serial_obj)
    else:
        return RumorMill(MODEL_NAME,
                         grp_struct=rumor_grps,
                         props=props,
                         create_for_test=create_for_test,
                         exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
