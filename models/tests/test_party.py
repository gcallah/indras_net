"""
This is the tests for the party model
"""

from unittest import TestCase
import models.party as pty


def guests(party):
    return sum(len(party.env.members[grp]) for grp in pty.AT_PARTY)


def everyone(party):
    return sum(len(grp) for grp in party.groups)


class PartyTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.party = pty.create_model(create_for_test=True)

    def tearDown(self):
        self.party = None

    def test_props_used(self):
        self.assertEqual(self.party.beer,
                         self.party.get_prop("initial_num_beer"))
        self.assertEqual(len(self.party.env.members[pty.MALE_AT_PARTY]),
                         self.party.get_prop("initial_num_male_party"))

    def test_no_beer_everyone_leaves(self):
        """
        With no beer, every guest goes home after one period.
        """
        self.party.beer = 0
        total = everyone(self.party)
        self.party.runN(1)
        self.assertEqual(guests(self.party), 0)
        self.assertEqual(everyone(self.party), total)

    def test_beer_is_drunk(self):
        """
        Each guest drinks; arrivals bring beer, but never more than
        MAX_BEER_BROUGHT rounds each.
        """
        start_beer = self.party.beer
        start_guests = guests(self.party)
        rate = self.party.drink_rate
        self.party.runN(1)
        arrivals = guests(self.party) - start_guests
        self.assertLessEqual(self.party.beer,
                             start_beer - start_guests * rate
                             + arrivals * pty.MAX_BEER_BROUGHT * rate)

    def test_run(self):
        """
        Does running the mode work? (return of 0)
        """
        self.assertEqual(0, self.party.run())

    def test_main(self):
        """
        Does running the main method work? (return of 0)
        """
        self.assertEqual(0, pty.main())
