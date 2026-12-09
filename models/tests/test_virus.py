"""
This is the test suite for virus.py.
"""

import json
import os
import random
import time
from unittest import TestCase
from unittest.mock import patch

import lib.space as spc
import models.virus as vr

SEEDS = (1, 2, 3, 4, 5)
FIRST_WAVE = 70  # periods: the first wave is over by then


def load_props():
    with open(os.path.join(os.path.dirname(vr.__file__),
                           "props", "virus.props.json")) as f:
        return json.load(f)


def fixed(val):
    """
    A stand-in for random.random() that always returns `val`.
    """
    return lambda: val


def count(model, grp_nm):
    return len(model.env.members[grp_nm])


def place(model, person, xy):
    """
    Move a person to `xy`, which must be empty.
    """
    model.env.place_member(person, xy=xy)


class VirusRulesTestCase(TestCase):
    """
    The rules, as pure functions with the dice fixed.
    """
    def test_sick_neighbor_counts(self):
        counts = vr.sick_neighbor_counts([(5, 5), (7, 5)], 20, 20)
        self.assertEqual(counts[(6, 5)], 2)
        self.assertEqual(counts[(4, 4)], 1)
        self.assertNotIn((5, 5), counts)  # no one is their own neighbour
        self.assertNotIn((9, 5), counts)
        # the grid wraps around:
        corner = vr.sick_neighbor_counts([(0, 0)], 20, 20)
        self.assertEqual(corner[(19, 19)], 1)
        self.assertEqual(len(corner), 8)

    def test_catches(self):
        self.assertFalse(vr.catches(0, 1.0, fixed(0.0)))
        self.assertTrue(vr.catches(1, 0.3, fixed(0.29)))
        self.assertFalse(vr.catches(1, 0.3, fixed(0.31)))
        # two sick neighbours: chance 1 - 0.7 ** 2 = 0.51
        self.assertTrue(vr.catches(2, 0.3, fixed(0.5)))
        self.assertFalse(vr.catches(2, 0.3, fixed(0.52)))
        self.assertFalse(vr.catches(8, 0.0, fixed(0.0)))

    def test_illness_outcome(self):
        self.assertEqual(vr.illness_outcome(19, 20, 0.75, fixed(0.0)),
                         vr.STAYS_SICK)
        self.assertEqual(vr.illness_outcome(20, 20, 0.75, fixed(0.74)),
                         vr.RECOVERS)
        self.assertEqual(vr.illness_outcome(20, 20, 0.75, fixed(0.76)),
                         vr.DIES)

    def test_immunity_lost(self):
        self.assertFalse(vr.immunity_lost(49, 50))
        self.assertTrue(vr.immunity_lost(50, 50))
        # 0 means immunity for ever:
        self.assertFalse(vr.immunity_lost(10 ** 6, 0))

    def test_random_step(self):
        self.assertEqual(vr.random_step((0, 0), 10, 10,
                                        choice=lambda seq: (-1, -1)),
                         (9, 9))
        for _ in range(50):
            (x, y) = vr.random_step((5, 5), 10, 10)
            self.assertLessEqual(max(abs(x - 5), abs(y - 5)), 1)
            self.assertNotEqual((x, y), (5, 5))

    def test_starting_numbers(self):
        self.assertEqual(vr.starting_numbers(300, 10, 40, 40), (290, 10))
        # no more than half the grid:
        self.assertEqual(vr.starting_numbers(300, 10, 10, 10), (40, 10))
        self.assertEqual(vr.starting_numbers(5, 10, 40, 40), (0, 5))


class VirusModelTestCase(TestCase):
    """
    Hand-built cases in a nearly empty town.
    """
    def setUp(self):
        spc.region_dict = {}
        random.seed(11)
        self.make_model()

    def make_model(self, **vals):
        """
        One healthy and one sick person; `vals` override the props.
        """
        props = load_props()
        settings = {"num_people": 2, "num_infected": 1,
                    "infectiousness": 1.0, "duration": 3,
                    "chance_recover": 1.0, "immunity_duration": 4}
        settings.update(vals)
        for (prop, val) in settings.items():
            props[prop]["val"] = val
        self.model = vr.create_model(props=props, create_for_test=True)
        self.env = self.model.env
        (self.healthy, ) = vr.people(self.env, vr.HEALTHY)
        (self.sick, ) = vr.people(self.env, vr.SICK)

    def test_period_zero(self):
        pops = self.env.pop_hist.pops
        self.assertEqual(pops[vr.HEALTHY], [1])
        self.assertEqual(pops[vr.SICK], [1])
        self.assertEqual(pops[vr.IMMUNE], [0])

    @patch.object(vr, "move_everyone", lambda env: None)
    def test_infection_and_recovery_and_lost_immunity(self):
        place(self.model, self.healthy, (20, 20))
        place(self.model, self.sick, (21, 21))
        self.model.runN(1)
        self.assertEqual(count(self.model, vr.SICK), 2)
        # the first is sick for 3 periods, then immune:
        self.model.runN(2)
        self.assertEqual(self.sick.prim_group_nm(), vr.IMMUNE)
        self.assertEqual(self.healthy.prim_group_nm(), vr.SICK)
        self.model.runN(1)
        self.assertEqual(count(self.model, vr.IMMUNE), 2)
        # immunity lasts 4 periods (immune from period 3 to 6):
        self.model.runN(2)
        self.assertEqual(self.sick.prim_group_nm(), vr.IMMUNE)
        self.model.runN(1)
        self.assertEqual(self.sick.prim_group_nm(), vr.HEALTHY)
        self.model.runN(1)
        pops = self.env.pop_hist.pops
        self.assertEqual(pops[vr.SICK], [1, 2, 2, 1, 0, 0, 0, 0, 0])
        self.assertEqual(pops[vr.IMMUNE], [0, 0, 0, 1, 2, 2, 2, 1, 0])
        self.assertEqual(pops[vr.HEALTHY], [1, 0, 0, 0, 0, 0, 0, 1, 2])

    @patch.object(vr, "move_everyone", lambda env: None)
    def test_no_infection_from_afar(self):
        place(self.model, self.healthy, (20, 20))
        place(self.model, self.sick, (22, 20))
        self.model.runN(1)
        self.assertEqual(self.healthy.prim_group_nm(), vr.HEALTHY)

    @patch.object(vr, "move_everyone", lambda env: None)
    def run_to_death(self, births):
        self.make_model(chance_recover=0.0, births=births)
        place(self.model, self.healthy, (5, 5))
        place(self.model, self.sick, (30, 30))
        self.model.runN(3)
        self.assertFalse(self.sick.is_active())
        self.assertIsNone(self.sick.get_pos())
        self.assertNotIn(self.sick.name, self.model.agents)
        self.assertNotIn(str((30, 30)), self.env.locations)
        return self.env.pop_hist.pops

    def test_death_without_births(self):
        pops = self.run_to_death(False)
        self.assertEqual(pops[vr.SICK], [1, 1, 1, 0])
        self.assertEqual(pops[vr.IMMUNE], [0, 0, 0, 0])
        self.assertEqual(pops[vr.HEALTHY], [1, 1, 1, 1])
        self.assertEqual(len(self.env.locations), 1)

    def test_death_with_births(self):
        pops = self.run_to_death(True)
        self.assertEqual(pops[vr.SICK], [1, 1, 1, 0])
        self.assertEqual(pops[vr.HEALTHY], [1, 1, 1, 2])
        self.assertEqual(len(self.env.locations), 2)


class VirusEpidemicTestCase(TestCase):
    """
    The whole model on its default settings.
    """
    def setUp(self):
        spc.region_dict = {}

    def test_props_used(self):
        props = load_props()
        props["grid_height"]["val"] = 13
        props["grid_width"]["val"] = 17
        props["num_people"]["val"] = 50
        props["num_infected"]["val"] = 4
        model = vr.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(count(model, vr.HEALTHY), 46)
        self.assertEqual(count(model, vr.SICK), 4)
        self.assertEqual(count(model, vr.IMMUNE), 0)

    def test_epidemic_curve(self):
        """
        The number sick rises to a clear peak and then falls,
        while the immune group grows.
        """
        for seed in SEEDS:
            random.seed(seed)
            model = vr.create_model(create_for_test=True)
            model.runN(FIRST_WAVE)
            pops = model.env.pop_hist.pops
            sick = pops[vr.SICK]
            immune = pops[vr.IMMUNE]
            self.assertEqual(len(sick), FIRST_WAVE + 1)
            peak = max(sick)
            peak_at = sick.index(peak)
            self.assertGreater(peak, 10 * sick[0], seed)
            self.assertGreater(peak_at, 5, seed)
            self.assertLess(sick[-1], peak / 4, seed)
            self.assertGreater(max(immune), 150, seed)
            self.assertEqual(immune[0], 0)
            # no one is lost from the count while births are on:
            for period in (0, FIRST_WAVE // 2, FIRST_WAVE):
                total = sum(pops[grp][period] for grp in pops)
                self.assertEqual(total, 300, seed)

    def test_speed(self):
        random.seed(1)
        model = vr.create_model(create_for_test=True)
        start = time.time()
        model.runN(20)
        self.assertLess((time.time() - start) / 20, 0.2)

    def test_run(self):
        model = vr.create_model(create_for_test=True)
        self.assertEqual(0, model.run())

    def test_main(self):
        self.assertEqual(0, vr.main())
