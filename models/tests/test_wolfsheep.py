"""
This is the test suite for wolfsheep.py.
"""

from unittest import TestCase, skip  # , main
from lib.agent import Agent
from models.wolfsheep import WolfSheep, main, MODEL_NAME, wolfsheep_grps
from models.wolfsheep import WOLF_GRP_NM, SHEEP_GRP_NM
from models.wolfsheep import (
    TIME_TO_REPRO,
    WOLF_TIME_TO_REPRO,
    SHEEP_TIME_TO_REPRO,
)
from models.wolfsheep import sheep_action, wolf_action, reproduce


class WolfSheepTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        pass

    def tearDown(self):
        pass

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        pass

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, main())


class WolfSheepRulesTestCase(TestCase):
    """
    Put a few animals in an otherwise empty meadow and watch the rules.
    """
    def setUp(self):
        import random
        import lib.space as spc
        import lib.actions as acts
        from models.wolfsheep import create_model
        spc.region_dict = {}
        random.seed(7)
        self.acts = acts
        self.model = create_model()
        self.env = self.model.env
        self.wolves = list(acts.get_group(WOLF_GRP_NM).members.values())
        self.sheep = list(acts.get_group(SHEEP_GRP_NM).members.values())
        # clear the meadow, then bring back only the animals a test places:
        for animal in self.wolves + self.sheep:
            animal.die()

    def put(self, animal, xy, energy=10):
        animal.active = True
        animal.duration = energy
        self.env.place_member(animal, xy=xy)
        return animal

    def test_dead_animals_leave_the_grid(self):
        wolf = self.put(self.wolves[0], (10, 10))
        self.assertFalse(self.env.is_empty(10, 10))
        wolf.die()
        self.assertTrue(self.env.is_empty(10, 10))
        self.assertFalse(wolf.is_located())

    def test_wolves_eat_only_sheep(self):
        from models.wolfsheep import eat_sheep, ENERGY_PER_SHEEP
        wolf = self.put(self.wolves[0], (10, 10))
        self.put(self.wolves[1], (11, 10))
        self.assertIsNone(eat_sheep(wolf))
        sheep = self.put(self.sheep[0], (10, 11))
        self.assertIs(eat_sheep(wolf), sheep)
        self.assertFalse(sheep.is_active())
        self.assertTrue(self.env.is_empty(10, 11))
        self.assertEqual(wolf.duration, 10 + ENERGY_PER_SHEEP)

    def test_hungry_wolves_starve(self):
        wolf = self.put(self.wolves[0], (10, 10), energy=1)
        wolf()
        self.assertFalse(wolf.is_active())
        self.assertTrue(self.env.is_empty(10, 10))

    def test_each_baby_is_born_once_with_a_new_name(self):
        flock = self.acts.get_group(SHEEP_GRP_NM)
        before = set(flock.members)
        self.model.add_child(SHEEP_GRP_NM)
        self.model.add_child(SHEEP_GRP_NM)
        self.model.handle_womb()
        self.assertEqual(len(set(flock.members) - before), 2)
        self.model.handle_womb()
        self.assertEqual(len(set(flock.members) - before), 2)


class WolfSheepRunTestCase(TestCase):
    def test_populations_cycle_and_both_survive(self):
        import random
        import lib.space as spc
        from models.wolfsheep import create_model
        spc.region_dict = {}
        random.seed(1)
        model = create_model()
        model.runN(200)
        pops = model.env.pop_hist.pops
        for species in (SHEEP_GRP_NM, WOLF_GRP_NM):
            self.assertGreater(pops[species][-1], 0, species)
            # they rise and fall rather than settling or running away:
            self.assertGreater(max(pops[species][50:]),
                               2 * min(pops[species][50:]), species)
