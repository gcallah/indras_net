"""
This is the test suite for coop.py.
"""

from unittest import TestCase

import lib.actions as acts
import models.coop as coop
from models.coop import BABYSIT, GO_OUT, GOAL, COUPONS, DESIRED_CASH

NUM_MEMBERS = 20


def make_props(**changes):
    props = {"num_babysitter": {"val": NUM_MEMBERS, "atype": "INT"},
             "average_coupons": {"val": 8, "atype": "INT"},
             "deviation": {"val": 0.05, "atype": "DBL"},
             "desired_cash": {"val": 7, "atype": "INT"},
             "percent_change": {"val": 10, "atype": "DBL"},
             "extra_coupons": {"val": 2, "atype": "INT"},
             "extra_deviation": {"val": 0.05, "atype": "DBL"}}
    for prop, val in changes.items():
        props[prop]["val"] = val
    return props


class CoopTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.model = coop.create_model(props=make_props(),
                                       create_for_test=True)
        self.members = acts.get_group(coop.CO_OP_MEMBERS)

    def tearDown(self):
        self.model = None

    def test_create(self):
        self.assertEqual(len(self.members), NUM_MEMBERS)
        self.assertEqual(len(acts.get_group(coop.CENTRAL_BANK)), 1)
        for nm in self.members:
            self.assertEqual(self.members[nm][DESIRED_CASH], 7)
            self.assertIsNotNone(self.members[nm].pos)

    def test_babysitter_action(self):
        sitter = self.members[coop.CO_OP_MEMBERS + "0"]
        sitter[COUPONS] = sitter[DESIRED_CASH]
        coop.babysitter_action(sitter)
        self.assertEqual(sitter[GOAL], BABYSIT)
        sitter[COUPONS] = sitter[DESIRED_CASH] + 1
        goals = set()
        for _ in range(100):
            coop.babysitter_action(sitter)
            goals.add(sitter[GOAL])
        self.assertEqual(goals, {BABYSIT, GO_OUT})

    def test_coop_action(self):
        """
        Exchanges move one coupon from each member going out to a sitter;
        the unmatched are "unemployed".
        """
        names = list(self.members)
        for i, nm in enumerate(names):
            self.members[nm][COUPONS] = 10
            self.members[nm][GOAL] = GO_OUT if i < 5 else BABYSIT
        coop.coop_action(self.model.env)
        self.assertEqual(self.model.env.get_attr(coop.LAST_EXCHG), 5)
        self.assertEqual(self.model.env.get_attr(coop.LAST_UNEMP),
                         NUM_MEMBERS - 10)
        total = sum(self.members[nm][COUPONS] for nm in names)
        self.assertEqual(total, 10 * NUM_MEMBERS)
        self.assertEqual(self.members[names[0]][COUPONS], 9)

    def test_central_bank_action(self):
        bank = acts.get_agent(coop.BANK)
        before = sum(self.members[nm][COUPONS] for nm in self.members)
        self.model.env.set_attr(coop.LAST_UNEMP, 0)
        coop.central_bank_action(bank)
        self.assertEqual(self.model.num_interventions(), 0)
        self.model.env.set_attr(coop.LAST_UNEMP, NUM_MEMBERS // 2)
        coop.central_bank_action(bank)
        self.assertEqual(self.model.num_interventions(), 1)
        after = sum(self.members[nm][COUPONS] for nm in self.members)
        self.assertGreater(after, before)

    def test_run(self):
        self.model.runN(10)
        pops = self.model.env.pop_hist.pops
        for series in (coop.SITTERS, coop.GOING_OUT, coop.EXCHANGES,
                       coop.AVG_COUPONS):
            self.assertEqual(len(pops[series]), 11)
        # period 1 matches goals that are still unset:
        for i in range(2, 11):
            sitters = pops[coop.SITTERS][i]
            going_out = pops[coop.GOING_OUT][i]
            self.assertEqual(sitters + going_out, NUM_MEMBERS)
            self.assertEqual(pops[coop.EXCHANGES][i],
                             min(sitters, going_out))

    def test_props_used(self):
        model = coop.create_model(props=make_props(num_babysitter=30,
                                                   desired_cash=3),
                                  create_for_test=True)
        members = acts.get_group(coop.CO_OP_MEMBERS)
        self.assertEqual(len(members), 30)
        self.assertTrue(all(members[nm][DESIRED_CASH] == 3
                            for nm in members))
        self.assertGreaterEqual(model.width * model.height, 31)

    def test_main(self):
        self.assertEqual(0, coop.main())
