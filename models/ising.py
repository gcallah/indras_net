"""
The two-dimensional Ising model of a magnet.

After the NetLogo Ising model: Wilensky, U. (2003). NetLogo Ising model.
http://ccl.northwestern.edu/netlogo/models/Ising. Center for Connected
Learning and Computer-Based Modeling, Northwestern University,
Evanston, IL.

Every cell of a grid that wraps around at its edges (a torus) holds a
tiny magnet, a "spin", that points either up (+1) or down (-1).
Neighbouring spins (up, down, left and right) like to agree: each
agreeing pair lowers the energy by 1, each disagreeing pair raises it
by 1. An optional outside field also nudges spins its own way.

Each period is one "sweep": as many times as there are cells, we pick
a random cell and consider flipping its spin. Flipping spin s changes
the energy by

    dE = 2 * s * (sum of its four neighbours' spins + field).

If the flip lowers the energy or leaves it the same (dE <= 0) it
happens. Otherwise it happens only with probability exp(-dE / T),
where T is the temperature: heat lets spins jostle "uphill".
(This is the Metropolis rule.)

Below the critical temperature (about 2.27) patches of agreeing spins
grow and one direction comes to dominate: the metal is magnetized.
Above it, heat wins and the spins stay a disordered 50/50 mix.
The populations of the two groups show the magnetization.
"""

import math
import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "ising"

UP = "Spin up"
DOWN = "Spin down"
SPIN_OF = {UP: 1, DOWN: -1}
GROUP_OF = {1: UP, -1: DOWN}

DEF_TEMP = 2.0
DEF_INIT_UP = 0.5
DEF_FIELD = 0.0
CRITICAL_TEMP = 2.0 / math.log(1 + math.sqrt(2))  # about 2.269


def create_spin(name, i, action=None, **kwargs):
    """
    Create one spin (cell). `i` must be unique across the run.
    """
    return acts.Agent(f"spin{i}", action=action, **kwargs)


def energy_change(spin, nbr_sum, field=0.0):
    """
    The energy change from flipping `spin` (+1 or -1) whose four
    neighbours' spins add up to `nbr_sum` (with coupling J = 1).
    """
    return 2 * spin * (nbr_sum + field)


def accept_flip(d_energy, temp, draw):
    """
    The Metropolis rule: always flip if the energy does not rise;
    otherwise flip if `draw` (uniform on [0, 1)) < exp(-dE / T).
    """
    if d_energy <= 0:
        return True
    if temp <= 0:
        return False
    return draw < math.exp(-d_energy / temp)


def neighbor_sum(spins, x, y):
    """
    Sum of the four von Neumann neighbours of (x, y) on a torus.
    `spins` is a list of columns: spins[x][y].
    """
    width = len(spins)
    height = len(spins[0])
    return (spins[(x - 1) % width][y] + spins[(x + 1) % width][y]
            + spins[x][(y - 1) % height] + spins[x][(y + 1) % height])


def sweep(spins, temp, field=0.0, rng=random):
    """
    Make width * height single-spin Metropolis update attempts,
    changing `spins` in place. Returns the number of flips.
    """
    width = len(spins)
    height = len(spins[0])
    flips = 0
    for _ in range(width * height):
        x = rng.randrange(width)
        y = rng.randrange(height)
        s = spins[x][y]
        d_energy = energy_change(s, neighbor_sum(spins, x, y), field)
        if accept_flip(d_energy, temp, rng.random()):
            spins[x][y] = -s
            flips += 1
    return flips


def magnetization(spins):
    """
    Mean spin: +1 all up, -1 all down, near 0 for a 50/50 mix.
    """
    total = sum(sum(col) for col in spins)
    return total / (len(spins) * len(spins[0]))


def neighbor_agreement(spins):
    """
    Fraction of neighbouring pairs (right and up links) that agree.
    """
    width = len(spins)
    height = len(spins[0])
    agree = 0
    for x in range(width):
        for y in range(height):
            s = spins[x][y]
            agree += (s == spins[(x + 1) % width][y])
            agree += (s == spins[x][(y + 1) % height])
    return agree / (2 * width * height)


def spin_grid(env):
    """
    Read the spins off the agents.
    Returns (spins, cells): spins[x][y] is +1 or -1, and
    cells maps (x, y) to the agent there.
    """
    spins = [[0] * env.height for _ in range(env.width)]
    cells = {}
    for grp_nm, spin in SPIN_OF.items():
        grp = env.members[grp_nm]
        for nm in grp:
            cell = grp[nm]
            (x, y) = cell.get_pos()
            spins[x][y] = spin
            cells[(x, y)] = cell
    return spins, cells


def set_spin(env, cell, spin):
    """
    Move a cell into the group for `spin` (+1 or -1).
    """
    new_grp = GROUP_OF[spin]
    old_grp = cell.group_name()
    if old_grp != new_grp:
        agt.split(env.members[old_grp], cell)
        agt.join(env.members[new_grp], cell)


def ising_action(env, **kwargs):
    """
    Do one sweep on a plain grid of spins, then move the cells
    whose spin changed into their new group.
    """
    model = acts.get_model()
    temp = model.get_prop("temperature", DEF_TEMP)
    field = model.get_prop("field", DEF_FIELD)
    spins, cells = spin_grid(env)
    old = [col[:] for col in spins]
    sweep(spins, temp, field)
    for x in range(env.width):
        for y in range(env.height):
            if spins[x][y] != old[x][y]:
                set_spin(env, cells[(x, y)], spins[x][y])
    return acts.DONT_MOVE


ising_grps = {
    UP: {
        mdl.MBR_CREATOR: create_spin,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
    DOWN: {
        mdl.MBR_CREATOR: create_spin,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
}


class Ising(mdl.Model):
    """
    The 2-D Ising model of a magnet.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, fill every cell with a spin,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=ising_action,
                           random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        init_up = self.get_prop("initial_up", DEF_INIT_UP)
        up = self.env.members[UP]
        down = self.env.members[DOWN]
        i = 0
        for x in range(self.width):
            for y in range(self.height):
                grp = up if random.random() < init_up else down
                cell = create_spin(grp.name, i)
                i += 1
                agt.join(grp, cell)
                self.env.place_member(cell, xy=(x, y))
        up.num_mbrs_ever = i
        down.num_mbrs_ever = i


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return Ising(serial_obj=serial_obj)
    else:
        return Ising(MODEL_NAME,
                     grp_struct=ising_grps,
                     props=props,
                     create_for_test=create_for_test,
                     exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
