"""
This is the test suite for ising.py.
"""

import json
import math
import os
import random
from unittest import TestCase

import models.ising as ising

PROPS_FILE = os.path.join(os.path.dirname(ising.__file__),
                          "props", "ising.props.json")


def load_props(**vals):
    with open(PROPS_FILE) as f:
        props = json.load(f)
    for nm, val in vals.items():
        props[nm]["val"] = val
    return props


def random_spins(width, height, rng):
    return [[rng.choice((1, -1)) for _ in range(height)]
            for _ in range(width)]


class IsingTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(17)
        self.model = ising.create_model(create_for_test=True)

    def tearDown(self):
        self.model = None

    def test_energy_change(self):
        # an up spin among four up neighbours: flipping costs 8
        self.assertEqual(ising.energy_change(1, 4), 8)
        # an up spin among four down neighbours: flipping gains 8
        self.assertEqual(ising.energy_change(1, -4), -8)
        self.assertEqual(ising.energy_change(-1, 2), -4)
        self.assertEqual(ising.energy_change(1, 0), 0)
        # a field pointing up makes flipping an up spin cost more
        self.assertEqual(ising.energy_change(1, 0, field=0.5), 1.0)

    def test_accept_flip(self):
        # downhill or level moves always happen
        self.assertTrue(ising.accept_flip(-4, 1.0, 0.999))
        self.assertTrue(ising.accept_flip(0, 1.0, 0.999))
        # uphill: compare the draw with exp(-dE / T)
        p = math.exp(-4 / 2.0)
        self.assertTrue(ising.accept_flip(4, 2.0, p - 0.001))
        self.assertFalse(ising.accept_flip(4, 2.0, p + 0.001))
        self.assertFalse(ising.accept_flip(4, 0, 0.0))

    def test_neighbor_sum_wraps(self):
        spins = [[1, 1, 1], [1, -1, 1], [-1, 1, 1]]
        # corner (0, 0): left nbr wraps to x = 2, down nbr to y = 2
        self.assertEqual(ising.neighbor_sum(spins, 0, 0),
                         spins[2][0] + spins[1][0]
                         + spins[0][2] + spins[0][1])
        self.assertEqual(ising.neighbor_sum(spins, 1, 1), 4)

    def test_starts_full_and_counted(self):
        model = self.model
        cells = model.width * model.height
        n_up = len(model.env.members[ising.UP])
        n_down = len(model.env.members[ising.DOWN])
        self.assertEqual(n_up + n_down, cells)
        self.assertEqual(len(model.env.locations), cells)
        pops = model.env.pop_hist.pops
        self.assertEqual(pops[ising.UP][0], n_up)
        self.assertEqual(pops[ising.DOWN][0], n_down)

    def test_pop_hist_matches_spins(self):
        model = self.model
        model.runN(3)
        spins, cells = ising.spin_grid(model.env)
        self.assertEqual(len(cells), model.width * model.height)
        n_up = sum(col.count(1) for col in spins)
        pops = model.env.pop_hist.pops
        self.assertEqual(len(pops[ising.UP]), 4)
        self.assertEqual(pops[ising.UP][-1], n_up)
        self.assertEqual(pops[ising.DOWN][-1],
                         model.width * model.height - n_up)
        for cell in cells.values():
            self.assertIn(cell.name, model.env.members[cell.group_name()])

    def test_props_used(self):
        props = load_props(grid_height=13, grid_width=17, initial_up=1.0)
        model = ising.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(len(model.env.members[ising.UP]), 13 * 17)
        self.assertEqual(len(model.env.members[ising.DOWN]), 0)

    def test_cold_orders(self):
        """
        Below Tc, neighbours quickly come to agree; as the domains
        coarsen one direction takes over and magnetization grows.
        """
        rng = random.Random(42)
        spins = random_spins(40, 40, rng)
        self.assertLess(abs(ising.magnetization(spins)), 0.1)
        self.assertLess(ising.neighbor_agreement(spins), 0.55)
        for _ in range(50):
            ising.sweep(spins, 1.0, rng=rng)
        self.assertGreater(ising.neighbor_agreement(spins), 0.9)
        for _ in range(150):
            ising.sweep(spins, 1.0, rng=rng)
        self.assertGreater(abs(ising.magnetization(spins)), 0.5)

    def test_hot_stays_mixed(self):
        """
        Above Tc, the spins stay a disordered 50/50 mix.
        """
        rng = random.Random(42)
        spins = random_spins(40, 40, rng)
        for _ in range(50):
            ising.sweep(spins, 4.0, rng=rng)
        self.assertLess(abs(ising.magnetization(spins)), 0.15)
        self.assertLess(ising.neighbor_agreement(spins), 0.75)

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        self.assertEqual(0, self.model.run())

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, ising.main())
