"""
Brian's Brain: a three-state cellular automaton.

Brian's Brain was devised by Brian Silverman. After the NetLogo CA
Brian's Brain model (NetLogo Models Library, Center for Connected
Learning and Computer-Based Modeling, Northwestern University,
http://ccl.northwestern.edu/netlogo/models/).

Every cell of the grid is in one of three states: off, firing ("on")
or refractory ("dying"). All cells change at once, each period:

- an off cell starts firing if exactly 2 of its 8 neighbours are firing;
- a firing cell becomes refractory;
- a refractory cell turns off.

Because a cell that has just fired must rest for a period before it
can fire again, patterns are pushed forward and the board fills with
gliders ("spaceships") that streak across it.
The grid wraps around at its edges (it is a torus).

Only cells that are not off are agents: each period, the environment
works out the next generation from the current firing cells and then
adds, switches and removes cells all at once.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "brians_brain"

FIRING = "Firing"
REFRACTORY = "Refractory"
DENSITY = "density"
DEF_DENSITY = 0.3

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def create_cell(name, i, action=None, **kwargs):
    """
    Create a cell. `i` must be unique across the run.
    """
    return acts.Agent(f"cell{i}", action=action, **kwargs)


def cells_in(env, grp_nm):
    """
    Return a dict mapping the (x, y) of each cell in group `grp_nm`
    to its agent.
    """
    grp = env.members[grp_nm]
    return {tuple(grp[nm].get_pos()): grp[nm] for nm in grp}


def count_firing_neighbors(firing, width, height):
    """
    For every cell next to a firing cell, count its firing neighbours.
    """
    counts = {}
    for (x, y) in firing:
        for (dx, dy) in NEIGHBOR_OFFSETS:
            nbr = ((x + dx) % width, (y + dy) % height)
            counts[nbr] = counts.get(nbr, 0) + 1
    return counts


def next_generation(firing, refractory, width, height):
    """
    Apply Brian's Brain's rules to the collections of positions of
    firing and refractory cells.
    Return (new firing, new refractory) as sets: the cells that start
    firing are the off cells with exactly 2 firing neighbours, the
    old firing cells become refractory, and the old refractory cells
    turn off (so they appear in neither set).
    """
    counts = count_firing_neighbors(firing, width, height)
    new_firing = {pos for pos, n in counts.items()
                  if n == 2 and pos not in firing and pos not in refractory}
    return new_firing, set(firing)


def add_cell(env, pos):
    """
    Start a cell firing at `pos`.
    """
    firing = env.members[FIRING]
    cell = create_cell(FIRING, firing.num_mbrs_ever)
    firing.num_mbrs_ever += 1
    agt.join(firing, cell)
    env.place_member(cell, xy=pos)


def tire_cell(env, cell):
    """
    Move a firing cell into the refractory group; it stays put.
    """
    agt.split(env.members[FIRING], cell)
    agt.join(env.members[REFRACTORY], cell)


def kill_cell(env, cell):
    """
    Turn a refractory cell off: remove it from the grid.
    """
    env.remove_location(tuple(cell.get_pos()))
    agt.split(env.members[REFRACTORY], cell)
    cell.die()
    # don't let dead cells pile up in the model's registry:
    acts.get_model().agents.pop(cell.name, None)


def brians_brain_action(env, **kwargs):
    """
    Advance the whole board one generation.
    """
    firing = cells_in(env, FIRING)
    refractory = cells_in(env, REFRACTORY)
    new_firing, _ = next_generation(firing, refractory,
                                    env.width, env.height)
    for cell in refractory.values():
        kill_cell(env, cell)
    for cell in firing.values():
        tire_cell(env, cell)
    for pos in new_firing:
        add_cell(env, pos)
    return acts.DONT_MOVE


brain_grps = {
    FIRING: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
    REFRACTORY: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
}


class BriansBrain(mdl.Model):
    """
    Brian Silverman's Brian's Brain.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, then fire a random set of cells,
        then (re)start the population history so period 0 counts it.
        """
        super().create_env(env_action=brians_brain_action,
                           random_placing=False)
        self.populate_board()
        self.create_pop_hist()
        return self.env

    def populate_board(self):
        """
        Each cell starts firing with probability `density`.
        """
        density = self.get_prop(DENSITY, DEF_DENSITY)
        for x in range(self.width):
            for y in range(self.height):
                if random.random() < density:
                    add_cell(self.env, (x, y))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return BriansBrain(serial_obj=serial_obj)
    else:
        return BriansBrain(MODEL_NAME,
                           grp_struct=brain_grps,
                           props=props,
                           create_for_test=create_for_test,
                           exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
