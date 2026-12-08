"""
This is the test suite for flocking.py.
"""

import json
import os
from unittest import TestCase

import lib.actions as acts
import models.flocking as fl

TEST_PERIODS = 5


def clear_grid():
    """
    Take every bird off the grid, so tests can place them where they like.
    """
    env = acts.get_even()
    for bird in acts.get_group(fl.BIRD_GROUP).members.values():
        if bird.is_located():
            env.remove_location(bird.get_pos())
            bird.pos = None


def place(agent, x, y):
    acts.get_even().place_member(agent, xy=(x, y))


class FlockingTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.mdl = fl.create_model(create_for_test=True)
        birds = list(acts.get_group(fl.BIRD_GROUP).members.values())
        self.b1 = birds[0]
        self.b2 = birds[1]
        clear_grid()

    def tearDown(self):
        self.mdl = None

    def test_invert_direction(self):
        self.assertEqual(fl.invert_direction(90), 270)
        self.assertEqual(fl.invert_direction(270), 90)

    def test_calc_angle(self):
        place(self.b1, 0, 0)
        place(self.b2, 3, 3)
        self.assertAlmostEqual(fl.calc_angle(self.b1, self.b2), 45)
        self.assertAlmostEqual(fl.calc_angle(self.b2, self.b1), 225)

    def test_nearest_bird(self):
        place(self.b1, 0, 0)
        place(self.b2, 3, 4)
        (other, dist) = fl.nearest_bird(self.b1)
        self.assertIs(other, self.b2)
        self.assertAlmostEqual(dist, 5)
        self.assertEqual(fl.nearest_bird(self.b1, 4), (None, None))

    def test_too_far_moves_closer(self):
        place(self.b1, 0, 0)
        place(self.b2, 10, 0)
        self.assertTrue(fl.bird_action(self.b1))
        self.assertEqual(self.b1.get_pos(), (1, 0))

    def test_too_close_moves_away(self):
        place(self.b1, 5, 5)
        place(self.b2, 6, 5)
        self.assertTrue(fl.bird_action(self.b1))
        self.assertEqual(self.b1.get_pos(), (4, 5))

    def test_desired_distance_stays(self):
        place(self.b1, 5, 5)
        place(self.b2, 7, 5)
        self.assertFalse(fl.bird_action(self.b1))
        self.assertEqual(self.b1.get_pos(), (5, 5))

    def test_bird_agent_action(self):
        place(self.b1, 0, 0)
        place(self.b2, 10, 0)
        self.assertEqual(fl.bird_agent_action(self.b1), acts.DONT_MOVE)

    def test_run(self):
        """
        The model runs, keeps its birds on the grid, and serializes.
        """
        model = fl.create_model(create_for_test=True)
        model.runN(TEST_PERIODS)
        self.assertEqual(model.period, TEST_PERIODS)
        grp = acts.get_group(fl.BIRD_GROUP)
        self.assertIsNotNone(grp.color)
        for bird in grp.members.values():
            (x, y) = bird.get_pos()
            self.assertTrue(0 <= x < model.width)
            self.assertTrue(0 <= y < model.height)
        json.dumps(model.to_json(), cls=acts.AgentEncoder)

    def test_flock_converges(self):
        """
        Birds end up near the desired distance from their neighbours.
        """
        model = fl.create_model(create_for_test=True)
        model.runN(40)
        desired = model.get_prop("bird_range", fl.DEF_DESIRED_DISTANCE)
        self.assertLess(fl.mean_nearest_dist(), desired + 1)

    def test_props_used(self):
        with open(os.path.join(os.path.dirname(fl.__file__),
                               "props", "flocking.props.json")) as f:
            props = json.load(f)
        props["grid_height"]["val"] = 13
        props["num_birds"]["val"] = 7
        model = fl.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(len(acts.get_group(fl.BIRD_GROUP)), 7)

    def test_main(self):
        self.assertEqual(0, fl.main())
