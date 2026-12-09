"""
This is the test suite for brians_brain.py.
"""

import json
import os
import random
from unittest import TestCase

import lib.actions as acts
import models.brians_brain as bb

SEED = 1


def step(firing, refractory, width=20, height=20):
    return bb.next_generation(firing, refractory, width, height)


def load_props():
    with open(os.path.join(os.path.dirname(bb.__file__),
                           "props", "brians_brain.props.json")) as f:
        return json.load(f)


class BriansBrainTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(SEED)
        self.model = bb.create_model(create_for_test=True)

    def tearDown(self):
        self.model = None

    def test_two_firing_neighbors_fire(self):
        """
        An off cell with exactly 2 firing neighbours starts firing.
        """
        new_firing, _ = step({(4, 5), (6, 5)}, set())
        self.assertIn((5, 5), new_firing)

    def test_one_or_three_dont_fire(self):
        new_firing, _ = step({(4, 5)}, set())
        self.assertEqual(new_firing, set())
        new_firing, _ = step({(4, 5), (6, 5), (5, 6)}, set())
        self.assertNotIn((5, 5), new_firing)

    def test_refractory_cell_cannot_fire(self):
        """
        A refractory cell turns off even with 2 firing neighbours.
        """
        new_firing, new_refr = step({(4, 5), (6, 5)}, {(5, 5)})
        self.assertNotIn((5, 5), new_firing)
        self.assertNotIn((5, 5), new_refr)

    def test_firing_refractory_off(self):
        """
        A lone firing cell becomes refractory, then turns off.
        """
        firing, refr = step({(5, 5)}, set())
        self.assertEqual((firing, refr), (set(), {(5, 5)}))
        firing, refr = step(firing, refr)
        self.assertEqual((firing, refr), (set(), set()))

    def test_glider(self):
        """
        Two firing cells with two refractory cells behind them
        move one cell per period, away from the refractory pair.
        """
        firing, refr = {(5, 5), (5, 6)}, {(4, 5), (4, 6)}
        for _ in range(3):
            firing, refr = step(firing, refr)
        self.assertEqual(firing, {(8, 5), (8, 6)})
        self.assertEqual(refr, {(7, 5), (7, 6)})

    def test_wrapping(self):
        """
        Neighbours wrap around the edges of the grid.
        """
        new_firing, _ = step({(19, 0), (19, 2)}, set())
        self.assertIn((0, 1), new_firing)
        # a glider leaving the right edge comes back on the left:
        firing, refr = {(19, 5), (19, 6)}, {(18, 5), (18, 6)}
        firing, refr = step(firing, refr)
        self.assertEqual(firing, {(0, 5), (0, 6)})

    def test_starts_with_firing_cells(self):
        firing = len(self.model.env.members[bb.FIRING])
        self.assertGreater(firing, 0)
        self.assertEqual(len(self.model.env.members[bb.REFRACTORY]), 0)
        pops = self.model.env.pop_hist.pops[bb.FIRING]
        self.assertEqual(pops[0], firing)

    def test_model_follows_rule(self):
        """
        One period of the model matches next_generation, and the
        grid, groups and registry stay consistent.
        """
        env = self.model.env
        firing = set(bb.cells_in(env, bb.FIRING))
        expected = step(firing, set(), env.width, env.height)
        self.model.runN(1)
        self.assertEqual(set(bb.cells_in(env, bb.FIRING)), expected[0])
        self.assertEqual(set(bb.cells_in(env, bb.REFRACTORY)), expected[1])
        total = len(expected[0]) + len(expected[1])
        self.assertEqual(len(env.locations), total)
        self.assertEqual(len([nm for nm in self.model.agents
                              if nm.startswith("cell")]), total)

    def test_props_used(self):
        """
        Props passed to create_model are honoured.
        """
        props = load_props()
        props["grid_height"]["val"] = 13
        props["density"]["val"] = 0.0
        model = bb.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(len(acts.get_group(bb.FIRING)), 0)

    def test_activity_lasts(self):
        """
        With a fixed seed, cells are still firing after 200 periods.
        """
        self.model.runN(200)
        self.assertGreater(len(self.model.env.members[bb.FIRING]), 0)

    def test_run(self):
        self.assertEqual(0, self.model.run())

    def test_main(self):
        self.assertEqual(0, bb.main())
