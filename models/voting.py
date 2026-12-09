"""
A model of voting by local majority rule.

After the NetLogo Voting model: Wilensky, U. (1998). NetLogo Voting model.
http://ccl.northwestern.edu/netlogo/models/Voting. Center for Connected
Learning and Computer-Based Modeling, Northwestern University,
Evanston, IL.

Every cell of the grid holds one voter, who supports either the Blue
party or the Red party. The grid wraps around at its edges (it is a
torus), so every voter has exactly 8 neighbours.

Each period, every voter looks at the 9 votes made up of its own and
its 8 neighbours' votes, and adopts the majority view: 5 or more of the
9 for Blue means it votes Blue, otherwise Red. All voters decide at
once, from the votes as they stood at the start of the period.

Two options change the rule:

- `change_vote_if_tied`: if a voter's 8 neighbours split 4-4, it
  switches to the other party (otherwise it keeps its own view, which,
  counting itself, is the 5-4 majority anyway).
- `award_close_calls_to_loser`: a 5-4 split of the 9 votes (counting
  the voter) goes to the side with 4. The narrow losers win, so
  borders keep shifting and clusters slowly grow and smooth out
  ("annealing"), instead of freezing in place almost at once.

(When the neighbours split 4-4, the 9 votes split 5-4, and both options
say the same thing: switch. So the two never conflict.)

From a random start, voters quickly sort themselves into solid blocks
of one party.
"""

import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "voting"

BLUE = "Blue party"
RED = "Red party"

PCT_BLUE = "pct_blue"
CHANGE_IF_TIED = "change_vote_if_tied"
AWARD_TO_LOSER = "award_close_calls_to_loser"

DEF_PCT_BLUE = 0.5

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]

NUM_NEIGHBORS = len(NEIGHBOR_OFFSETS)
HALF = NUM_NEIGHBORS // 2


def new_vote(is_blue, blue_nbrs, change_if_tied=False,
             award_to_loser=False):
    """
    The voting rule. `is_blue` is the voter's current vote,
    `blue_nbrs` the number of its 8 neighbours voting Blue.
    Return True if the voter will vote Blue next period.
    """
    if change_if_tied and blue_nbrs == HALF:
        return not is_blue
    blue_votes = blue_nbrs + (1 if is_blue else 0)
    if award_to_loser and blue_votes in (HALF, HALF + 1):
        return blue_votes == HALF
    return blue_votes > HALF


def count_blue_nbrs(votes, width, height):
    """
    `votes` maps each (x, y) to True (Blue) or False (Red).
    Return a dict mapping each (x, y) to how many of its
    neighbours vote Blue.
    """
    counts = {pos: 0 for pos in votes}
    for (x, y), blue in votes.items():
        if blue:
            for (dx, dy) in NEIGHBOR_OFFSETS:
                nbr = ((x + dx) % width, (y + dy) % height)
                counts[nbr] += 1
    return counts


def next_votes(votes, width, height, change_if_tied=False,
               award_to_loser=False):
    """
    Return the votes for the next period, all decided at once.
    """
    counts = count_blue_nbrs(votes, width, height)
    return {pos: new_vote(blue, counts[pos], change_if_tied, award_to_loser)
            for pos, blue in votes.items()}


def num_outvoted(votes, width, height):
    """
    How many voters have most of their neighbours (5 or more of 8)
    voting the other way?
    """
    counts = count_blue_nbrs(votes, width, height)
    return sum(1 for pos, blue in votes.items()
               if (counts[pos] if not blue else NUM_NEIGHBORS - counts[pos])
               > HALF)


def num_borders(votes, width, height):
    """
    How many pairs of neighbours vote differently?
    (Each pair is counted once.) This is the length of the border
    between the parties, which shrinks as clusters grow.
    """
    counts = count_blue_nbrs(votes, width, height)
    # every Red voter's Blue neighbours are each one unlike pair:
    return sum(counts[pos] for pos, blue in votes.items() if not blue)


def get_voters(env):
    """
    Return a dict mapping each (x, y) to the agent voting there.
    """
    voters = {}
    for grp_nm in (BLUE, RED):
        grp = env.members[grp_nm]
        for nm in grp:
            voters[tuple(grp[nm].get_pos())] = grp[nm]
    return voters


def get_votes(env):
    """
    Return a dict mapping each (x, y) to True (Blue) or False (Red).
    """
    blues = env.members[BLUE]
    return {pos: voter.name in blues
            for pos, voter in get_voters(env).items()}


def voting_action(env, **kwargs):
    """
    Every voter decides its next vote from the current votes;
    the switches all happen together at the end of the period.
    """
    voters = get_voters(env)
    blues = env.members[BLUE]
    votes = {pos: voter.name in blues for pos, voter in voters.items()}
    new = next_votes(votes, env.width, env.height,
                     change_if_tied=acts.get_prop(CHANGE_IF_TIED, False),
                     award_to_loser=acts.get_prop(AWARD_TO_LOSER, False))
    for pos, blue in new.items():
        if blue != votes[pos]:
            (old_grp, new_grp) = (RED, BLUE) if blue else (BLUE, RED)
            acts.add_switch(voters[pos], old_grp, new_grp)
    return acts.DONT_MOVE


def create_voter(name, i, action=None, **kwargs):
    """
    Create a voter. `i` must be unique across the run.
    """
    return acts.Agent(f"voter{i}", action=action, **kwargs)


voting_grps = {
    BLUE: {
        mdl.MBR_CREATOR: create_voter,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    RED: {
        mdl.MBR_CREATOR: create_voter,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
}


class Voting(mdl.Model):
    """
    Voting by local majority rule.
    """
    def create_env(self, env_action=None, random_placing=True):
        """
        Make the env, fill every cell with a voter,
        then (re)start the population history so period 0 counts them.
        """
        super().create_env(env_action=voting_action, random_placing=False)
        self.populate_grid()
        self.create_pop_hist()
        return self.env

    def populate_grid(self):
        pct_blue = self.get_prop(PCT_BLUE, DEF_PCT_BLUE)
        i = 0
        for x in range(self.width):
            for y in range(self.height):
                grp = self.env.members[BLUE if random.random() < pct_blue
                                       else RED]
                voter = create_voter(grp.name, i)
                i += 1
                agt.join(grp, voter)
                self.env.place_member(voter, xy=(x, y))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return Voting(serial_obj=serial_obj)
    else:
        return Voting(MODEL_NAME,
                      grp_struct=voting_grps,
                      props=props,
                      create_for_test=create_for_test,
                      exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
