"""
This is the test suite for edgeworthbox.py.
"""

from unittest import TestCase, main
import capital.edgeworthbox as edge
from capital.edgeworthbox import UTIL, PRE_TRADE_UTIL, TRADE_WITH, GOODS
from capital.edgeworthbox import create_cheese, create_wine
from capital.trade_utils import AMT_AVAIL


def holdings(name):
    agent = edge.actions.get_agent(name)
    return {good: agent[GOODS][good][AMT_AVAIL] for good in agent[GOODS]}


class EdgeworthboxTestCase(TestCase):
    def setUp(self):
        # agents can only be created once a model exists:
        self.model = edge.create_model(create_for_test=True)

    def test_create_cheese(self):
        self.trader = create_cheese("cheese", 0)
        self.assertTrue(isinstance(self.trader.name, str))
        self.assertTrue(isinstance(self.trader[GOODS], dict))
        self.assertEqual(self.trader[UTIL], 0)
        self.assertEqual(self.trader[PRE_TRADE_UTIL], 0)
        self.assertTrue(isinstance(self.trader[TRADE_WITH], str))

    def test_create_wine(self):
        self.trader = create_wine("wine", 0)
        self.assertTrue(isinstance(self.trader.name, str))
        self.assertTrue(isinstance(self.trader[GOODS], dict))
        self.assertEqual(self.trader[UTIL], 0)
        self.assertEqual(self.trader[PRE_TRADE_UTIL], 0)
        self.assertTrue(isinstance(self.trader[TRADE_WITH], str))

    def test_trade(self):
        """
        Trading moves goods between the two traders,
        but never creates or destroys any.
        """
        start_wine = self.model.get_prop(edge.START_WINE)
        start_cheese = self.model.get_prop(edge.START_CHEESE)
        self.assertEqual(holdings(edge.CHEESE_AGENT),
                         {"wine": 0, "cheese": start_cheese})
        self.model.runN(20)
        cheesey = holdings(edge.CHEESE_AGENT)
        winey = holdings(edge.WINE_AGENT)
        self.assertEqual(cheesey["wine"] + winey["wine"], start_wine)
        self.assertEqual(cheesey["cheese"] + winey["cheese"], start_cheese)
        self.assertGreater(cheesey["wine"], 0)
        pops = self.model.env.pop_hist
        self.assertEqual(pops.periods, 20)
        self.assertEqual(pops.pops["cheese"][0], start_cheese)
        self.assertEqual(pops.pops["wine"][-1], cheesey["wine"])

    def test_main(self):
        self.assertEqual(edge.main(), 0)

    if __name__ == '__main__':
        main()
