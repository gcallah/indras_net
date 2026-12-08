
"""
An Edgeworth box: one agent starts with all the wine, the other with all
the cheese, and they trade until neither can gain from another trade.
"""
import lib.actions as actions
import lib.model as mdl
import lib.env as env
import capital.trade_utils as utl

DEBUG = actions.DEBUG

MODEL_NAME = "edgeworthbox"
DEF_WINE_MBRS = 1
DEF_CHEESE_MBRS = 1
DEF_NUM_CHEESE = 4
DEF_NUM_WINE = 4

UTIL = "util"
PRE_TRADE_UTIL = "pre_trade_util"
TRADE_WITH = "trades_with"

GOODS = "goods"
INCR = "incr"

WINE_AGENT = "Wine agent"
START_WINE = "start_wine"
CHEESE_AGENT = "Cheese agent"
START_CHEESE = "start_cheese"


def make_goods(start_wine, start_cheese):
    """
    Each trader gets their own goods dict, so trades in one run
    can't leak into the next.
    """
    return {"wine": {utl.AMT_AVAIL: start_wine,
                     utl.UTIL_FUNC: utl.GEN_UTIL_FUNC, INCR: 0},
            "cheese": {utl.AMT_AVAIL: start_cheese,
                       utl.UTIL_FUNC: utl.GEN_UTIL_FUNC, INCR: 0}}


def create_wine(name, i, action=None, **kwargs):
    goods = make_goods(actions.get_prop(START_WINE, DEF_NUM_WINE), 0)
    return actions.agt.Agent(WINE_AGENT,
                             action=utl.seek_a_trade,
                             attrs={GOODS: goods,
                                    UTIL: 0,
                                    PRE_TRADE_UTIL: 0,
                                    TRADE_WITH: "Cheese holders"},
                             **kwargs)


def create_cheese(name, i, action=None, **kwargs):
    goods = make_goods(0, actions.get_prop(START_CHEESE, DEF_NUM_CHEESE))
    return actions.agt.Agent(CHEESE_AGENT,
                             action=utl.seek_a_trade,
                             attrs={GOODS: goods,
                                    UTIL: 0,
                                    PRE_TRADE_UTIL: 0,
                                    TRADE_WITH: "Wine holders"},
                             **kwargs)


edge_grps = {
    "wine_grp": {
        mdl.MBR_CREATOR: create_wine,
        mdl.MBR_ACTION: utl.seek_a_trade,
        mdl.NUM_MBRS: DEF_WINE_MBRS,
        mdl.COLOR: actions.RED
    },
    "cheese_grp": {
        mdl.MBR_CREATOR: create_cheese,
        mdl.MBR_ACTION: utl.seek_a_trade,
        mdl.NUM_MBRS: DEF_CHEESE_MBRS,
        mdl.COLOR: actions.BLUE
    },
}


class EdgeworthBox(mdl.Model):
    """
    Two traders in an Edgeworth box.
    We graph the holdings of the cheese agent over time.
    """
    def handle_props(self, props, model_dir=None):
        super().handle_props(props, model_dir='capital')
        self.last_cheese_amt = self.get_prop(START_CHEESE, DEF_NUM_CHEESE)

    def create_pop_hist(self):
        """
        Set up our pop hist object to record amount traded per period.
        Directly accessing self.env.pop_hist breaks encapsulation.
        But that's OK since we plan to move pop_hist into model.
        """
        self.env.pop_hist = env.PopHist()  # this will record pops across time
        self.env.pop_hist.record_pop("cheese", self.last_cheese_amt)
        self.env.pop_hist.record_pop("wine", 0)

    def update_pop_hist(self):
        """
        This is our hook into the env to record the number of trades each
        period.
        Directly accessing self.env.pop_hist breaks encapsulation.
        But that's OK since we plan to move pop_hist into model.
        """
        if DEBUG.debug2:
            print(repr(self))
        cheesey = actions.get_agent(CHEESE_AGENT)
        self.env.pop_hist.add_period()
        self.env.pop_hist.record_pop("cheese",
                                     cheesey[GOODS]['cheese'][utl.AMT_AVAIL])
        self.env.pop_hist.record_pop("wine",
                                     cheesey[GOODS]['wine'][utl.AMT_AVAIL])
        if self.last_cheese_amt == cheesey[GOODS]['cheese'][utl.AMT_AVAIL]:
            self.user.tell("At equilibrium")
        else:
            self.last_cheese_amt = cheesey[GOODS]['cheese'][utl.AMT_AVAIL]

    def rpt_census(self, acts, moves):
        """
        This is where we override the default census report.
        Report the amount of cheese and wine of cheese_agent
        """
        cheesey = actions.get_agent(CHEESE_AGENT)
        cheese_rpt = f"Holdings of cheese agent\n\
                      cheese amount: {cheesey[GOODS]['cheese'][utl.AMT_AVAIL]}\
                      \nwine amount: {cheesey[GOODS]['wine'][utl.AMT_AVAIL]}"
        winey = actions.get_agent(WINE_AGENT)
        wine_rpt = f"Holdings of wine agent\n\
                    cheese amount: {winey[GOODS]['cheese'][utl.AMT_AVAIL]}\
                    \nwine amount: {winey[GOODS]['wine'][utl.AMT_AVAIL]}"
        return cheese_rpt + "\n" + wine_rpt


def create_model(serial_obj=None, props=None, create_for_test=False,
                 exec_key=None):
    """
    This is for the sake of the API server:
    """
    if serial_obj is not None:
        return EdgeworthBox(serial_obj=serial_obj)
    else:
        return EdgeworthBox(MODEL_NAME, grp_struct=edge_grps, props=props,
                            create_for_test=create_for_test,
                            exec_key=exec_key)


def main():
    model = create_model()
    model.run()
    return 0


if __name__ == "__main__":
    main()
