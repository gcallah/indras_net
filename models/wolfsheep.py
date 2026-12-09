"""
Predator and prey: wolves hunt sheep in a meadow.

Sheep live out a natural lifespan and bear a lamb every so often, but
only when they have room to graze, so the meadow holds only so many.
Wolves run on energy: they burn one unit each period, gain some from
every sheep they eat, starve when it runs out, and only breed when they
are well fed.
When sheep are plentiful the wolves thrive; as the wolves thin the
flock they begin to starve, and the sheep recover: the populations cycle.
"""
import lib.actions as acts
import lib.model as mdl

MODEL_NAME = "wolfsheep"
TIME_TO_REPRO = "time_to_repr"
WOLF_GRP_NM = "wolf"
SHEEP_GRP_NM = "sheep"

# Defaults for the things a user can set (see props/wolfsheep.props.json):
WOLF_TIME_TO_REPRO = 8
SHEEP_TIME_TO_REPRO = 6
PREY_DIST = 1

# Fixed parts of the model:
SHEEP_LIFESPAN = 25
WOLF_START_ENERGY = 12
WOLF_MAX_ENERGY = 24
ENERGY_PER_SHEEP = 3
WOLF_FED = 10          # a wolf needs this much energy to breed
BIRTH_COST = 6         # energy a wolf spends on a cub
# A sheep grazes GRAZE_SIZE cells around it, and only raises a lamb
# if no more than GRAZE_LIMIT other animals share its grazing:
GRAZE_SIZE = 2
GRAZE_LIMIT = 1


def repro_period(agent):
    if agent.prim_group_nm() == WOLF_GRP_NM:
        return acts.get_prop("repr_wolves", WOLF_TIME_TO_REPRO)
    return acts.get_prop("repr_sheep", SHEEP_TIME_TO_REPRO)


def reproduce(agent, reproduction_period, **kwargs):
    """
    Count down to the next birth; at zero, put a baby in the womb
    (it is born at the end of the period) and start counting again.
    """
    ttr = agent.get_attr(TIME_TO_REPRO)
    if ttr is None:
        ttr = reproduction_period
    ttr -= 1
    born = ttr <= 0
    if born:
        acts.get_model().add_child(agent.prim_group_nm())
        ttr = reproduction_period
    agent.set_attr(TIME_TO_REPRO, ttr)
    return born


def is_sheep(agent):
    return agent.prim_group_nm() == SHEEP_GRP_NM and agent.is_active()


def eat_sheep(agent, **kwargs):
    """
    Eat one sheep within reach, if there is one.
    """
    prey = acts.get_neighbor(agent, pred=is_sheep,
                             size=acts.get_prop("prey_dist", PREY_DIST))
    if prey is not None:
        if acts.DEBUG.debug:
            print(f"{agent} is eating {prey}")
        agent.duration = min(agent.duration + ENERGY_PER_SHEEP,
                             WOLF_MAX_ENERGY)
        prey.die()
    return prey


def sheep_action(agent, **kwargs):
    """
    This is what a sheep does every period.
    (The engine takes a period off its life before it acts.)
    """
    crowd = acts.get_num_of_neighbors(agent, exclude_self=True,
                                      size=GRAZE_SIZE)
    if crowd <= GRAZE_LIMIT:
        reproduce(agent, repro_period(agent))
    return acts.MOVE


def wolf_action(agent, **kwargs):
    """
    This is what a wolf does every period.
    Its duration is its energy: the engine takes one unit before it acts.
    """
    eat_sheep(agent)
    if agent.duration >= WOLF_FED:
        if reproduce(agent, repro_period(agent)):
            agent.duration -= BIRTH_COST
    return acts.MOVE


def create_sheep(name, i, action=sheep_action, **kwargs):
    """
    Create a new sheep.
    """
    return acts.create_agent(name, i, action=action,
                             duration=SHEEP_LIFESPAN, **kwargs)


def create_wolf(name, i, action=wolf_action, **kwargs):
    """
    Create a new wolf.
    """
    return acts.create_agent(name, i, action=action,
                             duration=WOLF_START_ENERGY, **kwargs)


wolfsheep_grps = {
    SHEEP_GRP_NM: {
        mdl.MBR_CREATOR: create_sheep,
        mdl.MBR_ACTION: sheep_action,
        mdl.NUM_MBRS_PROP: "num_sheep",
        mdl.COLOR: acts.GRAY,
    },
    WOLF_GRP_NM: {
        mdl.MBR_CREATOR: create_wolf,
        mdl.MBR_ACTION: wolf_action,
        mdl.NUM_MBRS_PROP: "num_wolves",
        mdl.COLOR: acts.TAN,
    },
}


class WolfSheep(mdl.Model):
    """
    Wolves and sheep: the rules are all in the agents' actions.
    """


def create_model(serial_obj=None, props=None, create_for_test=False):
    """
    This is for the sake of the API server:
    """
    return WolfSheep(MODEL_NAME, grp_struct=wolfsheep_grps,
                     props=props, create_for_test=create_for_test)


def main():
    model = create_model()
    model.run()

    return 0


if __name__ == "__main__":
    main()
