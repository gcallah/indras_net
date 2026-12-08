"""
This model describes how paths emerge along commonly traveled routes.
People tend to take routes that other travelers before them have taken,
making those routes more popular and causing other travelers to follow
them in turn.

The grid is mostly grassland, dotted with a few houses. Each person walks
from house to house. Each period, they step to a neighboring cell that
brings them closer to the house they are headed for, preferring the more
popular ones. Every step makes the land stepped on more popular.
Grassland that gets popular enough is worn down to ground (a path);
popularity fades over time, and ground that falls out of use grows back
into grassland.
"""

import random
import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

Agent = acts.Agent

# Names
MODEL_NAME = "paths"
GRASSLAND = "Grassland"
GROUND = "Ground"
PERSON = "Person"
HOUSE = "House"
POPULARITY = "popularity"
DEST = "destination"
LAND = [GRASSLAND, GROUND]

# The default values
DEF_GRASS_DENSITY = 0.8
DEF_NUM_PERSONS = 30
DEF_NUM_HOUSES = 6
THRESHOLD = 12
DECAY_DEGREE = 2
STEP_POPULARITY = 4


def person_action(agent, **kwargs):
    '''
    A person walks toward the house they are headed for. Of the neighboring
    cells that bring them closer, they pick one with probability
    weighted by its popularity, and make it more popular by stepping on it.
    On reaching the house, they pick another house to head for.
    '''
    dest = agent.get_attr(DEST)
    if dest is None or tuple(agent.get_pos()) == tuple(dest):
        dest = choose_dest(agent)
    choices = next_steps(agent, dest)
    if len(choices) > 0:
        pos = weighted_random({pos: popularity(land)
                               for pos, land in choices.items()})
        agent.set_pos(*pos)
        if choices[pos] is not None:
            choices[pos][POPULARITY] += STEP_POPULARITY
    # we have moved ourselves: don't let the env move us again!
    return acts.DONT_MOVE


def popularity(land):
    return 0 if land is None else land[POPULARITY]


def choose_dest(agent):
    """
    Pick a house (other than the one we are on) to head for.
    """
    houses = acts.get_model().env.members[HOUSE]
    here = tuple(agent.get_pos())
    options = [tuple(houses[nm].get_pos()) for nm in houses
               if tuple(houses[nm].get_pos()) != here]
    agent[DEST] = random.choice(options) if options else None
    return agent[DEST]


def dist(pos1, pos2):
    """
    Number of steps between two cells, moving diagonally when we can.
    """
    return max(abs(pos1[0] - pos2[0]), abs(pos1[1] - pos2[1]))


def cells_around(agent):
    """
    Return a dict mapping each of the (up to) 8 cells around `agent` to the
    land there (None for a bare cell).
    Houses are left out: we only walk into the house we are headed for.
    """
    env = acts.get_model().env
    (x, y) = agent.get_pos()
    cells = {}
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            pos = (x + dx, y + dy)
            if (dx, dy) == (0, 0) or not (0 <= pos[0] < env.width
                                          and 0 <= pos[1] < env.height):
                continue
            land = env.get_agent_at(*pos)
            if land is None or land.group_name() != HOUSE:
                cells[pos] = land
    return cells


def next_steps(agent, dest):
    """
    The cells we might step to: those that bring us closer to `dest`
    (or `dest` itself); if there are none, or no `dest`, any cell around us.
    """
    if dest is not None and dist(agent.get_pos(), dest) == 1:
        return {tuple(dest): acts.get_model().env.get_agent_at(*dest)}
    cells = cells_around(agent)
    if dest is not None:
        here = dist(agent.get_pos(), dest)
        closer = {pos: land for pos, land in cells.items()
                  if dist(pos, dest) < here}
        if len(closer) > 0:
            return closer
    return cells


def weighted_random(pop_dict):
    '''
    Choose one key based on weighted probability
    '''
    # Add 1 to each weight, so cells no one has walked on can be chosen:
    keys = list(pop_dict.keys())
    weights = [pop_dict[key] + 1 for key in keys]
    return random.choices(keys, weights=weights, k=1)[0]


def land_action(agent, **kwargs):
    '''
    Popularity fades each period: quickly on grassland, slowly on ground.
    Grassland that reaches the popularity threshold is worn to ground;
    ground whose popularity falls below half of it grows back to grass.
    '''
    old_group = agent.group_name()
    if old_group not in LAND:
        return acts.DONT_MOVE
    model = acts.get_model()
    decay = model.decay_degree
    if old_group == GROUND:
        decay /= 2
    agent[POPULARITY] = max(agent[POPULARITY] - decay, 0)
    new_group = old_group
    if old_group == GRASSLAND and agent[POPULARITY] >= model.threshold:
        new_group = GROUND
    elif old_group == GROUND and agent[POPULARITY] < model.threshold / 2:
        new_group = GRASSLAND
    if old_group != new_group:
        acts.add_switch(agent, old_group, new_group)
    return acts.DONT_MOVE


def create_land(name, i, action=land_action, exec_key=None):
    """
    Create a land agent
    """
    return Agent(name + str(i),
                 attrs={POPULARITY: 0},
                 action=action,
                 exec_key=exec_key)


def create_person(name, i, action=person_action, exec_key=None):
    """
    Create a person agent
    """
    return Agent(name + str(i),
                 action=action,
                 exec_key=exec_key)


paths_grps = {
    GRASSLAND: {
        mdl.MBR_CREATOR: create_land,
        mdl.MBR_ACTION: land_action,
        mdl.NUM_MBRS: int(20 * 20 * DEF_GRASS_DENSITY),
        mdl.COLOR: acts.GREEN,
    },
    GROUND: {
        mdl.MBR_ACTION: land_action,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.TAN,
    },
    HOUSE: {
        mdl.MBR_ACTION: land_action,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
    PERSON: {
        mdl.MBR_CREATOR: create_person,
        mdl.MBR_ACTION: person_action,
        mdl.NUM_MBRS: DEF_NUM_PERSONS,
        mdl.COLOR: acts.BLACK,
    },
}


class Paths(mdl.Model):
    """
        The paths model
    """
    def handle_props(self, props):
        super().handle_props(props)
        self.threshold = self.get_prop("threshold", THRESHOLD)
        self.decay_degree = self.get_prop("decay_degree", DECAY_DEGREE)
        num_cells = self.height * self.width
        grass_num = int(num_cells * self.get_prop("initial_grass_density",
                                                  DEF_GRASS_DENSITY))
        self.grp_struct[GRASSLAND][mdl.NUM_MBRS] = grass_num
        # People start on empty cells: make sure they can find one.
        self.grp_struct[PERSON][mdl.NUM_MBRS] = min(
            self.get_prop("initial_num_person", DEF_NUM_PERSONS),
            (num_cells - grass_num) // 2)

    def create_env(self, env_action=None, random_placing=True):
        """
        Build some houses, and then let people walk over the land:
        people are not entered in the env's locations, so they can
        share a cell with the land they stand on.
        """
        super().create_env(env_action=env_action,
                           random_placing=random_placing)
        grass = self.env.members[GRASSLAND]
        num_houses = min(self.get_prop("num_houses", DEF_NUM_HOUSES),
                         len(grass))
        for nm in random.sample(list(grass), num_houses):
            agt.switch(nm, GRASSLAND, HOUSE)
        for person in self.env.members[PERSON].members.values():
            self.env.remove_location(person.get_pos())
        self.create_pop_hist()
        return self.env


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Paths(serial_obj=serial_obj)
    else:
        return Paths(MODEL_NAME, grp_struct=paths_grps, props=props,
                     create_for_test=create_for_test, exec_key=exec_key)


def main():
    model = create_model()
    # run the model
    model.run()

    return 0


if __name__ == "__main__":
    main()
