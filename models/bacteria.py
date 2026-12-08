"""
A model of bacterial chemotaxis.

Bacteria swim through a medium holding nutrients and toxins.
Each bacterium senses the strength of the nutrient and toxin fields
where it is (an inverse-square law over every nutrient and toxin)
and compares that with what it sensed last period.
If things got worse, or the toxin level is past a threshold, it
"tumbles": it picks a new heading. Otherwise it keeps "running" in the
same direction. Nutrients and toxins drift about at random.
"""

import math
import sys
from random import randint

import lib.actions as acts
import lib.model as mdl

MODEL_NAME = "bacteria"

BACTERIA = "Bacteria"
NUTRIENTS = "Nutrients"
TOXINS = "Toxins"

DEF_NUM_BACT = 1
DEF_NUM_TOXINS = 1
DEF_NUM_NUTRIENTS = 1
DEF_THRESHOLD = -0.2
DEF_TOXIN_MOVE = 1
DEF_BACTERIUM_MOVE = 3
DEF_NUTRIENT_MOVE = 2

MAX_MOVE = "max_move"
ANGLE = "angle"
PREV_TOXICITY = "prev_toxicity"
PREV_NUTRICITY = "prev_nutricity"

FULL_CIRCLE = 360
MIN_TUMBLE = 45
MAX_TUMBLE = 315


def calc_strength(group_nm, agent):
    """
    Calculate the strength of the field produced by the members of
    group `group_nm` at `agent`'s position, using an inverse square law.
    """
    strength = 0
    for source in acts.get_group(group_nm).members.values():
        dist = acts.get_distance(source, agent)
        if dist != 0:
            strength += 1 / (dist ** 2)
        else:
            strength += sys.maxsize
    return strength


def calc_toxin(agent):
    """
    The toxin level at agent's position: a negative number.
    """
    return -calc_strength(TOXINS, agent)


def calc_nutrient(agent):
    """
    The nutrient level at agent's position: a positive number.
    """
    return calc_strength(NUTRIENTS, agent)


def tumble(agent):
    """
    Pick a new heading: turn by between 45 and 315 degrees.
    """
    agent[ANGLE] = (agent[ANGLE] + randint(MIN_TUMBLE, MAX_TUMBLE)) \
        % FULL_CIRCLE
    return agent[ANGLE]


def should_tumble(toxin_level, nutrient_level, prev_tox, prev_nutr,
                  threshold):
    """
    A bacterium tumbles if its surroundings got worse since last period
    (less nutrient plus less toxin, taken together) or if the toxin level
    is at or past the threshold.
    On its first period it has nothing to compare with, so it only
    checks the threshold.
    """
    if threshold >= toxin_level:
        return True
    if prev_tox is None or prev_nutr is None:
        return False
    change = (toxin_level - prev_tox) + (nutrient_level - prev_nutr)
    return change < 0


def move_along(agent, angle, dist):
    """
    Move `agent` up to `dist` cells along heading `angle`, staying on the
    grid. If the target cell is taken, try shorter steps.
    Returns True if the agent moved.
    """
    env = acts.get_even()
    (x, y) = agent.get_pos()
    for step in range(int(dist), 0, -1):
        new_x = round(x + math.cos(math.radians(angle)) * step)
        new_y = round(y + math.sin(math.radians(angle)) * step)
        new_x = min(max(new_x, 0), env.width - 1)
        new_y = min(max(new_y, 0), env.height - 1)
        if (new_x, new_y) == (x, y):
            continue
        if env.is_empty(new_x, new_y):
            env.place_member(agent, xy=(new_x, new_y))
            return True
    return False


def bacterium_action(agent, **kwargs):
    """
    Sense the environment, compare with last period, tumble if worse,
    then swim along the current heading.
    """
    toxin_level = calc_toxin(agent)
    nutrient_level = calc_nutrient(agent)
    if should_tumble(toxin_level, nutrient_level, agent[PREV_TOXICITY],
                     agent[PREV_NUTRICITY],
                     acts.get_prop("threshold", DEF_THRESHOLD)):
        tumble(agent)
    agent[PREV_TOXICITY] = toxin_level
    agent[PREV_NUTRICITY] = nutrient_level
    move_along(agent, agent[ANGLE], agent[MAX_MOVE])
    return acts.DONT_MOVE  # we did our own moving


def drift(agent, max_move):
    """
    Move `agent` to a random empty cell within `max_move` of where it is,
    staying on the grid. Returns True if the agent moved.
    """
    env = acts.get_even()
    (x, y) = agent.get_pos()
    new_x = min(max(x + randint(-max_move, max_move), 0), env.width - 1)
    new_y = min(max(y + randint(-max_move, max_move), 0), env.height - 1)
    if (new_x, new_y) != (x, y) and env.is_empty(new_x, new_y):
        env.place_member(agent, xy=(new_x, new_y))
        return True
    return False


def drift_action(agent, **kwargs):
    """
    Nutrients and toxins just drift randomly within their max_move.
    """
    drift(agent, int(agent[MAX_MOVE]))
    return acts.DONT_MOVE  # we did our own moving


def create_bacterium(name, i, action=bacterium_action, **kwargs):
    """
    Create a bacterium with a random heading.
    """
    return acts.Agent(name + str(i), action=action,
                      attrs={PREV_TOXICITY: None,
                             PREV_NUTRICITY: None,
                             ANGLE: randint(0, FULL_CIRCLE - 1),
                             MAX_MOVE: acts.get_prop("bacterium_move",
                                                     DEF_BACTERIUM_MOVE)})


def create_toxin(name, i, action=drift_action, **kwargs):
    """
    Create a toxin.
    """
    return acts.Agent(name + str(i), action=action,
                      attrs={MAX_MOVE: acts.get_prop("toxin_move",
                                                     DEF_TOXIN_MOVE)})


def create_nutrient(name, i, action=drift_action, **kwargs):
    """
    Create a nutrient.
    """
    return acts.Agent(name + str(i), action=action,
                      attrs={MAX_MOVE: acts.get_prop("nutrient_move",
                                                     DEF_NUTRIENT_MOVE)})


bacteria_grps = {
    TOXINS: {
        mdl.MBR_CREATOR: create_toxin,
        mdl.MBR_ACTION: drift_action,
        mdl.NUM_MBRS: DEF_NUM_TOXINS,
        mdl.NUM_MBRS_PROP: "num_toxins",
        mdl.COLOR: acts.RED,
    },
    NUTRIENTS: {
        mdl.MBR_CREATOR: create_nutrient,
        mdl.MBR_ACTION: drift_action,
        mdl.NUM_MBRS: DEF_NUM_NUTRIENTS,
        mdl.NUM_MBRS_PROP: "num_nutrients",
        mdl.COLOR: acts.GREEN,
    },
    BACTERIA: {
        mdl.MBR_CREATOR: create_bacterium,
        mdl.MBR_ACTION: bacterium_action,
        mdl.NUM_MBRS: DEF_NUM_BACT,
        mdl.NUM_MBRS_PROP: "num_bacteria",
        mdl.COLOR: acts.BLUE,
    },
}


class Bacteria(mdl.Model):
    """
    The bacteria model: the base Model does all we need,
    except that it cannot be built from a serialized object.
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


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Bacteria(serial_obj=serial_obj)
    return Bacteria(MODEL_NAME,
                    grp_struct=bacteria_grps,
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
