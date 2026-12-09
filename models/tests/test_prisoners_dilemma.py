"""
This is the test suite for prisoners_dilemma.py.
"""

import json
import os
import random
from unittest import TestCase

import models.prisoners_dilemma as pd

DEF_DIM = 40


def load_props():
    with open(os.path.join(os.path.dirname(pd.__file__),
                           "props", "prisoners_dilemma.props.json")) as f:
        return json.load(f)


def block(defect_cells, width=10, height=10):
    """
    A grid of cooperators with defectors at `defect_cells`.
    """
    return {(x, y): (x, y) not in defect_cells
            for x in range(width) for y in range(height)}


class PrisonersDilemmaTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(42)
        self.pd = pd.create_model(create_for_test=True)

    def tearDown(self):
        self.pd = None

    def test_payoffs(self):
        """
        Defecting pays more than cooperating against either strategy.
        """
        for other in (True, False):
            self.assertGreaterEqual(pd.payoff(False, other),
                                    pd.payoff(True, other))
        self.assertGreater(pd.payoff(False, True), pd.payoff(True, True))
        self.assertGreater(pd.payoff(True, True), pd.payoff(False, False))

    def test_neighbors_wrap(self):
        nbrs = pd.neighbors((0, 0), 10, 10)
        self.assertEqual(len(set(nbrs)), 8)
        self.assertIn((9, 9), nbrs)
        self.assertNotIn((0, 0), nbrs)

    def test_scores_shape(self):
        coops = block({(5, 5)})
        totals = pd.scores(coops, 10, 10)
        self.assertEqual(set(totals), set(coops))
        # the lone defector out-earns every cooperator:
        self.assertEqual(max(totals, key=totals.get), (5, 5))

    def test_all_same_is_stable(self):
        for strat in (True, False):
            coops = {(x, y): strat for x in range(10) for y in range(10)}
            self.assertEqual(pd.next_strategies(coops, 10, 10), coops)

    def test_lone_defector_spreads(self):
        """
        A defector among cooperators earns the most, so its
        neighbours copy it.
        """
        new = pd.next_strategies(block({(5, 5)}), 10, 10)
        self.assertGreater(sum(1 for c in new.values() if not c), 1)

    def test_grid_full(self):
        env = self.pd.env
        self.assertEqual(len(env.locations), DEF_DIM * DEF_DIM)
        self.assertEqual(len(pd.get_strategies(env)), DEF_DIM * DEF_DIM)

    def test_pop_hist(self):
        coops0 = sum(pd.get_strategies(self.pd.env).values())
        self.pd.runN(3)
        pops = self.pd.env.pop_hist.pops
        for grp in (pd.COOPERATORS, pd.DEFECTORS):
            self.assertEqual(len(pops[grp]), 4)
        for period in range(4):
            self.assertEqual(pops[pd.COOPERATORS][period]
                             + pops[pd.DEFECTORS][period],
                             DEF_DIM * DEF_DIM)
        self.assertEqual(pops[pd.COOPERATORS][0], coops0)
        coops = sum(pd.get_strategies(self.pd.env).values())
        self.assertEqual(pops[pd.COOPERATORS][-1], coops)

    def test_props_used(self):
        props = load_props()
        props["grid_height"]["val"] = 13
        props["grid_width"]["val"] = 17
        props["pct_defectors"]["val"] = 0.0
        model = pd.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(len(model.env.members[pd.COOPERATORS]), 13 * 17)
        self.assertEqual(len(model.env.members[pd.DEFECTORS]), 0)

    def test_award_matters(self):
        """
        A bigger defection award leaves fewer cooperators.
        """
        def coop_share(award):
            random.seed(7)
            coops = {(x, y): random.random() >= 0.1
                     for x in range(30) for y in range(30)}
            for _ in range(50):
                coops = pd.next_strategies(coops, 30, 30, award)
            return sum(coops.values()) / len(coops)
        self.assertGreater(coop_share(1.2), coop_share(2.5))

    def test_both_strategies_persist(self):
        """
        With the default award, neither strategy takes over.
        """
        self.pd.runN(50)
        strats = pd.get_strategies(self.pd.env)
        self.assertIn(True, strats.values())
        self.assertIn(False, strats.values())

    def test_run(self):
        self.assertEqual(0, self.pd.run())

    def test_main(self):
        self.assertEqual(0, pd.main())
