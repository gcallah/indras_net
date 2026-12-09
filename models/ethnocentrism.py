"""
The evolution of ethnocentrism.

After Hammond, R. A. & Axelrod, R. (2006), The evolution of
ethnocentrism, Journal of Conflict Resolution 50(6), 926-936, and the
NetLogo Ethnocentrism model: Wilensky, U. (2003). NetLogo Ethnocentrism
model. http://ccl.northwestern.edu/netlogo/models/Ethnocentrism. Center
for Connected Learning and Computer-Based Modeling, Northwestern
University, Evanston, IL.

The grid wraps around at its edges (it is a torus), and each cell is
empty or holds one agent. Every agent wears a tag, one of a few
colours, and carries two inherited traits: whether it helps neighbours
with its own tag, and whether it helps neighbours with other tags. The
two traits make four strategies:

- Altruists help everyone;
- Ethnocentrics help only their own colour;
- Cosmopolitans help only other colours;
- Egoists help no one.

Each period:

1. Immigrants, with random tags and traits, arrive on random empty
   cells.
2. Every agent's chance to reproduce resets to a base value.
3. Every agent meets its four neighbours (up, down, left, right).
   Helping a neighbour costs the helper a little of its chance to
   reproduce and gives the neighbour a larger boost.
4. In random order, each agent reproduces, with its chance, into an
   empty neighbouring cell, if there is one. The child copies its
   parent's tag and traits, except that each may mutate.
5. Each agent dies with a fixed chance, freeing its cell.

Helping pays only when the help comes back, and agents of one colour
that help each other grow into clumps that keep the help among
themselves. So Ethnocentrics usually come to outnumber the others.

The groups are the four strategies (a tag is just an attribute of an
agent). The environment does a whole period on a plain dict of cells,
then adds, removes or regroups agents wherever a cell changed.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "ethnocentrism"

ALTRUIST = "Altruists"
ETHNOCENTRIC = "Ethnocentrics"
COSMOPOLITAN = "Cosmopolitans"
EGOIST = "Egoists"
STRATEGIES = [ALTRUIST, ETHNOCENTRIC, COSMOPOLITAN, EGOIST]

# (helps own colour, helps other colours) -> strategy
STRATEGY_OF = {
    (True, True): ALTRUIST,
    (True, False): ETHNOCENTRIC,
    (False, True): COSMOPOLITAN,
    (False, False): EGOIST,
}

TAG = "tag"

IMMIGRANTS = "immigrants_per_period"
COST = "cost_of_giving"
BENEFIT = "gain_of_receiving"
BASE_PTR = "base_ptr"
DEATH_RATE = "death_rate"
MUTATION_RATE = "mutation_rate"
NUM_TAGS = "num_tags"

DEF_IMMIGRANTS = 3
DEF_COST = 0.01
DEF_BENEFIT = 0.03
DEF_BASE_PTR = 0.12
DEF_DEATH_RATE = 0.10
DEF_MUTATION_RATE = 0.005
DEF_NUM_TAGS = 4

DEFAULTS = {
    IMMIGRANTS: DEF_IMMIGRANTS,
    COST: DEF_COST,
    BENEFIT: DEF_BENEFIT,
    BASE_PTR: DEF_BASE_PTR,
    DEATH_RATE: DEF_DEATH_RATE,
    MUTATION_RATE: DEF_MUTATION_RATE,
    NUM_TAGS: DEF_NUM_TAGS,
}

NEIGHBOR_OFFSETS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def strategy(cell):
    """
    `cell` is a (tag, helps_same, helps_other) tuple.
    """
    return STRATEGY_OF[(cell[1], cell[2])]


def neighbors(pos, width, height):
    (x, y) = pos
    return [((x + dx) % width, (y + dy) % height)
            for (dx, dy) in NEIGHBOR_OFFSETS]


def random_cell(num_tags, rng=random):
    return (rng.randrange(num_tags), rng.random() < 0.5,
            rng.random() < 0.5)


def mutate(cell, num_tags, rate, rng=random):
    """
    A child's copy of its parent's `cell`: each of the tag and the two
    traits changes with chance `rate`.
    """
    (tag, same, other) = cell
    if rng.random() < rate:
        tag = rng.randrange(num_tags)
    if rng.random() < rate:
        same = not same
    if rng.random() < rate:
        other = not other
    return (tag, same, other)


def helps(giver, receiver):
    """
    Does the agent `giver` help its neighbour `receiver`?
    """
    if giver[0] == receiver[0]:
        return giver[1]
    return giver[2]


def immigrate(cells, width, height, num, num_tags, rng=random):
    """
    Put up to `num` random agents on random empty cells.
    """
    empty = [(x, y) for x in range(width) for y in range(height)
             if (x, y) not in cells]
    for pos in rng.sample(empty, min(num, len(empty))):
        cells[pos] = random_cell(num_tags, rng)


def chances(cells, width, height, base_ptr, cost, benefit):
    """
    Each agent's chance to reproduce this period, after it has met
    its neighbours.
    """
    ptr = {pos: base_ptr for pos in cells}
    for pos, me in cells.items():
        for nbr in neighbors(pos, width, height):
            other = cells.get(nbr)
            if other is not None and helps(me, other):
                ptr[pos] -= cost
                ptr[nbr] += benefit
    return ptr


def step(cells, width, height, params=None, rng=random):
    """
    One period. `cells` maps (x, y) to a (tag, helps_same, helps_other)
    tuple for every occupied cell; it is changed in place. `params`
    maps prop names to values; any left out take their defaults.
    """
    p = dict(DEFAULTS, **(params or {}))
    num_tags = max(1, p[NUM_TAGS])
    immigrate(cells, width, height, p[IMMIGRANTS], num_tags, rng)
    ptr = chances(cells, width, height, p[BASE_PTR], p[COST], p[BENEFIT])
    parents = list(cells)
    rng.shuffle(parents)
    for pos in parents:
        if rng.random() < ptr[pos]:
            empty = [nbr for nbr in neighbors(pos, width, height)
                     if nbr not in cells]
            if empty:
                cells[rng.choice(empty)] = mutate(cells[pos], num_tags,
                                                  p[MUTATION_RATE], rng)
    for pos in list(cells):
        if rng.random() < p[DEATH_RATE]:
            del cells[pos]


def create_agent(name, i, action=None, **kwargs):
    """
    Create an agent. `i` must be unique across the run.
    """
    return acts.Agent(f"agent{i}", action=action, **kwargs)


def read_cells(env):
    """
    Read the grid off the agents.
    Returns (cells, agents): cells maps (x, y) to a tuple as in `step`,
    and agents maps (x, y) to the agent there.
    """
    cells = {}
    agents = {}
    for strat in STRATEGIES:
        grp = env.members[strat]
        (same, other) = [k for k, v in STRATEGY_OF.items() if v == strat][0]
        for nm in grp:
            agent = grp[nm]
            pos = tuple(agent.get_pos())
            cells[pos] = (agent[TAG], same, other)
            agents[pos] = agent
    return cells, agents


def next_agent_id(env):
    """
    One counter shared by the four groups keeps agent names unique.
    """
    grps = [env.members[strat] for strat in STRATEGIES]
    i = max(grp.num_mbrs_ever for grp in grps)
    for grp in grps:
        grp.num_mbrs_ever = i + 1
    return i


def add_agent(env, pos, cell):
    strat = strategy(cell)
    agent = create_agent(strat, next_agent_id(env))
    agent[TAG] = cell[0]
    agt.join(env.members[strat], agent)
    env.place_member(agent, xy=pos)


def remove_agent(env, agent):
    env.remove_location(tuple(agent.get_pos()))
    agt.split(env.members[agent.group_name()], agent)
    agent.die()
    # don't let dead agents pile up in the model's registry:
    acts.get_model().agents.pop(agent.name, None)


def apply_changes(env, old, new, agents):
    """
    Make the agents match `new` wherever it differs from `old`.
    """
    for pos in set(old) | set(new):
        before, after = old.get(pos), new.get(pos)
        if before == after:
            continue
        if before is not None:
            remove_agent(env, agents[pos])
        if after is not None:
            add_agent(env, pos, after)


def ethno_action(env, **kwargs):
    """
    Do one period on a plain dict of cells, then update the agents.
    """
    model = acts.get_model()
    cells, agents = read_cells(env)
    old = dict(cells)
    params = {nm: model.get_prop(nm, val) for nm, val in DEFAULTS.items()}
    step(cells, env.width, env.height, params)
    apply_changes(env, old, cells, agents)
    return acts.DONT_MOVE


ethno_grps = {
    ALTRUIST: {
        mdl.MBR_CREATOR: create_agent,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GREEN,
    },
    ETHNOCENTRIC: {
        mdl.MBR_CREATOR: create_agent,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
    COSMOPOLITAN: {
        mdl.MBR_CREATOR: create_agent,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    EGOIST: {
        mdl.MBR_CREATOR: create_agent,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GRAY,
    },
}


class Ethnocentrism(mdl.Model):
    """
    The evolution of ethnocentrism.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env (empty: the population arrives as immigrants),
        then (re)start the population history.
        """
        super().create_env(env_action=ethno_action, random_placing=False)
        self.create_pop_hist()
        return self.env


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return Ethnocentrism(serial_obj=serial_obj)
    else:
        return Ethnocentrism(MODEL_NAME,
                             grp_struct=ethno_grps,
                             props=props,
                             create_for_test=create_for_test,
                             exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
