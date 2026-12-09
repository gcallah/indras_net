"""
A spatial Prisoner's Dilemma.

After Nowak, M. A. and May, R. M. (1992). Evolutionary games and spatial
chaos. Nature 359, 826-829; and the NetLogo PD Basic Evolutionary model:
Wilensky, U. (2002). NetLogo PD Basic Evolutionary model.
http://ccl.northwestern.edu/netlogo/models/PDBasicEvolutionary. Center
for Connected Learning and Computer-Based Modeling, Northwestern
University, Evanston, IL.

Every cell of the grid holds one player, who either cooperates or
defects. The grid wraps around at its edges (it is a torus), so every
player has exactly 8 neighbours.

Each period, every player plays one round of the Prisoner's Dilemma
with each of its 8 neighbours and, as Nowak and May have it, with
itself, and adds up its payoffs:

- two cooperators each get 1;
- a defector playing a cooperator gets the defection award `b`
  (more than 1), and the cooperator gets 0;
- two defectors each get 0.

Then every player adopts the strategy of the highest scorer among
itself and its neighbours, all at once. (If the best score is shared
by players of both strategies, the player keeps its own.)

Defecting always pays more in a single round, yet cooperators can
survive in clusters, where they mostly play each other. For a middle
range of `b` (roughly 1.8 to 2) neither strategy wins: clusters of
cooperators keep growing, being invaded and splitting, in ever-changing
patterns.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "prisoners_dilemma"

COOPERATORS = "Cooperators"
DEFECTORS = "Defectors"

PCT_DEFECT = "pct_defectors"
DEFECT_AWARD = "defection_award"

DEF_PCT_DEFECT = 0.1
DEF_DEFECT_AWARD = 1.85

COOP_PAYOFF = 1.0

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def neighbors(pos, width, height):
    """
    The 8 cells around `pos`, wrapping at the edges.
    """
    (x, y) = pos
    return [((x + dx) % width, (y + dy) % height)
            for (dx, dy) in NEIGHBOR_OFFSETS]


def payoff(me_coops, other_coops, award=DEF_DEFECT_AWARD):
    """
    What a player gets from one round against another.
    `me_coops` and `other_coops` are True for cooperate.
    """
    if not other_coops:
        return 0.0
    return COOP_PAYOFF if me_coops else award


def scores(coops, width, height, award=DEF_DEFECT_AWARD):
    """
    `coops` maps each (x, y) to True (cooperates) or False (defects).
    Return a dict mapping each (x, y) to that player's total payoff
    from playing its 8 neighbours and itself.
    """
    totals = {}
    for pos, me in coops.items():
        total = payoff(me, me, award)
        for nbr in neighbors(pos, width, height):
            total += payoff(me, coops[nbr], award)
        totals[pos] = total
    return totals


def next_strategies(coops, width, height, award=DEF_DEFECT_AWARD):
    """
    Return the strategies for the next period: each player copies
    the best scorer among itself and its neighbours, all at once.
    """
    totals = scores(coops, width, height, award)
    new = {}
    for pos, me in coops.items():
        best = totals[pos]
        best_strats = {me}
        for nbr in neighbors(pos, width, height):
            if totals[nbr] > best:
                best = totals[nbr]
                best_strats = {coops[nbr]}
            elif totals[nbr] == best:
                best_strats.add(coops[nbr])
        new[pos] = me if me in best_strats else (not me)
    return new


def get_players(env):
    """
    Return a dict mapping each (x, y) to the agent playing there.
    """
    players = {}
    for grp_nm in (COOPERATORS, DEFECTORS):
        grp = env.members[grp_nm]
        for nm in grp:
            players[tuple(grp[nm].get_pos())] = grp[nm]
    return players


def get_strategies(env):
    """
    Return a dict mapping each (x, y) to True (cooperates)
    or False (defects).
    """
    coops = env.members[COOPERATORS]
    return {pos: player.name in coops
            for pos, player in get_players(env).items()}


def pd_action(env, **kwargs):
    """
    Everyone plays, then copies the best scorer nearby;
    the switches all happen together at the end of the period.
    """
    players = get_players(env)
    coop_grp = env.members[COOPERATORS]
    coops = {pos: p.name in coop_grp for pos, p in players.items()}
    award = acts.get_prop(DEFECT_AWARD, DEF_DEFECT_AWARD)
    new = next_strategies(coops, env.width, env.height, award)
    for pos, coop in new.items():
        if coop != coops[pos]:
            (old_grp, new_grp) = ((DEFECTORS, COOPERATORS) if coop
                                  else (COOPERATORS, DEFECTORS))
            acts.add_switch(players[pos], old_grp, new_grp)
    return acts.DONT_MOVE


def create_player(name, i, action=None, **kwargs):
    """
    Create a player. `i` must be unique across the run.
    """
    return acts.Agent(f"player{i}", action=action, **kwargs)


pd_grps = {
    COOPERATORS: {
        mdl.MBR_CREATOR: create_player,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    DEFECTORS: {
        mdl.MBR_CREATOR: create_player,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
}


class PrisonersDilemma(mdl.Model):
    """
    A spatial Prisoner's Dilemma.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, fill every cell with a player,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=pd_action, random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        pct_defect = self.get_prop(PCT_DEFECT, DEF_PCT_DEFECT)
        i = 0
        for x in range(self.width):
            for y in range(self.height):
                grp = self.env.members[DEFECTORS
                                       if random.random() < pct_defect
                                       else COOPERATORS]
                player = create_player(grp.name, i)
                i += 1
                agt.join(grp, player)
                self.env.place_member(player, xy=(x, y))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return PrisonersDilemma(serial_obj=serial_obj)
    else:
        return PrisonersDilemma(MODEL_NAME,
                                grp_struct=pd_grps,
                                props=props,
                                create_for_test=create_for_test,
                                exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
