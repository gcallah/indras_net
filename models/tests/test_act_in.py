"""
This is the test suite for act_in.py.
"""

from unittest import TestCase
from models import act_in as AI


def same_nbr_frac(model):
    """
    What fraction of horizontally or vertically adjacent cells
    are in the same state?
    """
    env = model.env
    grid = AI.active_grid(env)
    same = 0
    total = 0
    for y in range(env.height):
        for x in range(env.width):
            for (dx, dy) in ((1, 0), (0, 1)):
                total += 1
                same += (grid[y][x]
                         == grid[(y + dy) % env.height][(x + dx) % env.width])
    return same / total


class ActInTestCase(TestCase):
    def setUp(self):
        import lib.space as spc
        spc.region_dict = {}
        self.act_in = AI.create_model(create_for_test=True)

    def tearDown(self):
        self.act_in = None

    def test_grid_full(self):
        env = self.act_in.env
        num_cells = len(env.members[AI.ACTIVE]) + len(env.members[AI.INACTIVE])
        self.assertEqual(num_cells, env.width * env.height)

    def test_act_val(self):
        params = {AI.ACT_STRENGTH: 2, AI.IN_STRENGTH: -0.5, AI.BIAS: 1}
        self.assertEqual(AI.act_val(3, 4, params), 2 * 3 - 0.5 * 4 + 1)

    def test_count_in_square(self):
        grid = [[1, 0, 0, 1],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
                [1, 0, 0, 1]]
        sums = AI.summed_area(grid, 1)
        # the grid wraps, so all four corners are next to each other:
        self.assertEqual(AI.count_in_square(sums, 0, 0, 1, 1), 4)
        self.assertEqual(AI.count_in_square(sums, 1, 1, 1, 1), 1)
        self.assertEqual(AI.count_in_square(sums, 0, 0, 0, 1), 1)

    def test_patterns_form(self):
        """
        Starting from random noise, cells should clump together.
        """
        before = same_nbr_frac(self.act_in)
        self.act_in.runN(10)
        self.assertGreater(same_nbr_frac(self.act_in), before + 0.2)

    def test_run(self):
        """
        Does running the model work? (return of 0)
        """
        self.assertEqual(0, self.act_in.run())

    def test_main(self):
        """
        Does the main func of the model work? (return of 0)
        """
        self.assertEqual(0, AI.main())
