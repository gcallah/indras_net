"""
This is the test suite for traffic.py.
"""

import json
import os
import random
from unittest import TestCase

import models.traffic as tr


def load_props():
    with open(os.path.join(os.path.dirname(tr.__file__),
                           "props", "traffic.props.json")) as f:
        return json.load(f)


def never():
    return 1.0  # no random slowdowns


def always():
    return 0.0  # a random slowdown every time


def num_cars(env):
    return sum(len(lane) for lane in tr.get_cars(env).values())


class TrafficTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(42)
        self.traffic = tr.create_model(create_for_test=True)

    def tearDown(self):
        self.traffic = None

    def test_open_road_speeds_up(self):
        """
        A lone car with no slowdowns speeds up by 1 each period.
        """
        moves = tr.next_lane({0: 0}, 50, 5, 0.5, rand=never)
        self.assertEqual(moves[0], (1, 1))
        moves = tr.next_lane({0: 2}, 50, 5, 0.5, rand=never)
        self.assertEqual(moves[0], (3, 3))

    def test_speed_limit(self):
        moves = tr.next_lane({0: 5}, 50, 5, 0.0, rand=never)
        self.assertEqual(moves[0], (5, 5))

    def test_no_collisions(self):
        """
        A car right behind another can't move.
        """
        moves = tr.next_lane({3: 4, 4: 0}, 50, 5, 0.0, rand=never)
        self.assertEqual(moves[3], (3, 0))

    def test_random_slowdown(self):
        moves = tr.next_lane({0: 2}, 50, 5, 0.5, rand=always)
        self.assertEqual(moves[0], (2, 2))

    def test_road_wraps(self):
        moves = tr.next_lane({48: 3}, 50, 5, 0.0, rand=never)
        self.assertEqual(moves[48], (2, 4))

    def test_lane_step_keeps_cars_apart(self):
        """
        However the dice fall, a lane keeps all its cars,
        each on its own cell, at legal speeds.
        """
        random.seed(7)
        cars = {x: 0 for x in random.sample(range(40), 15)}
        for _ in range(200):
            moves = tr.next_lane(cars, 40, 5, 0.3)
            cars = {x: v for (x, v) in moves.values()}
            self.assertEqual(len(cars), 15)
            for x, v in cars.items():
                self.assertTrue(0 <= x < 40)
                self.assertTrue(0 <= v <= 5)

    def test_cars_placed(self):
        env = self.traffic.env
        self.assertGreater(num_cars(env), 0)
        self.assertEqual(num_cars(env), len(env.locations))

    def test_run_keeps_cars(self):
        """
        After a run, no car is lost, added or doubled up.
        """
        env = self.traffic.env
        before = num_cars(env)
        self.traffic.runN(30)
        self.assertEqual(num_cars(env), before)
        self.assertEqual(len(env.locations), before)

    def test_cars_get_moving(self):
        """
        Every car starts stopped; after a while, some are moving.
        """
        env = self.traffic.env
        self.traffic.runN(20)
        self.assertGreater(len(env.members[tr.MOVING]), 0)
        self.assertGreater(tr.mean_speed(env), 0)

    def test_pop_hist(self):
        self.traffic.runN(3)
        pops = self.traffic.env.pop_hist.pops
        self.assertIn(tr.MOVING, pops)
        self.assertIn(tr.STOPPED, pops)

    def test_props_used(self):
        props = load_props()
        props["grid_height"]["val"] = 3
        props["grid_width"]["val"] = 20
        props["cars_per_lane"]["val"] = 5
        model = tr.create_model(props=props, create_for_test=True)
        self.assertEqual(num_cars(model.env), 15)

    def test_run(self):
        self.assertEqual(0, self.traffic.run())

    def test_main(self):
        self.assertEqual(0, tr.main())
