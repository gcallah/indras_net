"""
This is the test suite for voting.py.
"""

import json
import os
import random
from unittest import TestCase

import models.voting as vt

DEF_DIM = 30


def load_props():
    with open(os.path.join(os.path.dirname(vt.__file__),
                           "props", "voting.props.json")) as f:
        return json.load(f)


def block_votes(blue_cells, width=10, height=10):
    """
    A grid of Red votes with Blue at `blue_cells`.
    """
    return {(x, y): (x, y) in blue_cells
            for x in range(width) for y in range(height)}


class VotingTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(42)
        self.voting = vt.create_model(create_for_test=True)

    def tearDown(self):
        self.voting = None

    def test_majority_rule(self):
        """
        With no options, the 5-of-9 majority wins.
        """
        for blue_nbrs in range(9):
            for is_blue in (True, False):
                total = blue_nbrs + int(is_blue)
                self.assertEqual(vt.new_vote(is_blue, blue_nbrs),
                                 total >= 5)

    def test_tie_keeps_view(self):
        self.assertTrue(vt.new_vote(True, 4))
        self.assertFalse(vt.new_vote(False, 4))

    def test_change_if_tied(self):
        self.assertFalse(vt.new_vote(True, 4, change_if_tied=True))
        self.assertTrue(vt.new_vote(False, 4, change_if_tied=True))
        # not a tie: majority as usual
        self.assertTrue(vt.new_vote(False, 5, change_if_tied=True))
        self.assertFalse(vt.new_vote(True, 3, change_if_tied=True))

    def test_award_close_calls_to_loser(self):
        # 5 Blue of 9 goes Red, 4 Blue of 9 goes Blue:
        self.assertFalse(vt.new_vote(True, 4, award_to_loser=True))
        self.assertFalse(vt.new_vote(False, 5, award_to_loser=True))
        self.assertTrue(vt.new_vote(False, 4, award_to_loser=True))
        self.assertTrue(vt.new_vote(True, 3, award_to_loser=True))
        # clear majorities are untouched:
        self.assertTrue(vt.new_vote(True, 5, award_to_loser=True))
        self.assertFalse(vt.new_vote(False, 3, award_to_loser=True))

    def test_count_blue_nbrs_wraps(self):
        votes = block_votes({(0, 0)})
        counts = vt.count_blue_nbrs(votes, 10, 10)
        self.assertEqual(counts[(9, 9)], 1)
        self.assertEqual(counts[(1, 9)], 1)
        self.assertEqual(counts[(0, 0)], 0)
        self.assertEqual(sum(counts.values()), 8)

    def test_lone_voter_converts(self):
        """
        A lone Blue voter among Red is outvoted and turns Red.
        """
        new = vt.next_votes(block_votes({(5, 5)}), 10, 10)
        self.assertFalse(any(new.values()))

    def test_solid_block_is_stable(self):
        """
        A Blue band 3 rows deep, wrapping round the grid, doesn't
        change under plain majority rule (a square block would lose
        its corners).
        """
        blue = {(x, y) for x in range(10) for y in range(3, 6)}
        votes = block_votes(blue)
        self.assertEqual(vt.next_votes(votes, 10, 10), votes)

    def test_synchronous_update(self):
        """
        A Blue row of 3 on a Red grid: each end has 1 Blue neighbour,
        the middle 2, so all three turn Red at once.
        """
        votes = block_votes({(4, 5), (5, 5), (6, 5)})
        self.assertFalse(any(vt.next_votes(votes, 10, 10).values()))

    def test_metrics(self):
        votes = block_votes({(5, 5)})
        self.assertEqual(vt.num_outvoted(votes, 10, 10), 1)
        self.assertEqual(vt.num_borders(votes, 10, 10), 8)

    def test_grid_full(self):
        env = self.voting.env
        self.assertEqual(len(env.locations), DEF_DIM * DEF_DIM)
        self.assertEqual(len(vt.get_votes(env)), DEF_DIM * DEF_DIM)

    def test_pop_hist(self):
        blues0 = sum(vt.get_votes(self.voting.env).values())
        self.voting.runN(3)
        pops = self.voting.env.pop_hist.pops
        for grp in (vt.BLUE, vt.RED):
            self.assertEqual(len(pops[grp]), 4)
        for period in range(4):
            self.assertEqual(pops[vt.BLUE][period] + pops[vt.RED][period],
                             DEF_DIM * DEF_DIM)
        # first and last periods match the grid:
        self.assertEqual(pops[vt.BLUE][0], blues0)
        blues = sum(vt.get_votes(self.voting.env).values())
        self.assertEqual(pops[vt.BLUE][-1], blues)

    def test_props_used(self):
        """
        Props passed to create_model are honoured.
        """
        props = load_props()
        props["grid_height"]["val"] = 13
        props["grid_width"]["val"] = 17
        props["pct_blue"]["val"] = 1.0
        model = vt.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(len(model.env.members[vt.BLUE]), 13 * 17)
        self.assertEqual(len(model.env.members[vt.RED]), 0)

    def test_clusters_form(self):
        """
        From a random start, voters outvoted by their neighbours
        nearly vanish, and the border between parties shrinks.
        """
        env = self.voting.env
        votes = vt.get_votes(env)
        outvoted0 = vt.num_outvoted(votes, env.width, env.height)
        borders0 = vt.num_borders(votes, env.width, env.height)
        self.voting.runN(20)
        votes = vt.get_votes(env)
        self.assertLess(vt.num_outvoted(votes, env.width, env.height),
                        outvoted0 / 10)
        self.assertLess(vt.num_borders(votes, env.width, env.height),
                        borders0 * 0.4)

    def test_annealing(self):
        """
        Awarding close calls to the loser keeps the borders moving,
        so they keep shrinking long after plain majority rule freezes.
        """
        props = load_props()
        props["award_close_calls_to_loser"]["val"] = True
        model = vt.create_model(props=props, create_for_test=True)
        env = model.env
        model.runN(20)
        votes = vt.get_votes(env)
        borders20 = vt.num_borders(votes, env.width, env.height)
        model.runN(80)
        votes = vt.get_votes(env)
        self.assertLess(vt.num_borders(votes, env.width, env.height),
                        borders20 * 0.75)

    def test_run(self):
        self.assertEqual(0, self.voting.run())

    def test_main(self):
        self.assertEqual(0, vt.main())
