"""
The Bak-Tang-Wiesenfeld sandpile.
Every period a grain of sand is dropped on the center of the grid.
A cell holding four or more grains topples, passing one grain to each
of its four neighbors, which may topple in turn: an avalanche.
Grains that fall off the edge of the grid are lost.
Each cell is in the group for the number of grains it holds (0 to 3).
"""

import lib.actions as acts
import lib.model as mdl

Agent = acts.Agent

MODEL_NAME = "sandpile"
NUM_GRAINS = "# grains"

GRP0 = "0 group"
GRP1 = "1 group"
GRP2 = "2 group"
GRP3 = "3 group"

MAX_GRAINS = 4

# this dict maps number of grains to a group name:
GRP_MAP = {
    0: GRP0,
    1: GRP1,
    2: GRP2,
    3: GRP3,
}


def drop_sand(env, **kwargs):
    """
    Drop a grain of sand on the center cell and let it topple.
    """
    (x, y) = env.get_center()
    add_grain(env, env.get_agent_at(x, y))
    return acts.DONT_MOVE


def add_grain(env, agent):
    """
    Add a grain to `agent`, run the avalanche it causes,
    and then queue a group switch for every cell whose grain count
    has changed group.
    """
    agent[NUM_GRAINS] += 1
    touched = {agent.name: agent}
    unstable = [agent]
    while unstable:
        cell = unstable.pop()
        if cell[NUM_GRAINS] >= MAX_GRAINS:
            topple(env, cell, touched, unstable)
    for cell in touched.values():
        new_grp = GRP_MAP[cell[NUM_GRAINS]]
        if new_grp != cell.group_name():
            acts.add_switch(cell, old_group=cell.group_name(),
                            new_group=new_grp)


def topple(env, cell, touched, unstable):
    """
    Pass four grains from `cell` to its von Neumann neighbors.
    Grains passed off the edge of the grid are lost.
    """
    cell[NUM_GRAINS] -= MAX_GRAINS
    if cell[NUM_GRAINS] >= MAX_GRAINS:
        unstable.append(cell)
    for nbr in von_neumann_nbrs(env, cell):
        nbr[NUM_GRAINS] += 1
        touched[nbr.name] = nbr
        if nbr[NUM_GRAINS] == MAX_GRAINS:
            unstable.append(nbr)


def von_neumann_nbrs(env, cell):
    (x, y) = cell.get_pos()
    nbrs = []
    for (nx, ny) in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        if 0 <= nx < env.width and 0 <= ny < env.height:
            nbrs.append(env.get_agent_at(nx, ny))
    return nbrs


def create_cell(name, i, props=None, action=None, exec_key=0):
    return Agent(MODEL_NAME + str(i),
                 action=action,
                 exec_key=exec_key,
                 attrs={NUM_GRAINS: 0, })


sand_grps = {
    GRP0: {
        mdl.MBR_CREATOR: create_cell,
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLUE,
    },
    GRP1: {
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.GREEN,
    },
    GRP2: {
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.YELLOW,
    },
    GRP3: {
        mdl.MBR_ACTION: None,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.RED,
    },
}


class Sandpile(mdl.Model):
    """
    The Sandpile class: the grid is full of cells, all starting empty.
    """
    def handle_props(self, props):
        super().handle_props(props)
        num_cells = (self.height * self.width)
        self.grp_struct[GRP0][mdl.NUM_MBRS] = num_cells


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Sandpile(serial_obj=serial_obj)
    else:
        return Sandpile(MODEL_NAME,
                        grp_struct=sand_grps,
                        props=props,
                        env_action=drop_sand,
                        random_placing=False,
                        create_for_test=create_for_test,
                        exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
