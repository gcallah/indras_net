"""
This is the test suite for fmarket.py.
"""
import json
from unittest import TestCase, main

import lib.space as spc
import models.fmarket as fm
from models.fmarket import (ASSET_PRICE, BUY, CAPITAL, CHANGE_PERIOD,
                            DEF_NUM_ASSET, DEF_PRICE, HIGH_PRICE, LOW_PRICE,
                            NUM_STOCK, PRICE, PRICE_HIST, SELL)


class FMarketTestCase(TestCase):
    def setUp(self):
        spc.region_dict = {}
        self.model = fm.create_model(create_for_test=True)
        self.mm = self.model.market_maker
        self.investor = fm.create_value_investor("value_investors", 99)
        self.follower = fm.create_trend_follower("trend_followers", 99)

    def tearDown(self):
        self.model = None

    def test_create_market_maker(self):
        mm = fm.create_market_maker()
        self.assertEqual(mm[BUY], 0)
        self.assertEqual(mm[SELL], 0)
        self.assertEqual(mm[PRICE], DEF_PRICE)
        self.assertEqual(mm[PRICE_HIST], [DEF_PRICE])

    def test_create_agents(self):
        for agent in (self.investor, self.follower):
            self.assertEqual(agent[CAPITAL], fm.DEF_CAPITAL)
            self.assertEqual(agent[NUM_STOCK], 0)
        self.assertLessEqual(self.investor[LOW_PRICE], fm.DEF_REAL_VALUE)
        self.assertGreaterEqual(self.investor[HIGH_PRICE], fm.DEF_REAL_VALUE)
        self.assertGreaterEqual(self.follower[CHANGE_PERIOD], 0)

    def test_buy(self):
        self.investor[CAPITAL] = DEF_PRICE * DEF_NUM_ASSET + 1
        fm.buy(self.investor)
        self.assertEqual(self.investor[CAPITAL], 1)
        self.assertEqual(self.investor[NUM_STOCK], DEF_NUM_ASSET)
        self.assertEqual(self.mm[BUY], 1)

    def test_buy_without_capital(self):
        self.investor[CAPITAL] = 0
        fm.buy(self.investor)
        self.assertEqual(self.investor[NUM_STOCK], 0)
        self.assertEqual(self.mm[BUY], 0)

    def test_sell(self):
        self.investor[CAPITAL] = 0
        self.investor[NUM_STOCK] = DEF_NUM_ASSET + 1
        fm.sell(self.investor)
        self.assertEqual(self.investor[CAPITAL], DEF_PRICE * DEF_NUM_ASSET)
        self.assertEqual(self.investor[NUM_STOCK], 1)
        self.assertEqual(self.mm[SELL], 1)

    def test_calc_price_change(self):
        self.assertEqual(fm.calc_price_change(1.0), 0)
        self.assertAlmostEqual(fm.calc_price_change(1.5), .3)
        self.assertAlmostEqual(fm.calc_price_change(4), fm.DEF_MAX_PRICE_MOVE)
        self.assertAlmostEqual(fm.calc_price_change(0),
                               -fm.DEF_MAX_PRICE_MOVE)
        self.assertLess(fm.calc_price_change(.8), 0)

    def test_trend_direction(self):
        self.follower[CHANGE_PERIOD] = 2
        self.assertEqual(fm.trend_direction(self.follower, 9, [8, 8.5, 9]), 1)
        self.assertEqual(fm.trend_direction(self.follower, 8, [9, 8.5, 8]), 0)
        # not enough history yet: no trend
        self.assertEqual(fm.trend_direction(self.follower, 9, [8]), 0)
        # a tiny look-back must not index past the end of the history
        self.follower[CHANGE_PERIOD] = .1
        self.assertEqual(fm.trend_direction(self.follower, 9, [8, 8.5]), 1)

    def test_value_investor_action(self):
        self.investor[LOW_PRICE] = 9
        self.investor[HIGH_PRICE] = 11
        self.mm[PRICE] = 8
        fm.value_investor_action(self.investor)
        self.assertEqual(self.investor[NUM_STOCK], DEF_NUM_ASSET)
        self.mm[PRICE] = 12
        fm.value_investor_action(self.investor)
        self.assertEqual(self.investor[NUM_STOCK], 0)
        self.assertEqual((self.mm[BUY], self.mm[SELL]), (1, 1))

    def test_trend_follower_action(self):
        self.follower[CHANGE_PERIOD] = 1
        self.follower[NUM_STOCK] = DEF_NUM_ASSET
        self.mm[PRICE_HIST] = [8, 9]
        self.mm[PRICE] = 9.4
        fm.trend_follower_action(self.follower)
        self.assertEqual(self.mm[BUY], 1)
        self.mm[PRICE] = 8.5
        fm.trend_follower_action(self.follower)
        self.assertEqual(self.mm[SELL], 1)

    def test_market_maker_action(self):
        self.mm[BUY] = 4
        self.mm[SELL] = 2
        fm.market_maker_action(self.mm)
        self.assertAlmostEqual(self.mm[PRICE],
                               DEF_PRICE + fm.calc_price_change(2))
        self.assertEqual(len(self.mm[PRICE_HIST]), 2)
        self.assertEqual((self.mm[BUY], self.mm[SELL]), (0, 0))

    def test_run(self):
        """
        The price is recorded each period, and starts by rising toward
        the real value (only value investors trade at first).
        """
        self.model.runN(20)
        prices = self.model.env.pop_hist[ASSET_PRICE]
        self.assertEqual(len(prices), 21)
        self.assertEqual(prices[0], DEF_PRICE)
        self.assertGreater(prices[1], prices[0])
        self.assertGreater(max(prices), fm.DEF_REAL_VALUE)
        json.dumps(self.model.to_json())

    def test_main(self):
        self.assertEqual(fm.main(), 0)


if __name__ == '__main__':
    main()
