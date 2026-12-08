"""
This is the test suite for wolfram.py.
"""

from unittest import TestCase

import models.wolfram as wolf
from models.wolfram import B, W, BLACK, WHITE

TEST_WIDTH = 11

RULE30_ROWS = [
    ".....#.....",
    "....###....",
    "...##..#...",
    "..##.####..",
    ".##..#...#.",
    "##.####.###",
]

RULE90_ROWS = [
    ".....#.....",
    "....#.#....",
    "...#...#...",
    "..#.#.#.#..",
    ".#.......#.",
    "#.#.....#.#",
]


def props_for(rule, width=TEST_WIDTH):
    return {"grid_width": {"val": width, "atype": "INT"},
            "rule_number": {"val": rule, "atype": "INT"}}


def as_str(row):
    return "".join("#" if c == B else "." for c in row)


class WolframTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}

    def run_rule(self, rule, periods):
        model = wolf.create_model(props=props_for(rule),
                                  create_for_test=True)
        model.runN(periods)
        return model

    def test_get_rule(self):
        rule30 = {"(1, 1, 1)": 0,
                  "(1, 1, 0)": 0,
                  "(1, 0, 1)": 0,
                  "(1, 0, 0)": 1,
                  "(0, 1, 1)": 1,
                  "(0, 1, 0)": 1,
                  "(0, 0, 1)": 1,
                  "(0, 0, 0)": 0}
        self.assertEqual(wolf.get_rule(30), rule30)

    def test_next_color(self):
        rule_dict = wolf.get_rule(30)
        self.assertEqual(wolf.next_color(rule_dict, B, B, B), W)
        self.assertEqual(wolf.next_color(rule_dict, B, W, W), B)
        self.assertEqual(wolf.next_color(rule_dict, W, B, B), B)
        self.assertEqual(wolf.next_color(rule_dict, W, W, W), W)

    def test_grid_size(self):
        model = self.run_rule(30, 0)
        self.assertEqual(model.env.width, TEST_WIDTH)
        self.assertEqual(model.env.height, (TEST_WIDTH + 1) // 2)

    def test_first_row(self):
        model = self.run_rule(30, 0)
        self.assertEqual(as_str(model.row_colors(0)), RULE30_ROWS[0])
        # the first row is at the top of the grid:
        top = model.env.height - 1
        self.assertEqual(model.env.get_agent_at(TEST_WIDTH // 2, top)
                         .group_name(), BLACK)
        self.assertTrue(model.env.is_empty(0, top - 1))

    def test_rule30(self):
        model = self.run_rule(30, len(RULE30_ROWS) - 1)
        for gen, row in enumerate(RULE30_ROWS):
            self.assertEqual(as_str(model.row_colors(gen)), row)

    def test_rule90(self):
        model = self.run_rule(90, len(RULE90_ROWS) - 1)
        for gen, row in enumerate(RULE90_ROWS):
            self.assertEqual(as_str(model.row_colors(gen)), row)

    def test_stops_at_bottom(self):
        model = self.run_rule(30, 20)
        self.assertEqual(len(model.env.members[BLACK])
                         + len(model.env.members[WHITE]),
                         model.env.width * model.env.height)

    def test_pop_hist(self):
        model = self.run_rule(30, 3)
        self.assertEqual(model.env.pop_hist.pops[BLACK], [1, 4, 7, 13])

    def test_main(self):
        self.assertEqual(0, wolf.main())
