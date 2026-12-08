"""
This is the test for the paths model.
"""

from unittest import TestCase
import models.paths as pa


class PathsTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.paths = pa.create_model(create_for_test=True)

    def tearDown(self):
        self.paths = None

    def test_setup(self):
        env = self.paths.env
        self.assertEqual(len(env.members[pa.HOUSE]),
                         self.paths.get_prop("num_houses"))
        # people are not in the env's locations: they walk over the land.
        for nm in env.members[pa.PERSON]:
            self.assertNotIn(nm, env.locations.values())

    def test_dist(self):
        self.assertEqual(pa.dist((0, 0), (3, 1)), 3)

    def test_people_head_home(self):
        """
        A person next to the house they are headed for walks into it,
        and then picks another house to head for.
        """
        env = self.paths.env
        houses = env.members[pa.HOUSE]
        house = houses[list(houses)[0]]
        (hx, hy) = house.get_pos()
        person = env.members[pa.PERSON][list(env.members[pa.PERSON])[0]]
        person[pa.DEST] = (hx, hy)
        person.set_pos(hx + 1 if hx + 1 < env.width else hx - 1, hy)
        pa.person_action(person)
        self.assertEqual(tuple(person.get_pos()), (hx, hy))
        pa.person_action(person)
        self.assertNotEqual(person.get_attr(pa.DEST), (hx, hy))

    def test_paths_form(self):
        self.paths.runN(100)
        self.assertGreater(self.paths.env.pop_hist.pops[pa.GROUND][-1], 0)

    def test_main(self):
        self.assertEqual(0, pa.main())

    def test_run(self):
        self.assertEqual(0, self.paths.run())
