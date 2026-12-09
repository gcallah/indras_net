"""
This is the test suite for termites.py.
"""

import json
import os
import random
from unittest import TestCase

import models.termites as tm

W = 20
H = 20


def load_props():
    with open(os.path.join(os.path.dirname(tm.__file__),
                           "props", "termites.props.json")) as f:
        return json.load(f)


class StubRng():
    """
    Stand-in for `random`: `choice` picks `target` if it can
    (else the first option); `shuffle` leaves the order alone.
    """
    def __init__(self, target=None):
        self.target = target

    def choice(self, options):
        return self.target if self.target in options else options[0]

    def shuffle(self, seq):
        pass


class TermitesRulesTestCase(TestCase):
    """
    The stepping and pile-counting rules, on hand-built cases.
    """
    def test_neighbors(self):
        nbrs = tm.neighbors((0, 0), W, H)
        self.assertEqual(len(set(nbrs)), 8)
        self.assertIn((W - 1, H - 1), nbrs)
        self.assertNotIn((0, 0), nbrs)

    def test_moves_to_empty_cell(self):
        termite = {"pos": (5, 5), "carrying": False}
        chips = set()
        termites = {(5, 5)}
        tm.step_termite(termite, chips, termites, (W, H), StubRng((6, 5)))
        self.assertEqual(termite["pos"], (6, 5))
        self.assertEqual(termites, {(6, 5)})

    def test_blocked_by_termite(self):
        termite = {"pos": (5, 5), "carrying": False}
        chips = set()
        termites = {(5, 5), (6, 5)}
        tm.step_termite(termite, chips, termites, (W, H), StubRng((6, 5)))
        self.assertEqual(termite["pos"], (5, 5))

    def test_picks_up_chip(self):
        termite = {"pos": (5, 5), "carrying": False}
        chips = {(6, 5), (9, 9)}
        termites = {(5, 5)}
        tm.step_termite(termite, chips, termites, (W, H), StubRng((6, 5)))
        self.assertTrue(termite["carrying"])
        self.assertEqual(chips, {(9, 9)})
        self.assertEqual(termites, {termite["pos"]})

    def test_drops_chip_by_pile(self):
        termite = {"pos": (5, 5), "carrying": True}
        chips = {(6, 5)}
        termites = {(5, 5)}
        tm.step_termite(termite, chips, termites, (W, H), StubRng((6, 5)))
        self.assertFalse(termite["carrying"])
        self.assertEqual(len(chips), 2)
        self.assertNotIn(termite["pos"], chips)

    def test_num_piles(self):
        self.assertEqual(tm.num_piles(set(), W, H), 0)
        self.assertEqual(tm.num_piles({(1, 1), (2, 2), (8, 8)}, W, H), 2)
        # piles join across the wrapped edge:
        self.assertEqual(tm.num_piles({(0, 3), (W - 1, 3)}, W, H), 1)

    def test_walk_keeps_everything(self):
        random.seed(3)
        cells = [(x, y) for x in range(W) for y in range(H)]
        random.shuffle(cells)
        chips = set(cells[:80])
        termite_list = [{"pos": pos, "carrying": False}
                        for pos in cells[80:110]]
        for _ in range(20):
            tm.walk(termite_list, chips, (W, H), 5)
            carried = sum(t["carrying"] for t in termite_list)
            self.assertEqual(len(chips) + carried, 80)
            spots = {t["pos"] for t in termite_list}
            self.assertEqual(len(spots), 30)
            self.assertFalse(spots & chips)


class TermitesModelTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(17)
        self.props = load_props()
        self.model = tm.create_model(props=self.props, create_for_test=True)

    def tearDown(self):
        self.model = None

    def counts(self):
        env = self.model.env
        return (len(env.members[tm.CHIPS]),
                len(env.members[tm.EMPTY_HANDED]),
                len(env.members[tm.CARRYING]))

    def chip_cells(self):
        chips, _ = tm.grid_state(self.model.env)
        return set(chips)

    def test_start(self):
        env = self.model.env
        (chips, empty, carrying) = self.counts()
        cells = env.width * env.height
        density = self.props["chip_density"]["val"]
        self.assertEqual(chips, int(density * cells))
        self.assertEqual(empty, self.props["num_termites"]["val"])
        self.assertEqual(carrying, 0)
        self.assertEqual(len(env.locations), chips + empty)

    def test_conserves_chips_and_termites(self):
        (chips0, termites0, _) = self.counts()
        for _ in range(30):
            self.model.runN(1)
            (chips, empty, carrying) = self.counts()
            self.assertEqual(chips + carrying, chips0)
            self.assertEqual(empty + carrying, termites0)
            self.assertEqual(len(self.model.env.locations),
                             chips + empty + carrying)

    def test_piles_form(self):
        env = self.model.env
        before = tm.num_piles(self.chip_cells(), env.width, env.height)
        self.model.runN(300)
        after = tm.num_piles(self.chip_cells(), env.width, env.height)
        self.assertLess(after, before)

    def test_run(self):
        self.assertEqual(0, self.model.run())

    def test_main(self):
        self.assertEqual(0, tm.main())
