"""
Diffusion Limited Aggregation (DLA).

After the NetLogo DLA model: Wilensky, U. (1997). NetLogo DLA model.
http://ccl.northwestern.edu/netlogo/models/DLA. Center for Connected
Learning and Computer-Based Modeling, Northwestern University,
Evanston, IL. DLA itself is due to Witten, T. A. & Sander, L. M. (1981),
Phys. Rev. Lett. 47, 1400.

The rules:
- The grid wraps around at its edges (it is a torus).
- At the start there is one cluster cell, at the centre, and
  `num_wanderers` particles scattered over empty cells
  (none of them touching the cluster).
- Each period every wanderer takes `steps_per_period` steps.
  A step moves it to one of its (up to 8) empty neighbouring cells,
  chosen at random; if all its neighbours are full it stays put.
- After each step, if the wanderer touches the cluster (any of its
  8 neighbours is a cluster cell), it sticks with probability
  `stickiness`: it joins the Cluster group and never moves again.
- If `replace_wanderers` is on, at the end of each period a new
  wanderer is released at a random empty cell for each one that
  stuck, preferably outside the cluster's current reach,
  so the number of wanderers stays the same and the cluster keeps
  growing.
- The moment the cluster reaches within `EDGE_MARGIN` cells of the
  edge of the grid, growth is over: everything freezes (so the cluster never
  wraps around the torus and joins up with itself).

Because a wanderer is far more likely to bump into the tip of an arm
than to find its way deep into a fjord between arms, the tips grow
fastest and the cluster becomes a branching, fractal tree rather than
a solid blob.

All the moving and sticking is done in one env action, working on
sets and dicts of positions, so the agents themselves have no actions.
"""

import math
import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "dla"

CLUSTER = "Cluster"
WANDERERS = "Wanderers"

DEF_NUM_WANDERERS = 300
DEF_STEPS_PER_PERIOD = 5
DEF_STICKINESS = 1.0
DEF_REPLACE = True

# the cluster stops growing when it gets this close to the grid's edge:
EDGE_MARGIN = 2

# how hard we try to release a new wanderer away from the cluster:
RELEASE_ATTEMPTS = 200

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def neighbors(pos, width, height):
    """
    The 8 cells around `pos` on a torus of the given size.
    """
    (x, y) = pos
    return [((x + dx) % width, (y + dy) % height)
            for (dx, dy) in NEIGHBOR_OFFSETS]


def touches_cluster(pos, cluster, width, height):
    """
    Is any of the 8 cells around `pos` part of the cluster?
    """
    return any(nbr in cluster for nbr in neighbors(pos, width, height))


def random_step(pos, occupied, width, height, rng=random):
    """
    Return the cell a wanderer at `pos` steps to: a random empty
    neighbour, or `pos` itself if every neighbour is occupied.
    """
    empties = [nbr for nbr in neighbors(pos, width, height)
               if nbr not in occupied]
    if not empties:
        return pos
    return rng.choice(empties)


def sticks(pos, cluster, width, height, stickiness=1.0, rng=random):
    """
    Does a wanderer at `pos` stick to the cluster?
    It must touch the cluster, and then sticks with prob. `stickiness`.
    """
    if not touches_cluster(pos, cluster, width, height):
        return False
    return stickiness >= 1.0 or rng.random() < stickiness


def torus_dist(a, b, width, height):
    """
    Straight-line distance between two cells on a torus.
    """
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return math.hypot(min(dx, width - dx), min(dy, height - dy))


def cluster_radius(cluster, center, width, height):
    """
    How far the furthest cluster cell is from `center`.
    """
    return max((torus_dist(c, center, width, height) for c in cluster),
               default=0.0)


def axis_reach(cluster, center, width, height):
    """
    The largest x- or y-offset (on the torus) of any cluster cell
    from `center`.
    """
    reach = 0
    for (x, y) in cluster:
        dx = abs(x - center[0])
        dy = abs(y - center[1])
        reach = max(reach, min(dx, width - dx), min(dy, height - dy))
    return reach


def reached_edge(cluster, center, width, height):
    """
    Has the cluster grown to within EDGE_MARGIN of the grid's edge?
    """
    return (axis_reach(cluster, center, width, height)
            >= min(width, height) // 2 - EDGE_MARGIN)


def step_all(trips, cluster, occupied, dims, params, stuck, rng=random):
    """
    Give each wanderer in `trips` (pos -> (agent, start pos)) one step,
    moving the ones that stick into `stuck`.
    If `params` has a "center", stop as soon as the cluster reaches
    the edge, and return True; otherwise return False.
    """
    (width, height) = dims
    center = params.get("center")
    for pos in list(trips):
        (agent, origin) = trips.pop(pos)
        new = random_step(pos, occupied, width, height, rng)
        occupied.discard(pos)
        occupied.add(new)
        if not sticks(new, cluster, width, height,
                      params["stickiness"], rng):
            trips[new] = (agent, origin)
            continue
        cluster.add(new)
        stuck.append((agent, origin, new, True))
        if center is not None and reached_edge({new}, center, *dims):
            return True
    return False


def walk(wanderers, cluster, occupied, dims, params, rng=random):
    """
    Move every wanderer in `wanderers` (a dict pos -> agent)
    `params["steps"]` times, sticking those that touch the cluster
    (and stopping early if the cluster reaches the edge: see step_all).
    Updates `wanderers`, `cluster` and `occupied` in place.
    Returns a list of (agent, old pos, new pos, stuck?) for every
    wanderer, where old pos is where it started the period.
    """
    trips = {pos: (agent, pos) for pos, agent in wanderers.items()}
    stuck = []
    for _ in range(params["steps"]):
        if step_all(trips, cluster, occupied, dims, params, stuck, rng):
            break
    wanderers.clear()
    wanderers.update({pos: agent for pos, (agent, _) in trips.items()})
    return [(agent, origin, pos, False)
            for pos, (agent, origin) in trips.items()] + stuck


def release_spot(cluster, occupied, dims, center, reach, rng=random):
    """
    Pick an empty cell, not touching the cluster, for a new wanderer;
    try for one further than `reach` from `center` first.
    None if there is none.
    """
    (width, height) = dims
    fallback = None
    for _ in range(RELEASE_ATTEMPTS):
        pos = (rng.randrange(width), rng.randrange(height))
        if pos in occupied or touches_cluster(pos, cluster, width, height):
            continue
        if torus_dist(pos, center, width, height) > reach:
            return pos
        if fallback is None:
            fallback = pos
    return fallback


def create_particle(name, i, action=None, **kwargs):
    """
    Create a particle: it has no action, since the env moves it.
    `i` must be unique across the run.
    """
    return acts.Agent(f"{name}{i}", action=None, **kwargs)


def new_particle(env, grp_nm, pos):
    """
    Make a particle, put it in group `grp_nm` and place it at `pos`.
    The group's (serialized) count of members ever made keeps names
    unique; a particle keeps its name when it joins the cluster.
    """
    group = env.members[grp_nm]
    particle = create_particle(grp_nm, group.num_mbrs_ever)
    group.num_mbrs_ever += 1
    agt.join(group, particle)
    env.place_member(particle, xy=pos)
    return particle


def grid_state(env):
    """
    Read the grid: (wanderers dict pos -> agent, cluster set,
    occupied set).
    """
    wgrp = env.members[WANDERERS]
    cgrp = env.members[CLUSTER]
    wanderers = {tuple(wgrp[nm].get_pos()): wgrp[nm] for nm in wgrp}
    cluster = {tuple(cgrp[nm].get_pos()) for nm in cgrp}
    return wanderers, cluster, set(wanderers) | cluster


def apply_moves(env, trips):
    """
    Put the results of a walk onto the grid: clear every old cell
    first, so a wanderer may take a cell another has just left,
    then fill the new ones and move the stuck into the Cluster group.
    """
    for (agent, old, new, _) in trips:
        if old != new:
            env.remove_location(old)
    for (agent, old, new, stuck) in trips:
        if old != new:
            env.add_location(new[0], new[1], agent)
            agent.set_pos(*new)
        if stuck:
            agt.split(env.members[WANDERERS], agent)
            agt.join(env.members[CLUSTER], agent)


def dla_action(env, **kwargs):
    """
    One period: walk the wanderers, stick those that touch the
    cluster and, if asked, release replacements.
    """
    wanderers, cluster, occupied = grid_state(env)
    center = tuple(env.get_center())
    dims = (env.width, env.height)
    if reached_edge(cluster, center, *dims):
        return acts.DONT_MOVE
    params = {"steps": acts.get_prop("steps_per_period",
                                     DEF_STEPS_PER_PERIOD),
              "stickiness": acts.get_prop("stickiness", DEF_STICKINESS),
              "center": center}
    trips = walk(wanderers, cluster, occupied, dims, params)
    apply_moves(env, trips)
    if acts.get_prop("replace_wanderers", DEF_REPLACE):
        reach = cluster_radius(cluster, center, *dims) + 2
        for _ in range(sum(trip[3] for trip in trips)):
            pos = release_spot(cluster, occupied, dims, center, reach)
            if pos is None:
                break
            occupied.add(pos)
            new_particle(env, WANDERERS, pos)
    return acts.DONT_MOVE


dla_grps = {
    CLUSTER: {
        mdl.MBR_CREATOR: create_particle,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.NAVY,
    },
    WANDERERS: {
        mdl.MBR_CREATOR: create_particle,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.ORANGE,
    },
}


class DLA(mdl.Model):
    """
    Diffusion limited aggregation.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, plant the seed and scatter the wanderers,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=dla_action, random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        env = self.env
        center = tuple(env.get_center())
        new_particle(env, CLUSTER, center)
        cluster = {center}
        dims = (env.width, env.height)
        free = [(x, y) for x in range(env.width) for y in range(env.height)
                if not touches_cluster((x, y), cluster, *dims)
                and (x, y) != center]
        num = max(0, min(self.get_prop("num_wanderers", DEF_NUM_WANDERERS),
                         len(free)))
        for pos in random.sample(free, num):
            new_particle(env, WANDERERS, pos)


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return DLA(serial_obj=serial_obj)
    else:
        return DLA(MODEL_NAME,
                   grp_struct=dla_grps,
                   props=props,
                   create_for_test=create_for_test,
                   exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
