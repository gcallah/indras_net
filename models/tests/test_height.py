"""
This is the test suite for height.py.
"""
import json
import os
from unittest import TestCase, main
from unittest.mock import patch

from propargs.propargs import PropArgs

import lib.space as spc
import models.height as ht
from models.height import GENENG, HEIGHT, NATURAL, PARENT_HEIGHT

# Found from this file, so the test runs from any directory:
PROPS_FILE = os.path.join(os.path.dirname(__file__), "..", "props",
                          "height.props.json")


class HeightTestCase(TestCase):
    def setUp(self):
        spc.region_dict = {}
        self.model = ht.create_model(create_for_test=True)
        self.natural = ht.create_natural(NATURAL, 99)
        self.geneng = ht.create_geneng(GENENG, 99)

    def tearDown(self):
        self.model = None

    def test_create_agents(self):
        self.assertEqual(self.geneng[HEIGHT], ht.START_HEIGHT)
        self.assertEqual(self.natural[PARENT_HEIGHT], ht.START_HEIGHT)
        self.assertGreater(self.natural[HEIGHT], 0)

    def test_child_height_reverts_to_mean(self):
        self.natural[HEIGHT] = 1.4
        self.natural[PARENT_HEIGHT] = 1.0
        with patch("models.height.gauss", lambda mu, sigma: mu):
            self.assertAlmostEqual(ht.child_height(self.natural), 1.2)

    def test_natural_action(self):
        self.natural[HEIGHT] = 1.4
        self.natural[PARENT_HEIGHT] = 1.0
        with patch("models.height.gauss", lambda mu, sigma: mu):
            ht.natural_action(self.natural)
        self.assertAlmostEqual(self.natural[HEIGHT], 1.2)
        self.assertAlmostEqual(self.natural[PARENT_HEIGHT], 1.4)

    def test_geneng_runt_floor(self):
        self.model.runt_height = 1.5
        with patch("models.height.gauss", lambda mu, sigma: mu):
            ht.geneng_action(self.geneng)
        self.assertEqual(self.geneng[HEIGHT], 1.5)
        self.assertEqual(self.geneng[PARENT_HEIGHT], ht.START_HEIGHT)

    def test_avg_height(self):
        grp = self.model.env.members[NATURAL]
        for i, nm in enumerate(grp):
            grp[nm][HEIGHT] = 1.0 if i % 2 else 2.0
        expected = sum(grp[nm][HEIGHT] for nm in grp) / len(grp)
        self.assertAlmostEqual(ht.avg_height(grp), expected)
        # inactive (dead) agents don't count:
        for nm in grp:
            grp[nm].die()
        self.assertEqual(ht.avg_height(grp), 0)

    def test_run(self):
        """
        Each period we record each group's average height, and the
        engineered group gets taller than the natural one.
        """
        props = PropArgs.create_props(
            "height", ds_file=PROPS_FILE,
            skip_user_questions=True).to_json()
        props["runt_pct"]["val"] = .9
        spc.region_dict = {}
        self.model = ht.create_model(props=props, create_for_test=True)
        self.model.runN(30)
        hist = self.model.env.pop_hist
        self.assertEqual(len(hist[GENENG]), 31)
        self.assertEqual(len(hist[NATURAL]), 31)
        self.assertGreater(hist[GENENG][-1], hist[GENENG][0])
        self.assertGreater(hist[GENENG][-1], hist[NATURAL][-1])
        self.assertAlmostEqual(self.model.runt_height,
                               self.model.get_prop("runt_pct")
                               * hist[GENENG][-1])
        json.dumps(self.model.to_json())

    def test_main(self):
        self.assertEqual(ht.main(), 0)


if __name__ == '__main__':
    main()
