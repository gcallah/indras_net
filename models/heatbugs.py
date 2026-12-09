"""
Heatbugs: bugs that give off heat, and want to be just warm enough.

After the NetLogo Heatbugs model: Wilensky, U. (2004). NetLogo
Heatbugs model. http://ccl.northwestern.edu/netlogo/models/Heatbugs.
Center for Connected Learning and Computer-Based Modeling,
Northwestern University, Evanston, IL. (That model is itself after the
Heatbugs model of the Swarm simulation system.)

Every bug gives off some heat each period, and every bug has an ideal
temperature, which it would like the cell it sits on to have. Neither
is the same for every bug: each gets its own, drawn at random between
a minimum and a maximum. The grid wraps around at its edges (it is a
torus).

Each period:
    1. Every bug adds its heat output to its own cell.
    2. Heat spreads: each cell passes `diffusion_rate` of its heat on,
       split evenly among its 8 neighbouring cells.
    3. Heat evaporates: every cell loses `evaporation_rate` of its heat.
    4. Every bug, in random order, looks at its own cell and the free
       cells around it, and moves to the one whose temperature is
       closest to its ideal (staying put if its own cell is best).
       A bug that is not comfortable sometimes moves to a random free
       neighbouring cell instead, with chance `random_move_chance`.
       This jostling keeps bugs from getting stuck.

A bug's unhappiness is how far its cell's temperature is from its
ideal. A bug is "Comfortable" when that is within `COMFORT_BAND` of
its ideal temperature (as a share of the ideal); otherwise it is
"Too cold" or "Too hot".

No single bug can warm a cell enough on its own, so bugs gather into
clumps that keep one another warm. The heat lives in the cells, not
in agents: the model keeps it in a numpy array.
"""

import random

import numpy as np

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "heatbugs"

TOO_COLD = "Too cold"
COMFORTABLE = "Comfortable"
TOO_HOT = "Too hot"
GROUPS = (TOO_COLD, COMFORTABLE, TOO_HOT)

# the names of the things a user can set (see props/heatbugs.props.json),
# with their defaults:
NUM_BUGS = "num_bugs"
MIN_IDEAL = "min_ideal_temp"
MAX_IDEAL = "max_ideal_temp"
MIN_OUTPUT = "min_output_heat"
MAX_OUTPUT = "max_output_heat"
DIFFUSION = "diffusion_rate"
EVAPORATION = "evaporation_rate"
RANDOM_MOVE = "random_move_chance"

DEF_NUM_BUGS = 100
DEF_MIN_IDEAL = 10.0
DEF_MAX_IDEAL = 40.0
DEF_MIN_OUTPUT = 5.0
DEF_MAX_OUTPUT = 25.0
DEF_DIFFUSION = 0.9
DEF_EVAPORATION = 0.05
DEF_RANDOM_MOVE = 0.1

# Bugs may fill at most this share of the grid, so they can move:
MAX_CROWDING = 0.5

# A bug within this share of its ideal temperature is comfortable:
COMFORT_BAND = 0.1

# each bug's own settings:
IDEAL = "ideal_temp"
OUTPUT = "output_heat"

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def wrap(pos, width, height):
    return (pos[0] % width, pos[1] % height)


def neighbors(pos, width, height):
    """
    The 8 cells around `pos`.
    """
    return [wrap((pos[0] + dx, pos[1] + dy), width, height)
            for (dx, dy) in NEIGHBOR_OFFSETS]


def diffuse(heat, rate):
    """
    Return a new heat field in which every cell has passed `rate` of
    its heat on, split evenly among its 8 neighbours. Heat is neither
    made nor lost.
    """
    share = heat * rate / len(NEIGHBOR_OFFSETS)
    new = heat * (1.0 - rate)
    for (dx, dy) in NEIGHBOR_OFFSETS:
        new += np.roll(share, (dx, dy), axis=(0, 1))
    return new


def evaporate(heat, rate):
    return heat * (1.0 - rate)


def unhappiness(ideal, temp):
    return abs(ideal - temp)


def mood(ideal, temp):
    """
    Which group a bug with this ideal, on a cell this warm, belongs in.
    """
    if unhappiness(ideal, temp) <= COMFORT_BAND * ideal:
        return COMFORTABLE
    return TOO_COLD if temp < ideal else TOO_HOT


def best_cell(pos, ideal, heat, free_cells):
    """
    Of `pos` and the `free_cells` around it, the one whose temperature
    is closest to `ideal`. Ties go to staying put.
    """
    best = pos
    for cell in free_cells:
        if (unhappiness(ideal, heat[cell])
                < unhappiness(ideal, heat[best])):
            best = cell
    return best


def get_params():
    """
    The rules' settings, from the props.
    """
    return {
        DIFFUSION: min(1.0, max(0.0, float(acts.get_prop(
            DIFFUSION, DEF_DIFFUSION)))),
        EVAPORATION: min(1.0, max(0.0, float(acts.get_prop(
            EVAPORATION, DEF_EVAPORATION)))),
        RANDOM_MOVE: float(acts.get_prop(RANDOM_MOVE, DEF_RANDOM_MOVE)),
    }


def get_bugs(env):
    """
    A list (so we can change groups while going through it) of every
    bug.
    """
    bugs = []
    for grp_nm in GROUPS:
        grp = env.members[grp_nm]
        bugs.extend(grp[nm] for nm in grp)
    return bugs


def get_heat(env):
    """
    The model's heat field, made (cold) if it doesn't have one yet.
    """
    model = acts.get_model()
    heat = getattr(model, "heat", None)
    if heat is None or heat.shape != (env.width, env.height):
        heat = np.zeros((env.width, env.height))
        model.heat = heat
    return heat


def move_bug(env, bug, heat, random_move_chance):
    pos = tuple(bug.get_pos())
    free = [cell for cell in neighbors(pos, env.width, env.height)
            if env.is_empty(*cell)]
    if not free:
        return
    ideal = bug[IDEAL]
    if (mood(ideal, heat[pos]) != COMFORTABLE
            and random.random() < random_move_chance):
        new_pos = random.choice(free)
    else:
        new_pos = best_cell(pos, ideal, heat, free)
    if new_pos != pos:
        env.place_member(bug, xy=new_pos)


def regroup(env, bugs, heat):
    """
    Put every bug in the group its cell's temperature calls for.
    """
    for bug in bugs:
        new_grp = mood(bug[IDEAL], heat[tuple(bug.get_pos())])
        old_grp = bug.prim_group_nm()
        if new_grp != old_grp:
            agt.split(env.members[old_grp], bug)
            agt.join(env.members[new_grp], bug)


def heatbugs_action(env, **kwargs):
    """
    Run one period: see the module docstring.
    """
    params = get_params()
    heat = get_heat(env)
    bugs = get_bugs(env)
    for bug in bugs:
        heat[tuple(bug.get_pos())] += bug[OUTPUT]
    heat = evaporate(diffuse(heat, params[DIFFUSION]), params[EVAPORATION])
    acts.get_model().heat = heat
    random.shuffle(bugs)
    for bug in bugs:
        move_bug(env, bug, heat, params[RANDOM_MOVE])
    regroup(env, bugs, heat)
    return acts.DONT_MOVE


def mean_unhappiness(env):
    """
    How far, on average, the bugs are from their ideal temperature.
    """
    heat = get_heat(env)
    bugs = get_bugs(env)
    if not bugs:
        return 0.0
    return sum(unhappiness(bug[IDEAL], heat[tuple(bug.get_pos())])
               for bug in bugs) / len(bugs)


def create_bug(name, i, action=None, **kwargs):
    """
    Create a bug with its own ideal temperature and heat output.
    Names are unique because each group numbers its own members, and
    the group's name starts the bug's name.
    """
    (lo_ideal, hi_ideal) = ordered(acts.get_prop(MIN_IDEAL, DEF_MIN_IDEAL),
                                   acts.get_prop(MAX_IDEAL, DEF_MAX_IDEAL))
    (lo_out, hi_out) = ordered(acts.get_prop(MIN_OUTPUT, DEF_MIN_OUTPUT),
                               acts.get_prop(MAX_OUTPUT, DEF_MAX_OUTPUT))
    return acts.Agent(f"{name}{i}", action=action,
                      attrs={IDEAL: random.uniform(lo_ideal, hi_ideal),
                             OUTPUT: random.uniform(lo_out, hi_out)})


def ordered(low, high):
    (low, high) = (float(low), float(high))
    return (low, high) if low <= high else (high, low)


heatbugs_grps = {
    TOO_COLD: {
        mdl.MBR_CREATOR: create_bug,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: DEF_NUM_BUGS,
        mdl.COLOR: acts.BLUE,
    },
    COMFORTABLE: {
        mdl.MBR_CREATOR: create_bug,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GREEN,
    },
    TOO_HOT: {
        mdl.MBR_CREATOR: create_bug,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.ORANGE,
    },
}


def starting_bugs(num_bugs, width, height):
    """
    How many bugs to start with, keeping the grid no more than
    MAX_CROWDING full.
    """
    return max(0, min(int(num_bugs), int(width * height * MAX_CROWDING)))


class Heatbugs(mdl.Model):
    """
    Heatbugs: all of the rules are in the env's action.
    Every bug starts out too cold, since the grid starts out cold.
    """
    def create_groups(self):
        self.heat = None
        self.grp_struct = {nm: dict(grp)
                           for nm, grp in heatbugs_grps.items()}
        self.grp_struct[TOO_COLD][mdl.NUM_MBRS] = starting_bugs(
            self.get_prop(NUM_BUGS, DEF_NUM_BUGS), self.width, self.height)
        return super().create_groups()

    def create_env(self, env_action=None, random_placing=True):
        return super().create_env(env_action=heatbugs_action,
                                  random_placing=True)


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    return Heatbugs(MODEL_NAME, grp_struct=heatbugs_grps, props=props,
                    create_for_test=create_for_test, exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
