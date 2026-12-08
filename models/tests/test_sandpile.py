"""
This is the test suite for sandpile.py.
"""

from unittest import TestCase

import models.sandpile as sp


class SandpileTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.pile = sp.create_model(create_for_test=True)

    def tearDown(self):
        self.pile = None

    def cells(self):
        return [grp[nm] for grp in self.pile.groups for nm in grp]

    def test_grid_full(self):
        self.assertEqual(len(self.cells()),
                         self.pile.width * self.pile.height)

    def test_avalanches(self):
        """
        With fewer drops than it takes for sand to reach the edge,
        no grain is lost, no cell is left unstable, and every cell
        is in the group for its number of grains.
        """
        drops = 20
        self.pile.runN(drops)
        cells = self.cells()
        self.assertEqual(sum(c[sp.NUM_GRAINS] for c in cells), drops)
        for cell in cells:
            self.assertLess(cell[sp.NUM_GRAINS], sp.MAX_GRAINS)
            self.assertEqual(cell.group_name(),
                             sp.GRP_MAP[cell[sp.NUM_GRAINS]])
        # the center has toppled, so it can't hold all the sand:
        (x, y) = self.pile.env.get_center()
        center = self.pile.env.get_agent_at(x, y)
        self.assertLess(center[sp.NUM_GRAINS], drops)

    def test_run(self):
        """
        Does running the sandpile work? (return of 0)
        """
        self.assertEqual(0, self.pile.run())

    def test_main(self):
        """
        Does the main func of sandpile work? (return of 0)
        """
        self.assertEqual(0, sp.main())
