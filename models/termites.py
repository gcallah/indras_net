"""
Termites gathering wood chips into piles.

After the NetLogo Termites model: Wilensky, U. (1997). NetLogo Termites
model. http://ccl.northwestern.edu/netlogo/models/Termites. Center for
Connected Learning and Computer-Based Modeling, Northwestern University,
Evanston, IL.

Wood chips are scattered at random over a grid, and termites wander
among them. A grid cell holds one thing at most, a chip or a termite,
and the grid wraps around at its edges (it is a torus).

Each period, every termite (in random order) takes `steps_per_period`
steps. A step picks one of the 8 neighbouring cells at random:

- If the cell is empty, the termite moves there.
- If it holds another termite, the termite stays put.
- If it holds a chip and the termite is empty-handed, the termite picks
  the chip up and moves into its cell.
- If it holds a chip and the termite is already carrying one, the
  termite drops its chip on an empty cell next to the one it bumped
  into (or, if there is none, next to itself), so it adds to the pile.

After picking a chip up or putting one down, the termite wanders off
for a few steps (`GET_AWAY_STEPS`) without looking at chips, so it does
not just take back the chip it dropped or drop the one it took.

No termite plans anything, and a pile is as likely to lose a chip as
to gain one. But a pile that vanishes never comes back, so over time
the chips gather into fewer and bigger piles.

All the walking is done in one env action, working on sets and dicts of
positions; the chips and termites themselves have no actions.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "termites"

CHIPS = "Wood chips"
EMPTY_HANDED = "Termites"
CARRYING = "Termites carrying chips"

DEF_CHIP_DENSITY = 0.2
DEF_NUM_TERMITES = 80
DEF_STEPS_PER_PERIOD = 10

# how far a termite wanders off after picking up or dropping a chip:
GET_AWAY_STEPS = 5

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def neighbors(pos, width, height):
    """
    The 8 cells around `pos`, wrapping at the edges.
    """
    (x, y) = pos
    return [((x + dx) % width, (y + dy) % height)
            for (dx, dy) in NEIGHBOR_OFFSETS]


def wander(pos, occupied, width, height, steps, rng=random):
    """
    Take `steps` random steps, each onto an empty neighbour if the
    random choice is empty (else stay put). Updates `occupied`.
    Return the new position.
    """
    for _ in range(steps):
        target = rng.choice(neighbors(pos, width, height))
        if target not in occupied:
            occupied.discard(pos)
            occupied.add(target)
            pos = target
    return pos


def drop_spot(pos, chip, occupied, width, height, rng=random):
    """
    Where a carrying termite at `pos`, having bumped into the chip at
    `chip`, puts its own chip: an empty cell next to that chip,
    else an empty cell next to itself, else None (it keeps it).
    """
    for around in (chip, pos):
        free = [c for c in neighbors(around, width, height)
                if c not in occupied]
        if free:
            return rng.choice(free)
    return None


def step_termite(termite, chips, termites, dims, rng=random):
    """
    One step for `termite`, a dict with "pos" and "carrying".
    `chips` is the set of chip cells and `termites` the set of
    termite cells; both are updated.
    """
    (width, height) = dims
    pos = termite["pos"]
    target = rng.choice(neighbors(pos, width, height))
    occupied = chips | termites
    if target in termites:
        return
    if target not in chips:
        termites.discard(pos)
        termites.add(target)
        termite["pos"] = target
        return
    if not termite["carrying"]:
        chips.discard(target)
        termites.discard(pos)
        termites.add(target)
        termite["pos"] = target
        termite["carrying"] = True
    else:
        spot = drop_spot(pos, target, occupied, width, height, rng)
        if spot is None:
            return
        chips.add(spot)
        termite["carrying"] = False
    occupied = chips | termites
    new_pos = wander(termite["pos"], occupied, width, height,
                     GET_AWAY_STEPS, rng)
    termites.discard(termite["pos"])
    termites.add(new_pos)
    termite["pos"] = new_pos


def walk(termite_list, chips, dims, steps, rng=random):
    """
    Every termite, in random order, takes `steps` steps.
    `termite_list` holds dicts with "pos" and "carrying", which are
    updated, as is the set `chips`.
    """
    termites = {t["pos"] for t in termite_list}
    order = list(termite_list)
    rng.shuffle(order)
    for termite in order:
        for _ in range(steps):
            step_termite(termite, chips, termites, dims, rng)


def num_piles(chips, width, height):
    """
    How many piles (groups of chips touching, counting diagonals)?
    """
    seen = set()
    piles = 0
    for start in chips:
        if start in seen:
            continue
        piles += 1
        seen.add(start)
        todo = [start]
        while todo:
            for nbr in neighbors(todo.pop(), width, height):
                if nbr in chips and nbr not in seen:
                    seen.add(nbr)
                    todo.append(nbr)
    return piles


def create_thing(name, i, action=None, **kwargs):
    """
    Create a chip or termite: it has no action, since the env moves it.
    `i` must be unique across the run.
    """
    return acts.Agent(f"{name}{i}", action=None, **kwargs)


def new_thing(env, grp_nm, pos):
    """
    Make a member of group `grp_nm` and place it at `pos`.
    The group's (serialized) count of members ever made keeps names
    unique.
    """
    group = env.members[grp_nm]
    thing = create_thing(grp_nm, group.num_mbrs_ever)
    group.num_mbrs_ever += 1
    agt.join(group, thing)
    env.place_member(thing, xy=pos)
    return thing


def grid_state(env):
    """
    Read the grid: (dict chip pos -> agent, list of termite dicts
    with "agent", "pos" and "carrying").
    """
    cgrp = env.members[CHIPS]
    chips = {tuple(cgrp[nm].get_pos()): cgrp[nm] for nm in cgrp}
    termites = []
    for grp_nm, carrying in ((EMPTY_HANDED, False), (CARRYING, True)):
        grp = env.members[grp_nm]
        for nm in grp:
            termites.append({"agent": grp[nm],
                             "pos": tuple(grp[nm].get_pos()),
                             "carrying": carrying})
    return chips, termites


def apply_changes(env, old_chips, new_chips, old_termites):
    """
    Put the results of a walk onto the grid: take away the chips
    picked up, move the termites (clearing every old cell first), then
    lay down the chips dropped, and switch termites that picked up or
    dropped a chip into their new group.
    """
    for pos in set(old_chips) - new_chips:
        chip = old_chips[pos]
        agt.split(env.members[CHIPS], chip)
        chip.die()
    for termite in old_termites:
        agent = termite["agent"]
        if tuple(agent.get_pos()) != termite["pos"]:
            env.remove_location(tuple(agent.get_pos()))
    for termite in old_termites:
        agent = termite["agent"]
        new = termite["pos"]
        if tuple(agent.get_pos()) != new:
            env.add_location(new[0], new[1], agent)
            agent.set_pos(*new)
        was_carrying = agent.name in env.members[CARRYING]
        if termite["carrying"] != was_carrying:
            (old_grp, new_grp) = ((CARRYING, EMPTY_HANDED) if was_carrying
                                  else (EMPTY_HANDED, CARRYING))
            agt.split(env.members[old_grp], agent)
            agt.join(env.members[new_grp], agent)
    for pos in new_chips - set(old_chips):
        new_thing(env, CHIPS, pos)


def termites_action(env, **kwargs):
    """
    One period: every termite wanders, picking up and dropping chips.
    """
    old_chips, termites = grid_state(env)
    new_chips = set(old_chips)
    walk(termites, new_chips, (env.width, env.height),
         acts.get_prop("steps_per_period", DEF_STEPS_PER_PERIOD))
    apply_changes(env, old_chips, new_chips, termites)
    return acts.DONT_MOVE


termites_grps = {
    CHIPS: {
        mdl.MBR_CREATOR: create_thing,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.TAN,
    },
    EMPTY_HANDED: {
        mdl.MBR_CREATOR: create_thing,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    CARRYING: {
        mdl.MBR_CREATOR: create_thing,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.ORANGE,
    },
}


class Termites(mdl.Model):
    """
    Termites gathering wood chips into piles.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, scatter the chips and termites,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=termites_action,
                           random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        env = self.env
        cells = [(x, y) for x in range(env.width)
                 for y in range(env.height)]
        random.shuffle(cells)
        density = min(1.0, max(0.0, self.get_prop("chip_density",
                                                  DEF_CHIP_DENSITY)))
        num_chips = int(density * len(cells))
        # leave at least one free cell so termites can move:
        num_termites = max(0, min(self.get_prop("num_termites",
                                                DEF_NUM_TERMITES),
                                  len(cells) - num_chips - 1))
        for pos in cells[:num_chips]:
            new_thing(env, CHIPS, pos)
        for pos in cells[num_chips:num_chips + num_termites]:
            new_thing(env, EMPTY_HANDED, pos)


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return Termites(serial_obj=serial_obj)
    else:
        return Termites(MODEL_NAME,
                        grp_struct=termites_grps,
                        props=props,
                        create_for_test=create_for_test,
                        exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
