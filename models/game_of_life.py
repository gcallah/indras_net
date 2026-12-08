"""
A model to simulate Conway's game of life.

Only live cells are agents: each period, the environment works out,
from the current live cells, which cells are born and which die,
and then adds and removes cells all at once.
The grid wraps around at its edges (it is a torus), so gliders and
spaceships keep flying instead of crashing into a wall.
"""

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "game_of_life"

ALIVE = "Live cells"
SIMULATION = "simulation"

# These are the indices for our starting patterns:
GLIDER = 0
SMALL_EXPL = 1
EXPLODER = 2
HORIZONTAL_ROW = 3
SPACESHIP = 4
TUMBLER = 5

# Each pattern is a list of (x, y) offsets from the center of the grid.
# y increases upwards.
PATTERNS = [
    # glider:
    [(0, 0), (-1, 1), (1, 1), (1, 0), (0, -1)],
    # small exploder:
    [(0, 0), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (0, -2)],
    # exploder:
    [(0, 0), (0, -4), (-2, 0), (2, 0), (-2, -1), (2, -1), (-2, -2),
     (2, -2), (-2, -3), (2, -3), (-2, -4), (2, -4)],
    # horizontal row of length 10:
    [(x, 0) for x in range(-5, 5)],
    # lightweight spaceship:
    [(0, 0), (-1, 0), (-2, 0), (-3, 0), (0, -1), (0, -2), (-4, -1),
     (-1, -3), (-4, -3)],
    # tumbler:
    [(-1, 0), (-2, 0), (1, 0), (2, 0), (-1, -1), (-2, -1), (1, -1),
     (2, -1), (-1, -2), (-1, -3), (-1, -4), (1, -2), (1, -3), (1, -4),
     (-3, -3), (-3, -4), (-3, -5), (-2, -5), (3, -3), (3, -4), (3, -5),
     (2, -5)],
]

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def create_cell(name, i, action=None, **kwargs):
    """
    Create a live cell. `i` must be unique across the run.
    """
    return acts.Agent(f"cell{i}", action=action, **kwargs)


def live_cells(env):
    """
    Return a dict mapping the (x, y) of each live cell to its agent.
    """
    alive = env.members[ALIVE]
    return {tuple(alive[nm].get_pos()): alive[nm] for nm in alive}


def count_neighbors(live, width, height):
    """
    For every cell next to a live cell, count its live neighbors.
    """
    counts = {}
    for (x, y) in live:
        for (dx, dy) in NEIGHBOR_OFFSETS:
            nbr = ((x + dx) % width, (y + dy) % height)
            counts[nbr] = counts.get(nbr, 0) + 1
    return counts


def next_generation(live, width, height):
    """
    Apply Conway's rules: a live cell with 2 or 3 live neighbors
    survives; a dead cell with exactly 3 is born.
    Return (cells to be born, cells to die).
    """
    counts = count_neighbors(live, width, height)
    births = [pos for pos, n in counts.items() if n == 3 and pos not in live]
    deaths = [pos for pos in live if counts.get(pos, 0) not in (2, 3)]
    return births, deaths


def add_cell(env, pos):
    """
    Bring the cell at `pos` to life.
    """
    alive = env.members[ALIVE]
    cell = create_cell(ALIVE, alive.num_mbrs_ever)
    alive.num_mbrs_ever += 1
    agt.join(alive, cell)
    env.place_member(cell, xy=pos)


def kill_cell(env, cell):
    """
    Remove a live cell from the grid.
    """
    env.remove_location(tuple(cell.get_pos()))
    agt.split(env.members[ALIVE], cell)
    cell.die()
    # don't let dead cells pile up in the model's registry:
    acts.get_model().agents.pop(cell.name, None)


def game_of_life_action(env, **kwargs):
    """
    Advance the whole board one generation.
    """
    live = live_cells(env)
    births, deaths = next_generation(live, env.width, env.height)
    for pos in deaths:
        kill_cell(env, live[pos])
    for pos in births:
        add_cell(env, pos)
    return acts.DONT_MOVE


game_grps = {
    ALIVE: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLACK,
    },
}


class GameOfLife(mdl.Model):
    """
    Conway's Game of Life.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, then lay out the starting pattern,
        then (re)start the population history so period 0 counts it.
        """
        super().create_env(env_action=game_of_life_action,
                           random_placing=False)
        self.populate_board()
        self.create_pop_hist()
        return self.env

    def populate_board(self):
        pattern = self.get_prop(SIMULATION, GLIDER)
        if pattern not in range(len(PATTERNS)):
            pattern = GLIDER
        (cx, cy) = self.env.get_center()
        for (dx, dy) in PATTERNS[pattern]:
            add_cell(self.env, ((cx + dx) % self.width,
                                (cy + dy) % self.height))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return GameOfLife(serial_obj=serial_obj)
    else:
        return GameOfLife(MODEL_NAME,
                          grp_struct=game_grps,
                          props=props,
                          create_for_test=create_for_test,
                          exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
