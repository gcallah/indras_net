"""
This is the test suite for heatbugs.py.
"""

import json
import os
import random
import time
from unittest import TestCase

import numpy as np

import lib.space as spc
import models.heatbugs as hb

SEEDS = (1, 2, 3)
PERIODS = 200


def load_props():
    with open(os.path.join(os.path.dirname(hb.__file__),
                           "props", "heatbugs.props.json")) as f:
        return json.load(f)


def positions(env):
    return [tuple(bug.get_pos()) for bug in hb.get_bugs(env)]


def neighbors_nearby(env, reach=2):
    """
    On average, how many other bugs each bug has within `reach` cells.
    """
    occupied = set(positions(env))
    total = 0
    for (x, y) in occupied:
        total += sum(1 for dx in range(-reach, reach + 1)
                     for dy in range(-reach, reach + 1)
                     if (dx, dy) != (0, 0)
                     and ((x + dx) % env.width, (y + dy) % env.height)
                     in occupied)
    return total / len(occupied)


class HeatbugsRulesTestCase(TestCase):
    """
    The rules, as pure functions.
    """
    def test_neighbors_wrap(self):
        nbrs = hb.neighbors((0, 0), 10, 10)
        self.assertEqual(len(set(nbrs)), 8)
        self.assertIn((9, 9), nbrs)
        self.assertNotIn((0, 0), nbrs)

    def test_diffuse_keeps_heat_and_spreads_it(self):
        heat = np.zeros((10, 10))
        heat[5, 5] = 80.0
        new = hb.diffuse(heat, 0.5)
        self.assertAlmostEqual(new.sum(), 80.0)
        self.assertLess(new[5, 5], 80.0)
        self.assertGreater(new[4, 4], 0.0)
        self.assertEqual(new[0, 0], 0.0)
        # heat at an edge goes round to the other side:
        edge = np.zeros((10, 10))
        edge[0, 0] = 8.0
        self.assertGreater(hb.diffuse(edge, 1.0)[9, 9], 0.0)

    def test_evaporate_loses_heat(self):
        heat = np.full((4, 4), 10.0)
        self.assertLess(hb.evaporate(heat, 0.1).sum(), heat.sum())

    def test_mood(self):
        self.assertEqual(hb.mood(20.0, 0.0), hb.TOO_COLD)
        self.assertEqual(hb.mood(20.0, 20.0), hb.COMFORTABLE)
        self.assertEqual(hb.mood(20.0, 90.0), hb.TOO_HOT)

    def test_best_cell(self):
        heat = np.zeros((5, 5))
        heat[1, 1] = 10.0
        heat[2, 1] = 30.0
        # a bug wanting 12 degrees at (2, 2) heads for (1, 1):
        self.assertEqual(hb.best_cell((2, 2), 12.0, heat,
                                      [(1, 1), (2, 1)]), (1, 1))
        # with nowhere better, it stays put:
        self.assertEqual(hb.best_cell((2, 2), 0.0, heat,
                                      [(1, 1), (2, 1)]), (2, 2))

    def test_starting_bugs(self):
        self.assertEqual(hb.starting_bugs(100, 70, 70), 100)
        # no more than half the grid:
        self.assertEqual(hb.starting_bugs(100, 10, 10), 50)


class HeatbugsModelTestCase(TestCase):
    """
    The whole model on its default settings.
    """
    def setUp(self):
        spc.region_dict = {}

    def test_props_used(self):
        props = load_props()
        props["grid_height"]["val"] = 13
        props["grid_width"]["val"] = 17
        props["num_bugs"]["val"] = 30
        model = hb.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(len(hb.get_bugs(model.env)), 30)
        for bug in hb.get_bugs(model.env):
            self.assertGreaterEqual(bug[hb.IDEAL], 10.0)
            self.assertLessEqual(bug[hb.IDEAL], 40.0)

    def test_bugs_settle_and_clump(self):
        """
        Bugs are never lost and never share a cell; they end up closer
        to their ideal temperatures, and closer together, than they
        started.
        """
        for seed in SEEDS:
            random.seed(seed)
            model = hb.create_model(create_for_test=True)
            env = model.env
            num_bugs = len(hb.get_bugs(env))
            model.runN(1)
            start_unhappy = hb.mean_unhappiness(env)
            start_clump = neighbors_nearby(env)
            model.runN(PERIODS)
            pos = positions(env)
            self.assertEqual(len(pos), num_bugs, seed)
            self.assertEqual(len(set(pos)), num_bugs, seed)
            self.assertLess(hb.mean_unhappiness(env), start_unhappy, seed)
            self.assertGreater(neighbors_nearby(env), start_clump, seed)
            pops = env.pop_hist.pops
            self.assertEqual(len(pops[hb.COMFORTABLE]), PERIODS + 2)
            self.assertGreater(pops[hb.COMFORTABLE][-1], 0, seed)

    def test_speed(self):
        random.seed(1)
        model = hb.create_model(create_for_test=True)
        start = time.time()
        model.runN(20)
        # generous, so a slow CI machine doesn't fail it:
        self.assertLess((time.time() - start) / 20, 1.0)

    def test_run(self):
        model = hb.create_model(create_for_test=True)
        self.assertEqual(0, model.run())

    def test_main(self):
        self.assertEqual(0, hb.main())
