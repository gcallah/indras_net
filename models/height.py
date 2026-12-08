"""
Thomas Schelling's height model.
Every generation, each agent has one child, whose height is drawn
around the average of the agent's height and its parent's height
(so heights revert toward the family mean). In the "Natural" group
that is all that happens, so the group's average height wanders
around where it started. In the "Genetically Engineered" group no
child may be shorter than a fixed fraction of the group's current
average height ("runts" are raised to that floor), so the group's
average height ratchets upward generation after generation.

Each agent stands for a family line: when it has its child, the
child takes its place.
"""
import json
from math import isqrt
from random import gauss

import lib.actions as acts
import lib.env as env
import lib.model as mdl

MODEL_NAME = "height"

NATURAL = "Natural"
GENENG = "Genetically Engineered"

HEIGHT = "height"
PARENT_HEIGHT = "parent_height"

START_HEIGHT = 1.0
DEF_SIGMA = .1
CHILD_HEIGHT_VAR = 10  # a child's std dev is its mean height / this
# The v1 model used .67: that floor is 3+ std devs down, so it only starts
# to bind once family heights have spread out (often 50-100+ periods, and
# not on every run). At .9 the effect shows within a 30-period run.
DEF_RUNT_PCT = .9

DEF_NUM_GENENG = 10
DEF_NUM_NATURAL = 10


def child_height(agent):
    """
    Calculate the height of an agent's child.
    We use the parent's height to generate reversion to the mean.
    """
    mu = (agent[HEIGHT] + agent[PARENT_HEIGHT]) / 2
    return gauss(mu, mu / CHILD_HEIGHT_VAR)


def have_child(agent, new_height):
    """
    The child, of height `new_height`, takes its parent's place.
    """
    agent[PARENT_HEIGHT] = agent[HEIGHT]
    agent[HEIGHT] = new_height
    return new_height


def natural_action(agent, **kwargs):
    """
    Action for a natural agent: have a child.
    """
    have_child(agent, child_height(agent))
    return acts.DONT_MOVE


def geneng_action(agent, **kwargs):
    """
    Action for a genetically engineered agent: have a child,
    but no shorter than the runt height.
    """
    runt_height = acts.get_model().runt_height
    have_child(agent, max(child_height(agent), runt_height))
    return acts.DONT_MOVE


def create_geneng(name, i, action=geneng_action, **kwargs):
    """
    Create a genetically engineered agent.
    """
    return acts.Agent(name + str(i), action=action,
                      attrs={HEIGHT: START_HEIGHT,
                             PARENT_HEIGHT: START_HEIGHT})


def create_natural(name, i, action=natural_action, **kwargs):
    """
    Create a natural agent.
    """
    return acts.Agent(name + str(i), action=action,
                      attrs={HEIGHT: gauss(START_HEIGHT, DEF_SIGMA),
                             PARENT_HEIGHT: START_HEIGHT})


def avg_height(group):
    """
    The average height of the active members of a group.
    """
    heights = [group[nm][HEIGHT] for nm in group if group[nm].is_active()]
    if not heights:
        return 0
    return sum(heights) / len(heights)


height_grps = {
    GENENG: {
        mdl.MBR_CREATOR: create_geneng,
        mdl.MBR_ACTION: geneng_action,
        mdl.NUM_MBRS: DEF_NUM_GENENG,
        mdl.NUM_MBRS_PROP: "num_geneng",
        mdl.COLOR: acts.BLUE,
    },
    NATURAL: {
        mdl.MBR_CREATOR: create_natural,
        mdl.MBR_ACTION: natural_action,
        mdl.NUM_MBRS: DEF_NUM_NATURAL,
        mdl.NUM_MBRS_PROP: "num_natural",
        mdl.COLOR: acts.RED,
    },
}


class Height(mdl.Model):
    """
    We chart the average height of each group each generation.
    """

    def __init__(self, model_nm=MODEL_NAME, serial_obj=None, **kwargs):
        self.runt_height = 0  # no floor until we have measured a generation
        if serial_obj is not None:
            from APIServer import model_singleton
            model_singleton.instance = self
            self.num_switches = 0
            self.agents = {}
            self.create_from_serial_obj(serial_obj)
        else:
            super().__init__(model_nm, random_placing=False, **kwargs)

    def handle_props(self, props, model_dir=None):
        """
        This model isn't spatial, but the env is a grid all the agents
        must fit in, so size it to the population.
        """
        super().handle_props(props, model_dir=model_dir)
        num_agents = (self.get_prop("num_geneng", DEF_NUM_GENENG)
                      + self.get_prop("num_natural", DEF_NUM_NATURAL))
        side = max(self.height, isqrt(num_agents) + 1)
        self.height = self.width = side

    def create_groups(self):
        """
        The web front end looks for a group's colour in its attrs.
        """
        grps = super().create_groups()
        for grp in grps:
            grp.attrs[mdl.COLOR] = grp.get_color()
        return grps

    def record_heights(self):
        """
        Record each group's average height, and reset the runt height.
        """
        for grp_nm in self.env.members:
            self.env.pop_hist.record_pop(grp_nm,
                                         avg_height(self.env.members[grp_nm]))
        runt_pct = self.get_prop("runt_pct", DEF_RUNT_PCT)
        self.runt_height = runt_pct * self.env.pop_hist[GENENG][-1]

    def create_pop_hist(self):
        """
        Chart average heights, not the (constant) group sizes.
        """
        self.env.pop_hist = env.PopHist(colors={})
        self.record_heights()
        self.runt_height = 0  # as in the original: no floor at first

    def update_pop_hist(self):
        self.env.pop_hist.add_period()
        self.record_heights()

    def rpt_census(self, num_acts, moves):
        """
        Report the average height of each group.
        """
        rpt = "Height report:\n"
        for grp_nm in self.env.members:
            rpt += (f"  {grp_nm}: average height "
                    f"{avg_height(self.env.members[grp_nm]):.4f}\n")
        return rpt

    def to_json(self):
        """
        Add the runt height, and make the whole rep plain JSON
        (the base rep holds PropArgs and Agent objects).
        """
        jrep = super().to_json()
        jrep["runt_height"] = self.runt_height
        return json.loads(json.dumps(jrep, cls=acts.AgentEncoder))

    def from_json(self, jrep):
        super().from_json(jrep)
        self.runt_height = jrep["runt_height"]


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Height(serial_obj=serial_obj)
    return Height(MODEL_NAME,
                  grp_struct=height_grps,
                  props=props,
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
