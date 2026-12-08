"""
This is the test suite for minesweeper.py.
"""

from unittest import TestCase

from models.minesweeper import create_model, main, BOMB_GRP


class MinesweeperTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.mine = create_model(create_for_test=True)

    def tearDown(self):
        self.mine = None

    def test_bombs_placed(self):
        """
        Bombs are laid in the first period; with no player at a terminal,
        nothing else happens.
        """
        self.mine.runN(3)
        pct_bomb = self.mine.get_prop("pct_bomb")
        num_cells = self.mine.width * self.mine.height
        self.assertEqual(len(self.mine.env.members[BOMB_GRP]),
                         num_cells * pct_bomb // 100)

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        self.assertEqual(0, self.mine.run())

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, main())
