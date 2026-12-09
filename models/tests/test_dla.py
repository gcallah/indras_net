"""
This is the test suite for dla.py.
"""

import json
import math
import os
import random
from unittest import TestCase

import lib.actions as acts
import models.dla as dla

W = 20
H = 20


def load_props():
    with open(os.path.join(os.path.dirname(dla.__file__),
                           "props", "dla.props.json")) as f:
        return json.load(f)


class StubRng():
    """
    Stand-in for `random`: `choice` picks `target` if it can
    (else the first option), `random` returns `draw`.
    """
    def __init__(self, target=None, draw=0.0):
        self.target = target
        self.draw = draw

    def choice(self, options):
        return self.target if self.target in options else options[0]

    def random(self):
        return self.draw


def connected(cells, start, width, height):
    """
    Can every cell in `cells` be reached from `start` through
    8-adjacent cells of `cells`?
    """
    seen = {start}
    todo = [start]
    while todo:
        pos = todo.pop()
        for nbr in dla.neighbors(pos, width, height):
            if nbr in cells and nbr not in seen:
                seen.add(nbr)
                todo.append(nbr)
    return seen == set(cells)


class DLARulesTestCase(TestCase):
    """
    The stepping and sticking rules, on hand-built cases.
    """
    def test_touching(self):
        cluster = {(5, 5)}
        self.assertTrue(dla.touches_cluster((6, 6), cluster, W, H))
        self.assertTrue(dla.touches_cluster((5, 4), cluster, W, H))
        self.assertFalse(dla.touches_cluster((7, 5), cluster, W, H))
        self.assertFalse(dla.touches_cluster((5, 5), set(), W, H))
        # the grid wraps:
        self.assertTrue(dla.touches_cluster((19, 0), {(0, 19)}, W, H))

    def test_sticking(self):
        cluster = {(5, 5)}
        self.assertTrue(dla.sticks((6, 6), cluster, W, H))
        self.assertFalse(dla.sticks((8, 8), cluster, W, H))
        self.assertTrue(dla.sticks((6, 6), cluster, W, H, 0.5,
                                   StubRng(draw=0.4)))
        self.assertFalse(dla.sticks((6, 6), cluster, W, H, 0.5,
                                    StubRng(draw=0.6)))
        self.assertFalse(dla.sticks((6, 6), cluster, W, H, 0.0,
                                    StubRng(draw=0.0)))

    def test_stepping(self):
        # goes to the chosen empty neighbour:
        self.assertEqual(dla.random_step((5, 5), set(), W, H,
                                         StubRng((6, 4))), (6, 4))
        # never onto an occupied cell:
        occupied = set(dla.neighbors((5, 5), W, H)) - {(4, 5)}
        self.assertEqual(dla.random_step((5, 5), occupied, W, H,
                                         StubRng((6, 4))), (4, 5))
        # stays put when boxed in:
        boxed = set(dla.neighbors((5, 5), W, H))
        self.assertEqual(dla.random_step((5, 5), boxed, W, H), (5, 5))
        # wraps at the edges:
        self.assertEqual(dla.random_step((0, 0), set(), W, H,
                                         StubRng((19, 19))), (19, 19))
        # a real random step always lands on a neighbour:
        for _ in range(50):
            self.assertIn(dla.random_step((0, 0), set(), W, H),
                          dla.neighbors((0, 0), W, H))

    def test_walk(self):
        """
        A wanderer steps next to the cluster and sticks;
        one further away just moves.
        """
        cluster = {(5, 5)}
        wanderers = {(7, 5): "a", (12, 12): "b"}
        occupied = set(cluster) | set(wanderers)
        rng = StubRng(target=(6, 5))
        trips = dla.walk(wanderers, cluster, occupied, (W, H),
                         {"steps": 1, "stickiness": 1.0}, rng)
        self.assertIn(("a", (7, 5), (6, 5), True), trips)
        self.assertEqual(cluster, {(5, 5), (6, 5)})
        self.assertNotIn("a", wanderers.values())
        (b_trip,) = [t for t in trips if t[0] == "b"]
        self.assertFalse(b_trip[3])
        self.assertIn(b_trip[2], dla.neighbors((12, 12), W, H))
        self.assertEqual(wanderers, {b_trip[2]: "b"})
        self.assertEqual(occupied, {(5, 5), (6, 5), b_trip[2]})

    def test_walk_stops_at_edge(self):
        """
        Once a wanderer sticks EDGE_MARGIN from the edge, nobody else
        moves that period.
        """
        center = (10, 10)
        edge = W // 2 - dla.EDGE_MARGIN
        cluster = {(10 + x, 10) for x in range(edge)}
        wanderers = {(10 + edge + 1, 10): "a", (2, 2): "b"}
        occupied = set(cluster) | set(wanderers)
        trips = dla.walk(wanderers, cluster, occupied, (W, H),
                         {"steps": 5, "stickiness": 1.0, "center": center},
                         StubRng(target=(10 + edge, 10)))
        self.assertIn(("a", (10 + edge + 1, 10), (10 + edge, 10), True),
                      trips)
        self.assertTrue(dla.reached_edge(cluster, center, W, H))
        self.assertIn(("b", (2, 2), (2, 2), False), trips)

    def test_release_away_from_cluster(self):
        random.seed(3)
        cluster = {(10, 10), (10, 11)}
        for _ in range(20):
            pos = dla.release_spot(cluster, set(cluster), (W, H),
                                   (10, 10), 5)
            self.assertGreater(dla.torus_dist(pos, (10, 10), W, H), 5)
        # nowhere to go:
        full = {(x, y) for x in range(W) for y in range(H)}
        self.assertIsNone(dla.release_spot(cluster, full, (W, H),
                                           (10, 10), 5))


class DLAModelTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(17)
        self.model = dla.create_model(create_for_test=True)

    def tearDown(self):
        self.model = None

    def state(self):
        return dla.grid_state(self.model.env)

    def test_start(self):
        pops = self.model.env.pop_hist.pops
        self.assertEqual(pops[dla.CLUSTER], [1])
        self.assertEqual(pops[dla.WANDERERS], [dla.DEF_NUM_WANDERERS])
        wanderers, cluster, _ = self.state()
        self.assertEqual(cluster, {tuple(self.model.env.get_center())})
        self.assertEqual(len(self.model.env.locations),
                         dla.DEF_NUM_WANDERERS + 1)

    def test_props_used(self):
        props = load_props()
        props["grid_height"]["val"] = 33
        props["num_wanderers"]["val"] = 50
        model = dla.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 33)
        self.assertEqual(len(acts.get_group(dla.WANDERERS)), 50)

    def test_no_replacement(self):
        props = load_props()
        props["replace_wanderers"]["val"] = 0
        model = dla.create_model(props=props, create_for_test=True)
        model.runN(20)
        pops = model.env.pop_hist.pops
        self.assertGreater(pops[dla.CLUSTER][-1], 1)
        for (c, w) in zip(pops[dla.CLUSTER], pops[dla.WANDERERS]):
            self.assertEqual(c + w, dla.DEF_NUM_WANDERERS + 1)

    def test_fractal_growth(self):
        """
        The cluster grows steadily, stays connected and is branchy;
        once it nears the edge, everything stops.
        """
        env = self.model.env
        center = tuple(env.get_center())
        sizes = []
        for _ in range(200):
            self.model.runN(1)
            wanderers, cluster, _ = self.state()
            self.assertEqual(len(wanderers), dla.DEF_NUM_WANDERERS)
            sizes.append(len(cluster))
            if dla.reached_edge(cluster, center, env.width, env.height):
                break
        self.assertTrue(dla.reached_edge(cluster, center,
                                         env.width, env.height))
        self.assertGreater(len(sizes), 30)
        self.assertEqual(sizes, sorted(sizes))
        for i in range(0, len(sizes) - 10, 10):
            self.assertGreater(sizes[i + 10], sizes[i])
        self.assertTrue(connected(cluster, center, env.width, env.height))
        disc_radius = math.sqrt(len(cluster) / math.pi)
        radius = dla.cluster_radius(cluster, center, env.width, env.height)
        self.assertGreater(radius, 2.5 * disc_radius)
        # stops exactly EDGE_MARGIN from the seam:
        self.assertEqual(dla.axis_reach(cluster, center,
                                        env.width, env.height),
                         env.width // 2 - dla.EDGE_MARGIN)
        # frozen from now on:
        before = dict(env.locations)
        self.model.runN(5)
        self.assertEqual(env.locations, before)
        pops = env.pop_hist.pops
        self.assertEqual(len(pops[dla.CLUSTER]), len(sizes) + 6)

    def test_run(self):
        self.assertEqual(0, self.model.run())

    def test_main(self):
        self.assertEqual(0, dla.main())
