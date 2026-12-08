"""
This is the test suite for bacteria.py.
"""

import json
import os
from unittest import TestCase

import lib.actions as acts
import models.bacteria as ba

TEST_PERIODS = 5


def place(agent, x, y):
    """
    Put agent at (x, y), wherever it was before.
    """
    env = acts.get_even()
    if not env.is_empty(x, y):
        occupant = env.get_agent_at(x, y)
        if occupant is not agent:
            env.place_member(occupant)  # move it somewhere random
    env.place_member(agent, xy=(x, y))


class BacteriaTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.mdl = ba.create_model(create_for_test=True)
        self.bact = next(iter(
            acts.get_group(ba.BACTERIA).members.values()))
        self.toxin = next(iter(acts.get_group(ba.TOXINS).members.values()))
        self.nutr = next(iter(
            acts.get_group(ba.NUTRIENTS).members.values()))

    def tearDown(self):
        self.mdl = None

    def test_create_bacterium(self):
        """
        A new bacterium has no memory, a heading, and a max move.
        """
        new_bact = ba.create_bacterium(ba.BACTERIA, 999)
        self.assertIsNone(new_bact[ba.PREV_TOXICITY])
        self.assertIsNone(new_bact[ba.PREV_NUTRICITY])
        self.assertTrue(0 <= new_bact[ba.ANGLE] < ba.FULL_CIRCLE)
        self.assertGreater(new_bact[ba.MAX_MOVE], 0)

    def test_create_toxin_nutrient(self):
        self.assertGreater(ba.create_toxin(ba.TOXINS, 999)[ba.MAX_MOVE], 0)
        self.assertGreater(
            ba.create_nutrient(ba.NUTRIENTS, 999)[ba.MAX_MOVE], 0)

    def test_calc_levels(self):
        """
        Toxin levels are negative, nutrient levels positive, and both
        get stronger closer to the source.
        """
        self.assertLess(ba.calc_toxin(self.bact), 0)
        self.assertGreater(ba.calc_nutrient(self.bact), 0)
        place(self.toxin, 0, 0)
        place(self.bact, 5, 0)
        far = ba.calc_toxin(self.bact)
        place(self.bact, 1, 0)
        near = ba.calc_toxin(self.bact)
        self.assertLess(near, far)

    def test_should_tumble(self):
        """
        Tumble when things get worse or toxin passes the threshold.
        """
        # first period, nothing to compare with:
        self.assertFalse(ba.should_tumble(-.01, .1, None, None, -.2))
        # past the threshold:
        self.assertTrue(ba.should_tumble(-.5, .1, None, None, -.2))
        # got better:
        self.assertFalse(ba.should_tumble(-.01, .2, -.01, .1, -.2))
        # got worse:
        self.assertTrue(ba.should_tumble(-.01, .05, -.01, .1, -.2))
        self.assertTrue(ba.should_tumble(-.1, .1, -.01, .1, -.2))

    def test_tumble(self):
        self.bact[ba.ANGLE] = 0
        new_angle = ba.tumble(self.bact)
        self.assertTrue(ba.MIN_TUMBLE <= new_angle <= ba.MAX_TUMBLE)

    def test_move_along(self):
        """
        Moving along angle 0 increases x and leaves y alone.
        """
        place(self.bact, 2, 2)
        env = acts.get_even()
        for x in range(3, 6):
            if not env.is_empty(x, 2):
                env.place_member(env.get_agent_at(x, 2))
        self.assertTrue(ba.move_along(self.bact, 0, 3))
        self.assertEqual(self.bact.get_pos(), (5, 2))

    def test_bacterium_action(self):
        """
        A bacterium remembers what it sensed and keeps a valid heading.
        """
        self.assertEqual(ba.bacterium_action(self.bact), acts.DONT_MOVE)
        self.assertIsNotNone(self.bact[ba.PREV_TOXICITY])
        self.assertIsNotNone(self.bact[ba.PREV_NUTRICITY])
        self.assertTrue(0 <= self.bact[ba.ANGLE] < ba.FULL_CIRCLE)

    def test_drift_action(self):
        """
        Drifters stay within max_move and on the grid.
        """
        place(self.toxin, 0, 0)
        for i in range(20):
            (old_x, old_y) = self.toxin.get_pos()
            self.assertEqual(ba.drift_action(self.toxin), acts.DONT_MOVE)
            (x, y) = self.toxin.get_pos()
            self.assertTrue(0 <= x < self.mdl.width)
            self.assertTrue(0 <= y < self.mdl.height)
            self.assertLessEqual(abs(x - old_x), self.toxin[ba.MAX_MOVE])
            self.assertLessEqual(abs(y - old_y), self.toxin[ba.MAX_MOVE])

    def test_run(self):
        """
        The model runs, keeps its agents on the grid, and serializes.
        """
        self.mdl.runN(TEST_PERIODS)
        self.assertEqual(self.mdl.period, TEST_PERIODS)
        for grp in self.mdl.groups:
            self.assertIsNotNone(grp.color)
            for agent in grp.members.values():
                (x, y) = agent.get_pos()
                self.assertTrue(0 <= x < self.mdl.width)
                self.assertTrue(0 <= y < self.mdl.height)
        json.dumps(self.mdl.to_json(), cls=acts.AgentEncoder)

    def test_props_used(self):
        """
        Props passed to create_model are honoured.
        """
        with open(os.path.join(os.path.dirname(ba.__file__),
                               "props", "bacteria.props.json")) as f:
            props = json.load(f)
        props["grid_height"]["val"] = 13
        props["num_bacteria"]["val"] = 7
        model = ba.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(len(acts.get_group(ba.BACTERIA)), 7)

    def test_main(self):
        self.assertEqual(0, ba.main())
