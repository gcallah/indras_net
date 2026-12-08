"""
Wolfram's elementary (one-dimensional) cellular automata.

A row of cells, each black or white, starts with a single black cell in
the centre. Each period a new row is computed from the one before: a
cell's colour depends on its own colour and its two neighbours' in the
row above, according to one of the 256 rules Wolfram numbered 0 - 255
(rule 30 and rule 90 are the famous ones). The rows are stacked from the
top of the grid down, so the grid shows the whole history and the
familiar triangle pattern grows down the grid over time. Cells beyond
the edges of the grid count as white.
"""

import copy
import json

import lib.actions as acts
import lib.model as mdl

MODEL_NAME = "wolfram"
DEF_RULE = 30
DEF_WIDTH = 60

WHITE = "White"
BLACK = "Black"

# Colour codes:
W = 0
B = 1

GRP_NAMES = {W: WHITE, B: BLACK}

# env attributes, kept on the env so they survive serialization:
RULE_NUM = "rule_num"
LAST_ROW = "last_row"
GENERATION = "generation"


def get_rule(rule_num):
    """
    Takes in an int for the rule_num and returns the corresponding rule
    dictionary, mapping the string form of each (left, middle, right)
    trio of colours to the colour of the cell below its middle.
    (v2 read these from a file of all 256 rules; they are just the
    bits of the rule number.)
    """
    rule_dict = {}
    for trio in range(7, -1, -1):
        left, middle, right = (trio >> 2) & 1, (trio >> 1) & 1, trio & 1
        rule_dict[str((left, middle, right))] = (rule_num >> trio) & 1
    return rule_dict


def next_color(rule_dict, left, middle, right):
    """
    Takes in a trio of colors and returns the color that the agent in
    the next row should be, based on the rule.
    """
    return rule_dict[str((left, middle, right))]


def next_row(rule_dict, row):
    """
    Compute the next row of colours from `row`.
    Cells beyond either edge count as white.
    """
    padded = [W] + list(row) + [W]
    return [next_color(rule_dict, padded[x - 1], padded[x], padded[x + 1])
            for x in range(1, len(padded) - 1)]


def agent_nm_from_xy(x, y):
    """
    The name of the cell at (x, y).
    """
    return "(%d,%d)" % (x, y)


def create_wolf_cell(x, y):
    """
    Create an agent with the passed x, y value as its name.
    """
    return acts.Agent(agent_nm_from_xy(x, y))


def wolfram_action(wolf_env, **kwargs):
    """
    The action that will be taken every period: add the next row.
    """
    acts.get_model().add_generation()
    return acts.DONT_MOVE


wolfram_grps = {
    WHITE: {
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.WHITE,
    },
    BLACK: {
        mdl.NUM_MBRS: 0,
        mdl.COLOR: acts.BLACK,
    },
}


class Wolfram(mdl.Model):
    """
    An elementary cellular automaton. The grid is as tall as the number
    of generations it can show: the top row is generation 0.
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
            self.rule_num = self.get_prop("rule_number", DEF_RULE)
            first_row = [W] * self.width
            first_row[self.width // 2] = B
            self.env.set_attr(RULE_NUM, self.rule_num)
            self.env.set_attr(GENERATION, -1)
            self.add_row(first_row)
            # record the first row's population, now that it exists:
            self.create_pop_hist()
            self.user.tell(f"Running rule {self.rule_num}.")

    def to_json(self):
        """
        As the base model's, but encoded down to plain JSON types (props,
        groups and agents included), so `json.dumps()` works on it as is.
        """
        return json.loads(json.dumps(super().to_json(),
                                     cls=acts.AgentEncoder))

    def handle_props(self, props, model_dir=None):
        """
        The width is a prop; as in v2, the height is half of it (rounded
        up), which is how many generations it takes the pattern from a
        single centre cell to reach the edges.
        """
        super().handle_props(props, model_dir=model_dir)
        self.width = self.props.get("grid_width", DEF_WIDTH)
        self.height = (self.width // 2) + (self.width % 2)

    def row_y(self, generation):
        """
        Generation 0 is the top row (y = 0 is at the bottom).
        """
        return self.env.height - 1 - generation

    def add_row(self, row):
        """
        Add a row of cells for the next generation below the last one.
        """
        generation = self.env.get_attr(GENERATION) + 1
        y = self.row_y(generation)
        for x, color in enumerate(row):
            cell = create_wolf_cell(x, y)
            acts.join(self.env.members[GRP_NAMES[color]], cell)
            self.env.place_member(cell, xy=(x, y))
        self.env.set_attr(GENERATION, generation)
        self.env.set_attr(LAST_ROW, list(row))

    def add_generation(self):
        """
        Compute the next row from the last one, if there is room left.
        Return True if we added a row.
        """
        if self.row_y(self.env.get_attr(GENERATION) + 1) < 0:
            self.user.tell("The pattern has reached the bottom of the grid:"
                           + " no more rows to add.")
            return False
        rule_dict = get_rule(self.env.get_attr(RULE_NUM))
        self.add_row(next_row(rule_dict, self.env.get_attr(LAST_ROW)))
        return True

    def row_colors(self, generation):
        """
        The colours of the cells in the row for `generation`.
        """
        y = self.row_y(generation)
        return [B if self.env.get_agent_at(x, y).group_name() == BLACK
                else W for x in range(self.env.width)]


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return Wolfram(serial_obj=serial_obj)
    return Wolfram(MODEL_NAME,
                   grp_struct=copy.deepcopy(wolfram_grps),
                   props=props,
                   env_action=wolfram_action,
                   random_placing=False,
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
