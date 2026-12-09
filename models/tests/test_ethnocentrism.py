"""
This is the test suite for ethnocentrism.py.
"""

import json
import os
import random
from collections import Counter
from unittest import TestCase

import models.ethnocentrism as eth
from models.ethnocentrism import (ALTRUIST, ETHNOCENTRIC, COSMOPOLITAN,
                                  EGOIST, STRATEGIES)

PROPS_FILE = os.path.join(os.path.dirname(eth.__file__),
                          "props", "ethnocentrism.props.json")


def load_props(**vals):
    with open(PROPS_FILE) as f:
        props = json.load(f)
    for nm, val in vals.items():
        props[nm]["val"] = val
    return props


class EthnocentrismTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(5)
        self.model = eth.create_model(create_for_test=True)

    def tearDown(self):
        self.model = None

    def test_strategies(self):
        self.assertEqual(eth.strategy((0, True, True)), ALTRUIST)
        self.assertEqual(eth.strategy((1, True, False)), ETHNOCENTRIC)
        self.assertEqual(eth.strategy((2, False, True)), COSMOPOLITAN)
        self.assertEqual(eth.strategy((3, False, False)), EGOIST)

    def test_helps(self):
        ethno = (0, True, False)
        self.assertTrue(eth.helps(ethno, (0, False, False)))
        self.assertFalse(eth.helps(ethno, (1, False, False)))
        cosmo = (0, False, True)
        self.assertFalse(eth.helps(cosmo, (0, True, True)))
        self.assertTrue(eth.helps(cosmo, (1, True, True)))

    def test_helping_moves_chances(self):
        """
        A helper's chance to reproduce goes down and the helped
        neighbour's goes up; an egoist's neighbour gets nothing.
        """
        cells = {(1, 1): (0, True, True), (1, 2): (0, False, False)}
        ptr = eth.chances(cells, 5, 5, 0.1, 0.01, 0.03)
        self.assertLess(ptr[(1, 1)], 0.1)
        self.assertGreater(ptr[(1, 2)], 0.1)

    def test_mutation(self):
        cell = (2, True, False)
        self.assertEqual(eth.mutate(cell, 4, 0.0), cell)
        rng = random.Random(1)
        changed = sum(eth.mutate(cell, 4, 1.0, rng) != cell
                      for _ in range(50))
        self.assertGreater(changed, 0)

    def test_starts_empty(self):
        env = self.model.env
        self.assertEqual(len(env.locations), 0)
        for strat in STRATEGIES:
            self.assertEqual(len(env.members[strat]), 0)

    def test_agents_track_cells(self):
        """
        After some periods the agents, their groups and the env's
        locations all still agree, and the history counts every period.
        """
        self.model.runN(30)
        env = self.model.env
        cells, agents = eth.read_cells(env)
        self.assertGreater(len(cells), 0)
        self.assertEqual(len(cells), len(env.locations))
        for (x, y), agent in agents.items():
            self.assertEqual(env.get_agent_at(x, y), agent)
            self.assertEqual(agent.group_name(), eth.strategy(cells[(x, y)]))
        for strat in STRATEGIES:
            pops = env.pop_hist.pops[strat]
            self.assertEqual(pops[-1], len(env.members[strat]))
        self.assertEqual(len([nm for nm in self.model.agents
                              if nm.startswith("agent")]), len(cells))

    def test_population_grows(self):
        """
        Immigrants and their children fill much of the grid.
        """
        self.model.runN(150)
        env = self.model.env
        self.assertGreater(len(env.locations),
                           env.width * env.height // 4)

    def test_ethnocentrics_lead(self):
        """
        On the plain dict of cells, Ethnocentrics are the most common
        strategy after a few hundred periods on most seeds.
        """
        wins = 0
        for seed in range(5):
            rng = random.Random(seed)
            cells = {}
            for _ in range(400):
                eth.step(cells, 30, 30, rng=rng)
            counts = Counter(eth.strategy(c) for c in cells.values())
            wins += counts.most_common(1)[0][0] == ETHNOCENTRIC
        self.assertGreaterEqual(wins, 3)

    def test_no_immigrants_stays_empty(self):
        props = load_props(immigrants_per_period=0)
        model = eth.create_model(props=props, create_for_test=True)
        model.runN(10)
        self.assertEqual(len(model.env.locations), 0)

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        self.assertEqual(0, self.model.run())

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, eth.main())
