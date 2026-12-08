"""
The babysitting co-op: the classic story of a monetary recession.

Members of a co-op pay each other in coupons for babysitting: one coupon
buys one evening out. A member holding no more coupons than they want to
keep in reserve stays in and babysits to earn more; a member with spare
coupons goes out half the time. Each period every member who wants to go
out is matched with a member who wants to babysit; whoever cannot find a
match is "unemployed". When unemployment rises past a threshold the
central bank prints coupons and hands them to every member.

As the v2 version noted, the central bank intervenes again and again,
rather than only a few times as one might expect once there are enough
coupons around: members with spare coupons go out at random, so the
numbers wanting to babysit and to go out rarely match.
"""

import copy
import json
import math
import random

import lib.actions as acts
import lib.env as env
import lib.model as mdl
import lib.utils as utl

MODEL_NAME = "coop"

DEF_BABYSITTER = 10
DEF_DESIRED_CASH_BAL = 8
DEF_COUPON = 2
DEF_SIGMA = 0.2
DEF_PERCENT = 10

CO_OP_MEMBERS = "Co-op members"
CENTRAL_BANK = "Central bank"
BANK = "The bank"  # the bank agent: must not share its group's name

GOAL = "goal"
COUPONS = "coupons"
DESIRED_CASH = "desired_cash"
BABYSIT = "BABYSITTING"
GO_OUT = "GOING_OUT"

# env attributes: kept on the env so they survive serialization.
LAST_EXCHG = "last_per_exchg"
LAST_UNEMP = "last_per_unemp"
LAST_SITTERS = "last_per_sitters"
LAST_GOING_OUT = "last_per_going_out"
NUM_ROUNDS = "num_rounds"
CB_INTERVEN_PTS = "CB_interven_pts"

# the series we chart:
SITTERS = "Babysitting"
GOING_OUT = "Going out"
EXCHANGES = "Exchanges"
AVG_COUPONS = "Coupons per member"


def get_env_attr(attr, default=None):
    """
    Fetch one of our attributes from the model's env.
    """
    return acts.get_model().env.get_attr(attr, default)


def set_env_attr(attr, val):
    """
    Set one of our attributes on the model's env.
    """
    acts.get_model().env.set_attr(attr, val)


def get_members():
    """
    The co-op members group.
    """
    return acts.get_group(CO_OP_MEMBERS)


def wants_to_sit(agent, *args):
    """
    Does the agent want to babysit this period?
    """
    return agent[GOAL] == BABYSIT


def wants_to_go_out(agent, *args):
    """
    Does the agent want to go out this period?
    """
    return agent[GOAL] == GO_OUT


def get_sitters(co_op_members):
    """
    The members who want to babysit.
    """
    return [co_op_members[nm] for nm in co_op_members
            if wants_to_sit(co_op_members[nm])]


def get_going_out(co_op_members):
    """
    The members who want to go out.
    """
    return [co_op_members[nm] for nm in co_op_members
            if wants_to_go_out(co_op_members[nm])]


def coop_action(coop_env, **kwargs):
    """
    The env action: match those who want to go out with those who
    want to babysit; each match moves one coupon from the one going
    out to the sitter. Record exchanges and "unemployment".
    """
    members = get_members()
    sitters = get_sitters(members)
    going_out = get_going_out(members)
    exchanges = min(len(sitters), len(going_out))
    for i in range(exchanges):
        sitters[i][COUPONS] += 1
        going_out[i][COUPONS] -= 1
    set_env_attr(LAST_SITTERS, len(sitters))
    set_env_attr(LAST_GOING_OUT, len(going_out))
    set_env_attr(LAST_EXCHG, exchanges)
    set_env_attr(LAST_UNEMP, max(len(sitters), len(going_out)) - exchanges)
    return acts.DONT_MOVE


def distribute_coupons(agent):
    """
    Distribute coupons from the central bank to each member.
    Coupons are gaussian distributed based on extra_coupons and extra_dev.
    """
    members = get_members()
    for nm in members:
        members[nm][COUPONS] += int(utl.gaussian(agent["extra_coupons"],
                                                 agent["extra_dev"]))


def babysitter_action(agent, **kwargs):
    """
    Co-op members act as follows:
    if the coupons they hold are no more than their desired cash
    balance, they babysit; otherwise there is a 50-50 chance they
    go out.
    """
    if agent[COUPONS] <= agent[DESIRED_CASH]:
        agent[GOAL] = BABYSIT
    elif random.random() > .5:
        agent[GOAL] = GO_OUT
    else:
        agent[GOAL] = BABYSIT
    return acts.DONT_MOVE


def central_bank_action(agent, **kwargs):
    """
    If "unemployment" is up enough, distribute coupons!
    Enough is a parameter (percent_change).
    """
    set_env_attr(NUM_ROUNDS, get_env_attr(NUM_ROUNDS, 0) + 1)
    unemp_rate = (get_env_attr(LAST_UNEMP, 0)
                  / max(1, len(get_members())) * 100)
    unemp_threshold = agent["percent_change"]
    if unemp_rate >= unemp_threshold:
        acts.get_model().user.tell(
            f"Unemployment has risen to {unemp_rate:.1f}%, at least "
            + f"{unemp_threshold}%: the central bank intervened.")
        get_env_attr(CB_INTERVEN_PTS).append(
            [get_env_attr(NUM_ROUNDS), get_env_attr(LAST_EXCHG)])
        distribute_coupons(agent)
    return acts.DONT_MOVE


def create_babysitter(name, i, action=babysitter_action, **kwargs):
    """
    Create a babysitter.
    """
    mean_coupons = acts.get_prop("average_coupons", DEF_COUPON)
    dev = acts.get_prop("deviation", DEF_SIGMA)
    return acts.Agent(name + str(i), action=action,
                      attrs={GOAL: None,
                             COUPONS: int(utl.gaussian(mean_coupons, dev)),
                             DESIRED_CASH: acts.get_prop(
                                 "desired_cash", DEF_DESIRED_CASH_BAL)})


def create_central_bank(name, i, action=central_bank_action, **kwargs):
    """
    Create the central bank that distributes the coupons.
    """
    return acts.Agent(BANK, action=action,
                      attrs={"percent_change": acts.get_prop(
                                 "percent_change", DEF_PERCENT),
                             "extra_coupons": acts.get_prop(
                                 "extra_coupons", DEF_COUPON),
                             "extra_dev": acts.get_prop(
                                 "extra_deviation", DEF_SIGMA)})


coop_grps = {
    CO_OP_MEMBERS: {
        mdl.MBR_CREATOR: create_babysitter,
        mdl.MBR_ACTION: babysitter_action,
        mdl.NUM_MBRS: DEF_BABYSITTER,
        mdl.NUM_MBRS_PROP: "num_babysitter",
        mdl.COLOR: acts.RED,
    },
    CENTRAL_BANK: {
        mdl.MBR_CREATOR: create_central_bank,
        mdl.MBR_ACTION: central_bank_action,
        mdl.NUM_MBRS: 1,
        mdl.COLOR: acts.GREEN,
    },
}


class Coop(mdl.Model):
    """
    The babysitting co-op. The base model does most of the work:
    here we size the grid to fit the members, keep the exchange
    figures on the env, and chart our own series.
    """

    def __init__(self, model_nm=MODEL_NAME, serial_obj=None, **kwargs):
        if serial_obj is not None:
            from APIServer import model_singleton
            model_singleton.instance = self
            self.num_switches = 0
            self.agents = {}
            self.create_from_serial_obj(serial_obj)
        else:
            super().__init__(model_nm, **kwargs)

    def to_json(self):
        """
        As the base model's, but encoded down to plain JSON types (props,
        groups and agents included), so `json.dumps()` works on it as is.
        """
        return json.loads(json.dumps(super().to_json(),
                                     cls=acts.AgentEncoder))

    def handle_props(self, props, model_dir=None):
        """
        Make the grid just big enough to seat everyone, at about
        half full.
        """
        super().handle_props(props, model_dir=model_dir)
        num_mbrs = self.props.get("num_babysitter", DEF_BABYSITTER)
        side = max(acts.DEF_WIDTH, math.ceil(math.sqrt(2 * (num_mbrs + 1))))
        self.height = side
        self.width = side

    def create_env(self, env_action=None, random_placing=True):
        """
        Create the env and put our bookkeeping attributes on it.
        """
        super().create_env(env_action=env_action,
                           random_placing=random_placing)
        self.env.set_attr(LAST_EXCHG, 0)
        self.env.set_attr(LAST_UNEMP, 0)
        self.env.set_attr(NUM_ROUNDS, 0)
        self.env.set_attr(CB_INTERVEN_PTS, [])
        return self.env

    def create_pop_hist(self):
        """
        Chart who babysits, who goes out, how many exchanges happen,
        and the coupons each member holds on average.
        """
        self.env.pop_hist = env.PopHist()
        self.record_pops()

    def update_pop_hist(self):
        """
        Record our series each period.
        """
        self.env.pop_hist.add_period()
        self.record_pops()

    def record_pops(self):
        """
        Record the current value of each of our series.
        The env acts before the members choose, so it matches up the
        goals chosen last period: we chart the sitters and goers it
        matched, so they line up with the exchanges.
        """
        members = self.env.members[CO_OP_MEMBERS]
        coupons = [members[nm][COUPONS] for nm in members]
        hist = self.env.pop_hist
        hist.record_pop(SITTERS, self.env.get_attr(LAST_SITTERS, 0))
        hist.record_pop(GOING_OUT, self.env.get_attr(LAST_GOING_OUT, 0))
        hist.record_pop(EXCHANGES, self.env.get_attr(LAST_EXCHG, 0))
        hist.record_pop(AVG_COUPONS,
                        round(sum(coupons) / max(1, len(coupons)), 2))

    def rpt_census(self, acts, moves):
        """
        Report the number of babysitters each period.
        """
        members = self.env.members[CO_OP_MEMBERS]
        return ("Number of babysitters is: "
                + str(len(get_sitters(members))) + "\n")

    def num_interventions(self):
        """
        How many times has the central bank intervened?
        """
        return len(self.env.get_attr(CB_INTERVEN_PTS, []))


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Coop(serial_obj=serial_obj)
    return Coop(MODEL_NAME,
                grp_struct=copy.deepcopy(coop_grps),
                props=props,
                env_action=coop_action,
                create_for_test=create_for_test,
                exec_key=exec_key)


def main():
    """
    Run the model from the command line.
    """
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
