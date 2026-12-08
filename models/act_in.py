"""
An activation-inhibition model: how patterns like the spots and stripes
on animal fur can form in a closed system.

The grid is full of cells, each either active (colored) or inactive.
Each period, every cell adds up the active cells near it
(within `nearby_cells`), which push it to become active, and the active
cells farther away (out to `farther_cells`), which push it to become
inactive (the grid wraps around at its edges):
    value = activation_strength * near + inhibition_strength * far + bias
A cell with a positive value becomes active, one with a negative value
inactive, and one with a value of exactly 0 stays as it is.
All cells update at once.
"""
import random

import lib.actions as acts
import lib.agent as agt
import lib.model as mdl

MODEL_NAME = "act_in"

ACTIVE = "Active"
INACTIVE = "Inactive"

PCT_ACTIVE = "pct_active"
NEARBY_CELLS = "nearby_cells"
FARTHER_CELLS = "farther_cells"
ACT_STRENGTH = "activation_strengh"
IN_STRENGTH = "inhibition_strengh"
BIAS = "bias"

DEF_PCT_ACTIVE = 50
DEF_NEARBY_CELLS = 3
DEF_FARTHER_CELLS = 6
DEF_ACT_STRENGTH = 1
DEF_IN_STRENGTH = -0.4
DEF_BIAS = 0


def create_cell(name, i, action=None, **kwargs):
    return acts.Agent(f"cell{i}", action=action, **kwargs)


def active_grid(env):
    """
    Return a height x width list of lists: 1 where a cell is active.
    """
    grid = [[0] * env.width for _ in range(env.height)]
    active = env.members[ACTIVE]
    for nm in active:
        (x, y) = active[nm].get_pos()
        grid[y][x] = 1
    return grid


def summed_area(grid, pad):
    """
    The grid wraps around (it is a torus), so first pad it on every side
    with `pad` cells copied from the opposite edge.
    Then sums[y][x] holds the number of active cells in
    padded[0:y][0:x], so we can count the active cells in any square in
    O(1).
    """
    height = len(grid)
    width = len(grid[0])
    sums = [[0] * (width + 2 * pad + 1) for _ in range(height + 2 * pad + 1)]
    for y in range(height + 2 * pad):
        row = grid[(y - pad) % height]
        row_sum = 0
        for x in range(width + 2 * pad):
            row_sum += row[(x - pad) % width]
            sums[y + 1][x + 1] = sums[y][x + 1] + row_sum
    return sums


def count_in_square(sums, x, y, radius, pad):
    """
    How many active cells are within `radius` (<= `pad`) of (x, y)?
    """
    (x1, y1) = (x + pad - radius, y + pad - radius)
    (x2, y2) = (x + pad + radius + 1, y + pad + radius + 1)
    return sums[y2][x2] - sums[y1][x2] - sums[y2][x1] + sums[y1][x1]


def act_val(act_power, in_power, params=None):
    """
    Combine the activating and inhibiting influences on a cell.
    """
    if params is None:
        params = {ACT_STRENGTH: DEF_ACT_STRENGTH,
                  IN_STRENGTH: DEF_IN_STRENGTH,
                  BIAS: DEF_BIAS}
    return (act_power * params[ACT_STRENGTH]
            + in_power * params[IN_STRENGTH]
            + params[BIAS])


def new_state(cell, sums, params):
    """
    Work out which group a cell should be in next period.
    """
    (x, y) = cell.get_pos()
    pad = params[FARTHER_CELLS]
    near = count_in_square(sums, x, y, params[NEARBY_CELLS], pad)
    far = count_in_square(sums, x, y, pad, pad) - near
    val = act_val(near, far, params)
    if val > 0:
        return ACTIVE
    elif val < 0:
        return INACTIVE
    return cell.group_name()


def act_in_action(env, **kwargs):
    """
    Update every cell at once from a snapshot of the grid.
    """
    params = acts.get_model().params
    sums = summed_area(active_grid(env), params[FARTHER_CELLS])
    for grp_nm in (ACTIVE, INACTIVE):
        grp = env.members[grp_nm]
        for nm in grp:
            new_grp = new_state(grp[nm], sums, params)
            if new_grp != grp_nm:
                acts.add_switch(grp[nm], old_group=grp_nm, new_group=new_grp)
    return acts.DONT_MOVE


act_in_grps = {
    INACTIVE: {
        mdl.MBR_CREATOR: create_cell,
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.TAN,
    },
    ACTIVE: {
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLACK,
    },
}


class ActIn(mdl.Model):
    """
    Activation-inhibition model.
    """
    def handle_props(self, props):
        super().handle_props(props)
        # neighborhoods can't be wider than the grid, and the outer one
        # must be bigger than the inner one:
        max_hood = max((min(self.height, self.width) - 1) // 2, 2)
        far = min(self.get_prop(FARTHER_CELLS, DEF_FARTHER_CELLS), max_hood)
        far = max(far, 2)
        near = min(self.get_prop(NEARBY_CELLS, DEF_NEARBY_CELLS), far - 1)
        self.params = {
            NEARBY_CELLS: near,
            FARTHER_CELLS: far,
            ACT_STRENGTH: self.get_prop(ACT_STRENGTH, DEF_ACT_STRENGTH),
            IN_STRENGTH: self.get_prop(IN_STRENGTH, DEF_IN_STRENGTH),
            BIAS: self.get_prop(BIAS, DEF_BIAS),
        }
        # every cell starts out inactive; we activate some of them below:
        self.grp_struct[INACTIVE][mdl.NUM_MBRS] = self.height * self.width

    def create_env(self, env_action=None, random_placing=True):
        """
        Fill the grid, randomly activate some cells,
        and then start the population history.
        """
        super().create_env(env_action=act_in_action, random_placing=False)
        pct_active = self.get_prop(PCT_ACTIVE, DEF_PCT_ACTIVE)
        for nm in list(self.env.members[INACTIVE]):
            if random.random() * 100 < pct_active:
                agt.switch(nm, INACTIVE, ACTIVE)
        self.create_pop_hist()
        return self.env


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return ActIn(serial_obj=serial_obj)
    else:
        return ActIn(MODEL_NAME,
                     grp_struct=act_in_grps,
                     props=props,
                     create_for_test=create_for_test,
                     exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
