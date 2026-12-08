"""
A party that lives or dies by its beer.

Some men and women start out at the party, and the rest at home.
Each period, everyone at the party drinks some beer. While there is
enough beer to go round, a guest may call a friend of the same sex who is
at home nearby, and that friend comes along bringing more beer.
When the beer runs low, guests start to leave.
"""
import random

import lib.actions as acts
import lib.model as mdl

DEF_NUM_MBRS = 15
DEF_NUM_BEER = 50
DEF_DRINK_BEER_RATE = 2
CALL_PROB = 0.5
MIN_BEER_BROUGHT = 5
MAX_BEER_BROUGHT = 10
# guests start leaving when the beer left falls below this many rounds:
LOW_BEER_ROUNDS = 0.5

# Names
MODEL_NAME = "party"
MALE_AT_PARTY = "male at party"
FEMALE_AT_PARTY = "female at party"
MALE_AT_HOME = "male at home"
FEMALE_AT_HOME = "female at home"
CALLED_IN = "called in period"

AT_PARTY = [MALE_AT_PARTY, FEMALE_AT_PARTY]

opp_group = {
    MALE_AT_PARTY: MALE_AT_HOME,
    MALE_AT_HOME: MALE_AT_PARTY,
    FEMALE_AT_PARTY: FEMALE_AT_HOME,
    FEMALE_AT_HOME: FEMALE_AT_PARTY,
}


def num_at_party():
    return sum(len(acts.get_group(grp_nm)) for grp_nm in AT_PARTY)


def call_friend(agent):
    """
    A guest may call a friend of the same sex who is at home nearby.
    The friend comes to the party (next period) and brings beer.
    Return the friend called, or None.
    """
    if random.random() >= CALL_PROB:
        return None
    home_grp = opp_group[agent.group_name()]
    period = acts.get_model().period
    friend = find_nbr(agent, lambda nbr: (nbr.group_name() == home_grp
                                          and nbr.get_attr(CALLED_IN)
                                          != period))
    if friend is not None:
        friend[CALLED_IN] = period  # so no one else calls them this period
        acts.add_switch(friend, old_group=home_grp,
                        new_group=opp_group[home_grp])
        bring_beer(acts.get_model())
    return friend


def find_nbr(agent, pred):
    """
    Return a neighbor (one of the 8 cells around `agent`) satisfying `pred`,
    or None.
    """
    env = acts.get_model().env
    (x, y) = agent.get_pos()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            nbr = env.get_agent_at(x + dx, y + dy)
            if nbr is not None and nbr is not agent and pred(nbr):
                return nbr
    return None


def bring_beer(party):
    """
    A new arrival brings some rounds of beer.
    """
    party.beer += (random.randint(MIN_BEER_BROUGHT, MAX_BEER_BROUGHT)
                   * party.drink_rate)


def leave_party(agent):
    acts.add_switch(agent, agent.group_name(), opp_group[agent.group_name()])


def drink_beer(agent):
    """
    If there is enough beer, drink some and maybe call a friend;
    otherwise go home.
    """
    party = acts.get_model()
    low_beer = num_at_party() * party.drink_rate * LOW_BEER_ROUNDS
    if party.beer < party.drink_rate or party.beer < low_beer:
        leave_party(agent)
    else:
        party.beer -= party.drink_rate
        call_friend(agent)


def party_goer_action(agent, **kwargs):
    """
    People at home wait for a call; people at the party drink
    and mingle (move around).
    """
    if agent.group_name() in AT_PARTY:
        drink_beer(agent)
        return acts.MOVE
    return acts.DONT_MOVE


party_grps = {
    MALE_AT_PARTY: {
        mdl.MBR_ACTION: party_goer_action,
        mdl.NUM_MBRS: DEF_NUM_MBRS,
        mdl.NUM_MBRS_PROP: "initial_num_male_party",
        mdl.COLOR: acts.BLUE,
    },
    MALE_AT_HOME: {
        mdl.MBR_ACTION: party_goer_action,
        mdl.NUM_MBRS: DEF_NUM_MBRS,
        mdl.NUM_MBRS_PROP: "num_male_home",
        mdl.COLOR: acts.NAVY,
    },
    FEMALE_AT_PARTY: {
        mdl.MBR_ACTION: party_goer_action,
        mdl.NUM_MBRS: DEF_NUM_MBRS,
        mdl.NUM_MBRS_PROP: "initial_num_female_party",
        mdl.COLOR: acts.RED,
    },
    FEMALE_AT_HOME: {
        mdl.MBR_ACTION: party_goer_action,
        mdl.NUM_MBRS: DEF_NUM_MBRS,
        mdl.NUM_MBRS_PROP: "num_female_home",
        mdl.COLOR: acts.MAGENTA,
    },
}


class Party(mdl.Model):
    """
    The party model: the beer supply is kept on the model.
    """
    def handle_props(self, props):
        super().handle_props(props)
        self.beer = self.get_prop("initial_num_beer", DEF_NUM_BEER)
        self.drink_rate = self.get_prop("drink_beer_rate",
                                        DEF_DRINK_BEER_RATE)


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Party(serial_obj=serial_obj)
    else:
        return Party(MODEL_NAME, grp_struct=party_grps, props=props,
                     create_for_test=create_for_test, exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
