"""
A virus spreads through a population of people wandering about a town.

After the NetLogo Virus model:
Wilensky, U. (1998). NetLogo Virus model.
http://ccl.northwestern.edu/netlogo/models/Virus.
Center for Connected Learning and Computer-Based Modeling,
Northwestern University, Evanston, IL.

Everyone is in one of three groups:
    Healthy: has never had the virus, or has lost their immunity,
        and so can catch it;
    Sick: has the virus and can pass it on;
    Immune: has recovered, and cannot catch it for a while.

Each period:
    1. Everyone takes one random step to a neighbouring cell, if it is
       empty. The grid wraps around at its edges (it is a torus).
    2. A healthy person next to sick people (in any of the 8 cells
       around them) may catch the virus: each sick neighbour passes it
       on with chance `infectiousness`, so the more sick neighbours,
       the likelier it is.
    3. A sick person who has been sick for `duration` periods either
       recovers and becomes immune (with chance `chance_recover`) or
       dies.
    4. An immune person loses their immunity after `immunity_duration`
       periods and becomes healthy (that is, able to catch it) again.
       An `immunity_duration` of 0 means immunity lasts for ever.
    5. If `births` is on, a healthy baby is born somewhere in town for
       each person who died, so the population stays the same size.

Everyone's new state is worked out from where things stood at the start
of the period, so someone who catches the virus this period cannot pass
it on until the next.
With the default settings the number of sick people rises to a peak
and falls away again: the classic epidemic curve. Since immunity
wears off, later waves follow.
"""
import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "virus"

HEALTHY = "Healthy"
SICK = "Sick"
IMMUNE = "Immune"

# the names of the things a user can set (see props/virus.props.json),
# with their defaults:
NUM_PEOPLE = "num_people"
NUM_INFECTED = "num_infected"
INFECTIOUSNESS = "infectiousness"
DURATION = "duration"
CHANCE_RECOVER = "chance_recover"
IMMUNITY_DURATION = "immunity_duration"
BIRTHS = "births"

DEF_NUM_PEOPLE = 300
DEF_NUM_INFECTED = 10
DEF_INFECTIOUSNESS = 0.3
DEF_DURATION = 20
DEF_CHANCE_RECOVER = 0.75
DEF_IMMUNITY_DURATION = 50
DEF_BIRTHS = True

# People may fill at most this share of the grid, so they can move:
MAX_CROWDING = 0.5

# how long a person has been sick, or immune:
SICK_TIME = "sick_time"
IMMUNE_TIME = "immune_time"

# what happens to a sick person this period:
STAYS_SICK = "stays sick"
RECOVERS = "recovers"
DIES = "dies"

NEIGHBOR_OFFSETS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)]


def create_person(name, i, action=None, **kwargs):
    """
    Create a person. Names are unique because each group numbers
    its own members, and the group's name starts the person's name.
    """
    return acts.Agent(f"{name}{i}", action=action,
                      attrs={SICK_TIME: 0, IMMUNE_TIME: 0})


def wrap(pos, width, height):
    return (pos[0] % width, pos[1] % height)


def random_step(pos, width, height, choice=random.choice):
    """
    Where a person at `pos` would like to step next.
    """
    (dx, dy) = choice(NEIGHBOR_OFFSETS)
    return wrap((pos[0] + dx, pos[1] + dy), width, height)


def sick_neighbor_counts(sick_positions, width, height):
    """
    For every cell next to a sick person, count its sick neighbours.
    """
    counts = {}
    for (x, y) in sick_positions:
        for (dx, dy) in NEIGHBOR_OFFSETS:
            nbr = wrap((x + dx, y + dy), width, height)
            counts[nbr] = counts.get(nbr, 0) + 1
    return counts


def catches(num_sick_nbrs, infectiousness, rand=random.random):
    """
    Does a healthy person with `num_sick_nbrs` sick neighbours catch the
    virus? Each neighbour passes it on with chance `infectiousness`.
    """
    if num_sick_nbrs <= 0:
        return False
    escape = (1.0 - infectiousness) ** num_sick_nbrs
    return rand() < 1.0 - escape


def illness_outcome(sick_time, duration, chance_recover,
                    rand=random.random):
    """
    `sick_time` is how long the person has now been sick.
    """
    if sick_time < duration:
        return STAYS_SICK
    if rand() < chance_recover:
        return RECOVERS
    return DIES


def immunity_lost(immune_time, immunity_duration):
    """
    `immune_time` is how long the person has now been immune.
    An `immunity_duration` of 0 means immunity is for ever.
    """
    return 0 < immunity_duration <= immune_time


def get_params():
    """
    The rules' settings, from the props.
    """
    return {
        INFECTIOUSNESS: float(acts.get_prop(INFECTIOUSNESS,
                                            DEF_INFECTIOUSNESS)),
        DURATION: int(acts.get_prop(DURATION, DEF_DURATION)),
        CHANCE_RECOVER: float(acts.get_prop(CHANCE_RECOVER,
                                            DEF_CHANCE_RECOVER)),
        IMMUNITY_DURATION: int(acts.get_prop(IMMUNITY_DURATION,
                                             DEF_IMMUNITY_DURATION)),
        BIRTHS: bool(acts.get_prop(BIRTHS, DEF_BIRTHS)),
    }


def people(env, grp_nm):
    """
    A list (so we can change the group while going through it)
    of the living members of a group.
    """
    grp = env.members[grp_nm]
    return [grp[nm] for nm in grp if grp[nm].is_active()]


def move_everyone(env):
    for grp_nm in (HEALTHY, SICK, IMMUNE):
        for person in people(env, grp_nm):
            new_pos = random_step(person.get_pos(), env.width, env.height)
            if env.is_empty(*new_pos):
                env.place_member(person, xy=new_pos)


def new_infections(env, infectiousness):
    sick_positions = [tuple(p.get_pos()) for p in people(env, SICK)]
    counts = sick_neighbor_counts(sick_positions, env.width, env.height)
    return [person for person in people(env, HEALTHY)
            if catches(counts.get(tuple(person.get_pos()), 0),
                       infectiousness)]


def progress_illness(env, params):
    """
    Return (who recovers, who dies) among the sick.
    """
    recovered = []
    dead = []
    for person in people(env, SICK):
        person[SICK_TIME] += 1
        outcome = illness_outcome(person[SICK_TIME], params[DURATION],
                                  params[CHANCE_RECOVER])
        if outcome == RECOVERS:
            recovered.append(person)
        elif outcome == DIES:
            dead.append(person)
    return recovered, dead


def progress_immunity(env, immunity_duration):
    """
    Return who loses their immunity.
    """
    lost = []
    for person in people(env, IMMUNE):
        person[IMMUNE_TIME] += 1
        if immunity_lost(person[IMMUNE_TIME], immunity_duration):
            lost.append(person)
    return lost


def change_group(env, person, from_grp, to_grp):
    agt.split(env.members[from_grp], person)
    agt.join(env.members[to_grp], person)
    person[SICK_TIME] = 0
    person[IMMUNE_TIME] = 0


def kill_person(env, person):
    """
    Take a dead person off the grid, out of their group and out of
    the model's registry.
    """
    agt.split(env.members[SICK], person)
    person.die()
    acts.get_model().agents.pop(person.name, None)


def add_baby(env):
    healthy = env.members[HEALTHY]
    baby = create_person(HEALTHY, healthy.num_mbrs_ever)
    healthy.num_mbrs_ever += 1
    agt.join(healthy, baby)
    env.place_member(baby)


def virus_action(env, **kwargs):
    """
    Run one period of the epidemic: see the module docstring.
    """
    params = get_params()
    move_everyone(env)
    infected = new_infections(env, params[INFECTIOUSNESS])
    recovered, dead = progress_illness(env, params)
    lost = progress_immunity(env, params[IMMUNITY_DURATION])
    for person in infected:
        change_group(env, person, HEALTHY, SICK)
    for person in recovered:
        change_group(env, person, SICK, IMMUNE)
    for person in lost:
        change_group(env, person, IMMUNE, HEALTHY)
    for person in dead:
        kill_person(env, person)
        if params[BIRTHS]:
            add_baby(env)
    return acts.DONT_MOVE


virus_grps = {
    HEALTHY: {
        mdl.MBR_CREATOR: create_person,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: DEF_NUM_PEOPLE - DEF_NUM_INFECTED,
        mdl.COLOR: acts.GREEN,
    },
    SICK: {
        mdl.MBR_CREATOR: create_person,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: DEF_NUM_INFECTED,
        mdl.COLOR: acts.RED,
    },
    IMMUNE: {
        mdl.MBR_CREATOR: create_person,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GRAY,
    },
}


def starting_numbers(num_people, num_infected, width, height):
    """
    Return (healthy, sick) at the start, keeping the grid no more than
    MAX_CROWDING full and the sick no more than everyone.
    """
    num_people = max(0, min(int(num_people),
                            int(width * height * MAX_CROWDING)))
    num_infected = max(0, min(int(num_infected), num_people))
    return num_people - num_infected, num_infected


class Virus(mdl.Model):
    """
    An epidemic: all of the rules are in the env's action.
    """
    def create_groups(self):
        """
        The number of healthy people depends on two props,
        so we work out the group sizes here.
        """
        (healthy, sick) = starting_numbers(
            self.get_prop(NUM_PEOPLE, DEF_NUM_PEOPLE),
            self.get_prop(NUM_INFECTED, DEF_NUM_INFECTED),
            self.width, self.height)
        self.grp_struct = {nm: dict(grp) for nm, grp in virus_grps.items()}
        self.grp_struct[HEALTHY][mdl.NUM_MBRS] = healthy
        self.grp_struct[SICK][mdl.NUM_MBRS] = sick
        return super().create_groups()

    def create_env(self, env_action=None, random_placing=True):
        return super().create_env(env_action=virus_action,
                                  random_placing=True)


def create_model(serial_obj=None, props=None, create_for_test=False):
    """
    This is for the sake of the API server:
    """
    return Virus(MODEL_NAME, grp_struct=virus_grps,
                 props=props, create_for_test=create_for_test)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
