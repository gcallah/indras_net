"""
Rock Paper Scissors: cyclic competition among three species on a grid.

After the NetLogo Rock Paper Scissors model (NetLogo Models Library,
Center for Connected Learning and Computer-Based Modeling, Northwestern
University, http://ccl.northwestern.edu/netlogo/models/RockPaperScissors),
which follows Reichenbach, T., Mobilia, M. & Frey, E. (2007), Mobility
promotes and jeopardizes biodiversity in rock-paper-scissors games,
Nature 448, 1046-1049.

The grid wraps around at its edges (it is a torus). Each cell is empty
or holds a rock, a paper or a scissors. Rock beats scissors, scissors
beats paper and paper beats rock, so no species is best.

Each period, as many times as there are cells, we pick a random cell
holding a species and one of its four neighbours (up, down, left,
right) at random, and one of three things happens, chosen in
proportion to the rates `beat_rate`, `reproduce_rate` and `mobility`:

- beat: if the cell's species beats the neighbour's, the neighbour
  dies and its cell becomes empty;
- reproduce: if the neighbour's cell is empty, the cell's species
  spreads into it;
- move: the cell and the neighbour swap places (an empty cell can
  swap too).

Each species chases the one it beats and is chased by the one that
beats it, so the three end up in rotating spiral waves and patches,
and all three survive. With much more mobility the waves grow bigger
than the grid and two species die out.

Only occupied cells are agents. The environment does a whole period on
a plain grid of species names, then adds, removes or regroups agents
wherever a cell changed.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "rock_paper_scissors"

ROCK = "Rock"
PAPER = "Paper"
SCISSORS = "Scissors"
SPECIES = [ROCK, PAPER, SCISSORS]

# who each species beats:
BEATS = {ROCK: SCISSORS, SCISSORS: PAPER, PAPER: ROCK}

BEAT = "beat"
REPRODUCE = "reproduce"
MOVE = "move"

DEF_BEAT_RATE = 1.0
DEF_REPRODUCE_RATE = 1.0
DEF_MOBILITY = 0.3
DEF_FILL = 0.75

NEIGHBOR_OFFSETS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def create_cell(name, i, action=None, **kwargs):
    """
    Create a cell holding one species. `i` must be unique across the run.
    """
    return acts.Agent(f"cell{i}", action=action, **kwargs)


def beats(a, b):
    """
    Does species `a` beat species `b`? (Empty cells are None.)
    """
    return a is not None and BEATS[a] == b


def choose_event(draw, beat_rate, reproduce_rate, mobility):
    """
    Turn a uniform draw in [0, 1) into an event, in proportion to
    the three rates.
    """
    total = beat_rate + reproduce_rate + mobility
    if total <= 0:
        return None
    point = draw * total
    if point < beat_rate:
        return BEAT
    if point < beat_rate + reproduce_rate:
        return REPRODUCE
    return MOVE


def interact(grid, cell, nbr, event):
    """
    Apply `event` between the cell at `cell` and its neighbour at `nbr`.
    `grid[x][y]` is a species name or None. Changes `grid` in place.
    """
    (x, y), (nx, ny) = cell, nbr
    me, other = grid[x][y], grid[nx][ny]
    if event == BEAT:
        if beats(me, other):
            grid[nx][ny] = None
    elif event == REPRODUCE:
        if me is not None and other is None:
            grid[nx][ny] = me
    elif event == MOVE:
        grid[x][y], grid[nx][ny] = other, me


def sweep(grid, beat_rate=DEF_BEAT_RATE, reproduce_rate=DEF_REPRODUCE_RATE,
          mobility=DEF_MOBILITY, rng=random):
    """
    One period: as many random interactions as there are cells.
    """
    width, height = len(grid), len(grid[0])
    for _ in range(width * height):
        x, y = rng.randrange(width), rng.randrange(height)
        if grid[x][y] is None:
            continue
        (dx, dy) = NEIGHBOR_OFFSETS[rng.randrange(4)]
        nbr = ((x + dx) % width, (y + dy) % height)
        event = choose_event(rng.random(), beat_rate, reproduce_rate,
                             mobility)
        interact(grid, (x, y), nbr, event)


def species_grid(env):
    """
    Read the grid off the agents.
    Returns (grid, cells): grid[x][y] is a species name or None, and
    cells maps (x, y) to the agent there.
    """
    grid = [[None] * env.height for _ in range(env.width)]
    cells = {}
    for species in SPECIES:
        grp = env.members[species]
        for nm in grp:
            cell = grp[nm]
            (x, y) = cell.get_pos()
            grid[x][y] = species
            cells[(x, y)] = cell
    return grid, cells


def next_cell_id(env):
    """
    One counter shared by the three groups keeps agent names unique.
    """
    grps = [env.members[species] for species in SPECIES]
    i = max(grp.num_mbrs_ever for grp in grps)
    for grp in grps:
        grp.num_mbrs_ever = i + 1
    return i


def add_cell(env, pos, species):
    """
    Put a new `species` agent on the empty cell `pos`.
    """
    cell = create_cell(species, next_cell_id(env))
    agt.join(env.members[species], cell)
    env.place_member(cell, xy=pos)


def remove_cell(env, cell):
    """
    Take a cell's agent off the grid.
    """
    env.remove_location(tuple(cell.get_pos()))
    agt.split(env.members[cell.group_name()], cell)
    cell.die()
    # don't let dead cells pile up in the model's registry:
    acts.get_model().agents.pop(cell.name, None)


def set_species(env, cell, species):
    """
    Move a cell's agent into the group for `species`.
    """
    old_grp = cell.group_name()
    if old_grp != species:
        agt.split(env.members[old_grp], cell)
        agt.join(env.members[species], cell)


def apply_changes(env, old, new, cells):
    """
    Make the agents match the new grid wherever it differs from the old.
    """
    for x in range(env.width):
        for y in range(env.height):
            before, after = old[x][y], new[x][y]
            if before == after:
                continue
            if before is None:
                add_cell(env, (x, y), after)
            elif after is None:
                remove_cell(env, cells[(x, y)])
            else:
                set_species(env, cells[(x, y)], after)


def rps_action(env, **kwargs):
    """
    Do one period on a plain grid, then update the agents.
    """
    model = acts.get_model()
    grid, cells = species_grid(env)
    old = [col[:] for col in grid]
    sweep(grid,
          beat_rate=model.get_prop("beat_rate", DEF_BEAT_RATE),
          reproduce_rate=model.get_prop("reproduce_rate",
                                        DEF_REPRODUCE_RATE),
          mobility=model.get_prop("mobility", DEF_MOBILITY))
    apply_changes(env, old, grid, cells)
    return acts.DONT_MOVE


rps_grps = {
    ROCK: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
    PAPER: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    SCISSORS: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GREEN,
    },
}


class RockPaperScissors(mdl.Model):
    """
    Three species in cyclic competition on a torus.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, scatter the three species over it,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=rps_action,
                           random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        fill = self.get_prop("fill", DEF_FILL)
        for x in range(self.width):
            for y in range(self.height):
                if random.random() < fill:
                    add_cell(self.env, (x, y), random.choice(SPECIES))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return RockPaperScissors(serial_obj=serial_obj)
    else:
        return RockPaperScissors(MODEL_NAME,
                                 grp_struct=rps_grps,
                                 props=props,
                                 create_for_test=create_for_test,
                                 exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
