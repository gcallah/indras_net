"""
This is the test suite for game_of_life.py.
"""

from unittest import TestCase

import models.game_of_life as gol


def shape(model):
    return set(gol.live_cells(model.env))


def shift(cells, dx, dy, model):
    return {((x + dx) % model.width, (y + dy) % model.height)
            for (x, y) in cells}


class GameOfLifeTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.g_of_l = gol.create_model(create_for_test=True)

    def tearDown(self):
        self.g_of_l = None

    def test_starts_with_pattern(self):
        self.assertEqual(len(shape(self.g_of_l)),
                         len(gol.PATTERNS[gol.GLIDER]))
        pops = self.g_of_l.env.pop_hist.pops[gol.ALIVE]
        self.assertEqual(pops[0], len(gol.PATTERNS[gol.GLIDER]))

    def test_glider_moves(self):
        """
        After 4 generations a glider is its old self moved one
        cell diagonally.
        """
        start = shape(self.g_of_l)
        self.g_of_l.runN(4)
        end = shape(self.g_of_l)
        moved = [shift(start, dx, dy, self.g_of_l)
                 for dx in (-1, 1) for dy in (-1, 1)]
        self.assertIn(end, moved)
        self.assertEqual(len(self.g_of_l.env.members[gol.ALIVE]), 5)
        # every live cell is on the grid where the env thinks it is:
        self.assertEqual(len(self.g_of_l.env.locations), 5)
        # dead cells are dropped from the registry:
        self.assertEqual(len([nm for nm in self.g_of_l.agents
                              if nm.startswith("cell")]), 5)

    def test_blinker(self):
        """
        A row of 3 turns into a column of 3 and back.
        """
        row = {(5, 5), (6, 5), (7, 5)}
        births, deaths = gol.next_generation(row, 20, 20)
        col = (row - set(deaths)) | set(births)
        self.assertEqual(col, {(6, 4), (6, 5), (6, 6)})
        births, deaths = gol.next_generation(col, 20, 20)
        self.assertEqual((col - set(deaths)) | set(births), row)

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        self.assertEqual(0, self.g_of_l.run())

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, gol.main())
