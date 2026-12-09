"""
This is the test suite for rumor_mill.py.
"""

import json
import os
import random
from unittest import TestCase

import models.rumor_mill as rm

MAX_PERIODS = 300


def load_props():
    with open(os.path.join(os.path.dirname(rm.__file__),
                           "props", "rumor_mill.props.json")) as f:
        return json.load(f)


def num_heard(model):
    return len(model.env.members[rm.HEARD])


def num_not_yet(model):
    return len(model.env.members[rm.NOT_YET])


class FixedChoice:
    """
    A stand-in for `random` that always picks the same offset.
    """
    def __init__(self, idx):
        self.idx = idx

    def choice(self, seq):
        return seq[self.idx]


class RumorMillTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(42)
        self.model = rm.create_model(create_for_test=True)

    def tearDown(self):
        self.model = None

    def test_starts_full_grid(self):
        """
        Every cell holds a person; one at the centre has heard it,
        and period 0 is in the population history.
        """
        area = self.model.width * self.model.height
        self.assertEqual(num_heard(self.model), 1)
        self.assertEqual(num_not_yet(self.model), area - 1)
        self.assertEqual(len(self.model.env.locations), area)
        self.assertEqual(rm.heard_positions(self.model.env),
                         {(self.model.width // 2, self.model.height // 2)})
        pops = self.model.env.pop_hist.pops
        self.assertEqual(pops[rm.HEARD][0], 1)
        self.assertEqual(pops[rm.NOT_YET][0], area - 1)

    def test_tell_one_neighbor(self):
        """
        A teller tells exactly the neighbour picked, wrapping at edges.
        """
        offsets = rm.neighbor_offsets(4)
        for idx, (dx, dy) in enumerate(offsets):
            told = rm.tell_neighbors({(0, 0)}, 10, 10, offsets,
                                     FixedChoice(idx))
            self.assertEqual(told, {(dx % 10, dy % 10)})

    def test_telling_who_knows_is_wasted(self):
        """
        Telling someone who already knows adds nobody.
        """
        offsets = rm.neighbor_offsets(4)
        # offset 2 is (1, 0): (3, 3) tells (4, 3), who already knows.
        told = rm.tell_neighbors({(3, 3), (4, 3)}, 10, 10, offsets,
                                 FixedChoice(2))
        self.assertEqual(told, {(5, 3)})

    def test_each_teller_tells_at_most_one(self):
        heard = {(x, 5) for x in range(0, 10, 3)}
        for nbrs in (4, 8):
            offsets = rm.neighbor_offsets(nbrs)
            self.assertEqual(len(offsets), nbrs)
            told = rm.tell_neighbors(heard, 20, 20, offsets)
            self.assertLessEqual(len(told), len(heard))
            for (x, y) in told:
                self.assertTrue(any(((x - hx) % 20, (y - hy) % 20)
                                    in {(dx % 20, dy % 20)
                                        for (dx, dy) in offsets}
                                    for (hx, hy) in heard))

    def test_starting_tellers(self):
        self.assertEqual(rm.starting_tellers(11, 11, 1, False), {(5, 5)})
        five = rm.starting_tellers(11, 11, 5, False)
        self.assertEqual(five, {(5, 5), (4, 5), (6, 5), (5, 4), (5, 6)})
        self.assertEqual(len(rm.starting_tellers(11, 11, 7, True)), 7)

    def test_props_used(self):
        """
        Props passed to create_model are honoured.
        """
        props = load_props()
        props["grid_height"]["val"] = 13
        props["grid_width"]["val"] = 17
        props["num_initial_tellers"]["val"] = 5
        props["random_start"]["val"] = True
        props["neighborhood"]["val"] = 8
        model = rm.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(num_heard(model), 5)
        self.assertEqual(num_not_yet(model), 13 * 17 - 5)
        self.assertEqual(model.get_prop(rm.NEIGHBORHOOD), 8)

    def test_s_curve(self):
        """
        The number who have heard rises slowly, then fast, then
        levels off, and in the end everyone has heard.
        """
        periods = 0
        while num_not_yet(self.model) > 0 and periods < MAX_PERIODS:
            self.model.runN(1)
            periods += 1
        area = self.model.width * self.model.height
        heard = self.model.env.pop_hist.pops[rm.HEARD]
        self.assertEqual(heard[-1], area)
        self.assertEqual(self.model.env.pop_hist.pops[rm.NOT_YET][-1], 0)
        # never goes down:
        self.assertEqual(heard, sorted(heard))
        gains = [b - a for a, b in zip(heard, heard[1:])]
        peak = max(gains)
        peak_at = gains.index(peak)
        # the fastest spreading is in the middle, not at either end:
        self.assertGreater(peak_at, len(gains) // 5)
        self.assertLess(peak_at, len(gains) * 4 // 5)
        # slow at the start and slow at the end:
        self.assertLess(sum(gains[:5]) / 5, peak / 4)
        self.assertLess(sum(gains[-5:]) / 5, peak / 4)

    def test_moore_spreads_faster(self):
        """
        With 8 neighbours the rumour reaches half the grid sooner.
        """
        def time_to_half(nbrs):
            random.seed(7)
            props = load_props()
            props["neighborhood"]["val"] = nbrs
            model = rm.create_model(props=props, create_for_test=True)
            half = model.width * model.height // 2
            periods = 0
            while num_heard(model) < half and periods < MAX_PERIODS:
                model.runN(1)
                periods += 1
            return periods
        self.assertLess(time_to_half(8), time_to_half(4))

    def test_run(self):
        self.assertEqual(0, self.model.run())

    def test_main(self):
        self.assertEqual(0, rm.main())
