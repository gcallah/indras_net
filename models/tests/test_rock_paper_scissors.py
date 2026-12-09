"""
This is the test suite for rock_paper_scissors.py.
"""

import json
import os
import random
from unittest import TestCase

import models.rock_paper_scissors as rps
from models.rock_paper_scissors import ROCK, PAPER, SCISSORS

PROPS_FILE = os.path.join(os.path.dirname(rps.__file__),
                          "props", "rock_paper_scissors.props.json")


def load_props(**vals):
    with open(PROPS_FILE) as f:
        props = json.load(f)
    for nm, val in vals.items():
        props[nm]["val"] = val
    return props


def like_neighbors(grid):
    """
    Of the side-by-side pairs of occupied cells, what fraction hold
    the same species? About 1/3 for a random mix.
    """
    width, height = len(grid), len(grid[0])
    same = pairs = 0
    for x in range(width):
        for y in range(height):
            for (nx, ny) in (((x + 1) % width, y), (x, (y + 1) % height)):
                a, b = grid[x][y], grid[nx][ny]
                if a is not None and b is not None:
                    pairs += 1
                    same += (a == b)
    return same / pairs


def swings(series, size):
    """
    Count the rises and falls of at least `size` in a series,
    measured from the last turning point.
    """
    turns = 0
    anchor = series[0]
    rising = None
    for val in series[1:]:
        if rising is not True and val >= anchor + size:
            turns, rising, anchor = turns + 1, True, val
        elif rising is not False and val <= anchor - size:
            turns, rising, anchor = turns + 1, False, val
        elif (rising and val > anchor) or (rising is False and val < anchor):
            anchor = val
    return turns


class RockPaperScissorsTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        random.seed(11)
        self.model = rps.create_model(create_for_test=True)

    def tearDown(self):
        self.model = None

    def test_beats(self):
        self.assertTrue(rps.beats(ROCK, SCISSORS))
        self.assertTrue(rps.beats(SCISSORS, PAPER))
        self.assertTrue(rps.beats(PAPER, ROCK))
        for a in rps.SPECIES:
            self.assertFalse(rps.beats(a, a))
            self.assertFalse(rps.beats(a, None))
            self.assertFalse(rps.beats(None, a))
        self.assertFalse(rps.beats(SCISSORS, ROCK))
        self.assertFalse(rps.beats(PAPER, SCISSORS))
        self.assertFalse(rps.beats(ROCK, PAPER))

    def test_choose_event(self):
        self.assertEqual(rps.choose_event(0.0, 1, 1, 1), rps.BEAT)
        self.assertEqual(rps.choose_event(0.4, 1, 1, 1), rps.REPRODUCE)
        self.assertEqual(rps.choose_event(0.9, 1, 1, 1), rps.MOVE)
        self.assertEqual(rps.choose_event(0.99, 1, 1, 0), rps.REPRODUCE)
        self.assertEqual(rps.choose_event(0.5, 1, 0, 0), rps.BEAT)
        self.assertIsNone(rps.choose_event(0.5, 0, 0, 0))

    def test_interact_beat(self):
        grid = [[ROCK, SCISSORS], [PAPER, None]]
        rps.interact(grid, (0, 0), (0, 1), rps.BEAT)
        self.assertEqual(grid, [[ROCK, None], [PAPER, None]])
        # rock does not beat paper, so nothing happens:
        rps.interact(grid, (0, 0), (1, 0), rps.BEAT)
        self.assertEqual(grid, [[ROCK, None], [PAPER, None]])
        # but paper beats rock:
        rps.interact(grid, (1, 0), (0, 0), rps.BEAT)
        self.assertEqual(grid, [[None, None], [PAPER, None]])

    def test_interact_reproduce(self):
        grid = [[ROCK, None], [PAPER, None]]
        rps.interact(grid, (0, 0), (0, 1), rps.REPRODUCE)
        self.assertEqual(grid, [[ROCK, ROCK], [PAPER, None]])
        # no reproducing into an occupied cell:
        rps.interact(grid, (1, 0), (0, 0), rps.REPRODUCE)
        self.assertEqual(grid, [[ROCK, ROCK], [PAPER, None]])
        # an empty cell does not reproduce:
        grid = [[None, None], [PAPER, None]]
        rps.interact(grid, (0, 0), (0, 1), rps.REPRODUCE)
        self.assertEqual(grid, [[None, None], [PAPER, None]])

    def test_interact_move(self):
        grid = [[ROCK, None], [PAPER, None]]
        rps.interact(grid, (0, 0), (1, 0), rps.MOVE)
        self.assertEqual(grid, [[PAPER, None], [ROCK, None]])
        rps.interact(grid, (0, 0), (0, 1), rps.MOVE)
        self.assertEqual(grid, [[None, PAPER], [ROCK, None]])

    def test_sweep_wraps(self):
        """
        On a 1-wide ring of 4 cells, a lone rock that can only
        reproduce fills the ring, and the empty cells never act.
        """
        rng = random.Random(3)
        grid = [[ROCK, None, None, None]]
        for _ in range(20):
            rps.sweep(grid, beat_rate=0, reproduce_rate=1, mobility=0,
                      rng=rng)
        self.assertEqual(grid, [[ROCK] * 4])

    def test_starts_mixed(self):
        env = self.model.env
        pops = env.pop_hist.pops
        total = 0
        for species in rps.SPECIES:
            n = len(env.members[species])
            self.assertEqual(pops[species][0], n)
            self.assertGreater(n, 0.15 * env.width * env.height)
            total += n
        self.assertEqual(len(env.locations), total)

    def test_props_used(self):
        props = load_props(grid_height=13, grid_width=17, fill=1.0)
        model = rps.create_model(props=props, create_for_test=True)
        self.assertEqual(model.env.height, 13)
        self.assertEqual(model.env.width, 17)
        self.assertEqual(sum(len(model.env.members[s])
                             for s in rps.SPECIES), 13 * 17)
        props = load_props(fill=0.0)
        model = rps.create_model(props=props, create_for_test=True)
        self.assertEqual(len(model.env.locations), 0)

    def test_agents_track_grid(self):
        """
        After some periods the agents, their groups and the env's
        locations all still agree, and the history counts every period.
        """
        self.model.runN(5)
        env = self.model.env
        grid, cells = rps.species_grid(env)
        self.assertEqual(len(cells), len(env.locations))
        for (x, y), cell in cells.items():
            self.assertEqual(env.get_agent_at(x, y), cell)
            self.assertEqual(cell.group_name(), grid[x][y])
        for species in rps.SPECIES:
            pops = env.pop_hist.pops[species]
            self.assertEqual(len(pops), 6)
            self.assertEqual(pops[-1], len(env.members[species]))
        self.assertEqual(len([nm for nm in self.model.agents
                              if nm.startswith("cell")]), len(cells))

    def test_cycles_and_coexists(self):
        """
        Over 200 periods on the default grid all three species survive,
        each one's numbers rise and fall, and they clump into patches.
        """
        env = self.model.env
        grid, _ = rps.species_grid(env)
        self.assertLess(like_neighbors(grid), 0.4)
        self.model.runN(200)
        for species in rps.SPECIES:
            pops = env.pop_hist.pops[species]
            self.assertEqual(len(pops), 201)
            self.assertGreater(min(pops), 0)
            self.assertGreaterEqual(swings(pops, 75), 2)
        grid, _ = rps.species_grid(env)
        self.assertGreater(like_neighbors(grid), 0.7)

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        self.assertEqual(0, self.model.run())

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, rps.main())
