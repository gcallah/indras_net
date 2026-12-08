"""
A financial market model.
It demonstrates how the interaction of value investors and trend
followers can produce cyclical price changes.

Value investors buy when the price falls below their idea of the
asset's real value (less a discount) and sell when it rises above it
(plus a premium). Trend followers buy when the price has risen over
their look-back period and sell otherwise. A market maker then moves
the price in proportion to the ratio of buy to sell orders.
"""
import json
from math import isclose, isqrt

import lib.actions as acts
import lib.env as env
import lib.model as mdl
import lib.utils as utl

MODEL_NAME = "fmarket"

VALUE_INVESTORS = "value_investors"
TREND_FOLLOWERS = "trend_followers"

DEF_NUM_TREND_FOLLOWER = 10
DEF_NUM_VALUE_INVESTOR = 10
DEF_CAPITAL = 1000
DEF_PRICE = 8  # a starting point
DEF_PERIODS = 3
DEF_NUM_ASSET = 10
DEF_MIN_PRICE_MOVE = .2
DEF_MAX_PRICE_MOVE = .4
INF = 1000000000  # just some very big num!
DEF_REAL_VALUE = 10
DEF_DISCOUNT = .002
DEF_SIGMA = .8

ASSET_PRICE = "Asset Price"

# keys for the market maker's state:
BUY = "buy"
SELL = "sell"
PRICE = "asset_price"
PREV_PRICE = "prev_asset_price"
PRICE_HIST = "price_hist"

CAPITAL = "capital"
NUM_STOCK = "num_stock"
CHANGE_PERIOD = "change_period"
LOW_PRICE = "low_price"
HIGH_PRICE = "high_price"


def create_market_maker():
    """
    The market maker's state: the price, its history, and
    the orders received this period.
    """
    return {BUY: 0,
            SELL: 0,
            PRICE: DEF_PRICE,
            PREV_PRICE: DEF_PRICE,
            PRICE_HIST: [DEF_PRICE]}


def get_market_maker():
    """
    The market maker lives on the model.
    """
    return acts.get_model().market_maker


def trend_direction(agent, cur_price, price_hist):
    """
    Calculate the trend over the agent's look-back period.
    If the trend is upward, return 1; else return 0.
    """
    hist_len = len(price_hist)
    idx = round(hist_len - agent[CHANGE_PERIOD])
    prev_price = INF
    if idx >= 0:
        # a look-back of under half a period would index past the end:
        prev_price = price_hist[min(idx, hist_len - 1)]
    return 1 if cur_price > prev_price else 0


def buy(agent, market_maker=None):
    """
    Buy DEF_NUM_ASSET shares, if the agent can afford them.
    """
    if market_maker is None:
        market_maker = get_market_maker()
    price = market_maker[PRICE] * DEF_NUM_ASSET
    if agent[CAPITAL] >= price:
        agent[CAPITAL] -= price
        agent[NUM_STOCK] += DEF_NUM_ASSET
        market_maker[BUY] += 1


def sell(agent, market_maker=None):
    """
    Sell DEF_NUM_ASSET shares, if the agent has them.
    """
    if market_maker is None:
        market_maker = get_market_maker()
    price = market_maker[PRICE] * DEF_NUM_ASSET
    if agent[NUM_STOCK] >= DEF_NUM_ASSET:
        market_maker[SELL] += 1
        agent[CAPITAL] += price
        agent[NUM_STOCK] -= DEF_NUM_ASSET


def calc_price_change(ratio, min_price_move=DEF_MIN_PRICE_MOVE,
                      max_price_move=DEF_MAX_PRICE_MOVE):
    """
    Make the price move in proportion to the ratio, up to a ceiling
    of max_price_move.
    """
    if isclose(ratio, 1.0):
        return 0
    direction = 1
    if ratio < 1:
        ratio = INF if ratio == 0 else 1 / ratio
        direction = -1
    return direction * min(max_price_move, min_price_move * ratio)


def market_maker_action(market_maker):
    """
    Set the new asset price from this period's orders,
    then clear the order book.
    """
    market_maker[PREV_PRICE] = market_maker[PRICE]
    ratio = 1
    if market_maker[SELL] == 0:
        if market_maker[BUY] != 0:
            ratio = INF
    else:
        ratio = market_maker[BUY] / market_maker[SELL]
    market_maker[PRICE] += calc_price_change(ratio)
    market_maker[PRICE_HIST].append(round(market_maker[PRICE], 4))
    market_maker[BUY] = 0
    market_maker[SELL] = 0
    return market_maker[PRICE]


def trend_follower_action(agent, **kwargs):
    """
    Trend followers buy if the price is trending up, else sell.
    """
    market_maker = get_market_maker()
    if trend_direction(agent, market_maker[PRICE],
                       market_maker[PRICE_HIST]) == 1:
        buy(agent, market_maker)
    else:
        sell(agent, market_maker)
    return acts.DONT_MOVE


def value_investor_action(agent, **kwargs):
    """
    Value investors sell when the price is high and buy when it is low.
    """
    market_maker = get_market_maker()
    if market_maker[PRICE] >= agent[HIGH_PRICE]:
        sell(agent, market_maker)
    elif market_maker[PRICE] <= agent[LOW_PRICE]:
        buy(agent, market_maker)
    return acts.DONT_MOVE


def create_trend_follower(name, i, action=trend_follower_action, **kwargs):
    """
    Create a trend follower with a randomized look-back period.
    """
    average_period = acts.get_prop("average_period", DEF_PERIODS)
    dev = acts.get_prop("deviation_follower", DEF_SIGMA)
    return acts.Agent(name + str(i), action=action,
                      attrs={CHANGE_PERIOD: utl.gaussian(average_period, dev),
                             CAPITAL: DEF_CAPITAL,
                             NUM_STOCK: 0})


def create_value_investor(name, i, action=value_investor_action, **kwargs):
    """
    Create a value investor with randomized buy and sell thresholds.
    """
    discount = acts.get_prop("discount", DEF_DISCOUNT)
    dev = acts.get_prop("deviation_investor", DEF_SIGMA)
    low_val_percentage = utl.gaussian(discount, dev)
    high_val_percentage = utl.gaussian(discount, dev)
    return acts.Agent(name + str(i), action=action,
                      attrs={LOW_PRICE: (DEF_REAL_VALUE
                                         * (1 - low_val_percentage)),
                             HIGH_PRICE: (DEF_REAL_VALUE
                                          * (1 + high_val_percentage)),
                             CAPITAL: DEF_CAPITAL,
                             NUM_STOCK: 0})


fmarket_grps = {
    VALUE_INVESTORS: {
        mdl.MBR_CREATOR: create_value_investor,
        mdl.MBR_ACTION: value_investor_action,
        mdl.NUM_MBRS: DEF_NUM_VALUE_INVESTOR,
        mdl.NUM_MBRS_PROP: "value_investors",
        mdl.COLOR: acts.BLUE,
    },
    TREND_FOLLOWERS: {
        mdl.MBR_CREATOR: create_trend_follower,
        mdl.MBR_ACTION: trend_follower_action,
        mdl.NUM_MBRS: DEF_NUM_TREND_FOLLOWER,
        mdl.NUM_MBRS_PROP: "trend_followers",
        mdl.COLOR: acts.RED,
    },
}


class FinancialMarket(mdl.Model):
    """
    The investors trade each period; then the market maker
    sets a new price, which is what we chart.
    """

    def __init__(self, model_nm=MODEL_NAME, serial_obj=None, **kwargs):
        self.market_maker = create_market_maker()
        if serial_obj is not None:
            from APIServer import model_singleton
            model_singleton.instance = self
            self.num_switches = 0
            self.agents = {}
            self.create_from_serial_obj(serial_obj)
        else:
            super().__init__(model_nm, random_placing=False, **kwargs)

    def handle_props(self, props, model_dir=None):
        """
        This model isn't spatial, but the env is a grid all the agents
        must fit in, so size it to the population.
        """
        super().handle_props(props, model_dir=model_dir)
        num_agents = (
            self.get_prop("value_investors", DEF_NUM_VALUE_INVESTOR)
            + self.get_prop("trend_followers", DEF_NUM_TREND_FOLLOWER))
        side = max(self.height, isqrt(num_agents) + 1)
        self.height = self.width = side

    def create_groups(self):
        """
        The web front end looks for a group's colour in its attrs.
        """
        grps = super().create_groups()
        for grp in grps:
            grp.attrs[mdl.COLOR] = grp.get_color()
        return grps

    def create_pop_hist(self):
        """
        We chart the asset price, not the (constant) group sizes.
        """
        self.env.pop_hist = env.PopHist(colors={})
        self.env.pop_hist.record_pop(ASSET_PRICE, self.market_maker[PRICE])

    def update_pop_hist(self):
        """
        The investors have traded: now the market maker
        sets the price, which we record.
        """
        market_maker_action(self.market_maker)
        self.env.pop_hist.add_period()
        self.env.pop_hist.record_pop(ASSET_PRICE, self.market_maker[PRICE])

    def rpt_census(self, num_acts, moves):
        """
        Report the asset price.
        """
        return ("Asset price on the market: "
                + str(round(self.market_maker[PRICE], 4)) + "\n")

    def to_json(self):
        """
        Add the market maker, and make the whole rep plain JSON
        (the base rep holds PropArgs and Agent objects).
        """
        jrep = super().to_json()
        jrep["market_maker"] = self.market_maker
        return json.loads(json.dumps(jrep, cls=acts.AgentEncoder))

    def from_json(self, jrep):
        super().from_json(jrep)
        self.market_maker = jrep["market_maker"]


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server.
    """
    if serial_obj is not None:
        return FinancialMarket(serial_obj=serial_obj)
    return FinancialMarket(MODEL_NAME,
                           grp_struct=fmarket_grps,
                           props=props,
                           create_for_test=create_for_test,
                           exec_key=exec_key)


def main():
    """
    Run the model from the command line.
    """
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
